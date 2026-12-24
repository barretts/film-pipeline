"""Optional CPU playback aid. Requires OpenCV and MediaPipe with Face Mesh.

Compare a single visible face with the dry guide used by H3. This flags
moments to watch, it cannot certify a correct phoneme or identify an actor.
"""
import argparse
import json
from pathlib import Path
import wave

import cv2
import mediapipe as mp
import numpy as np


def signal(path):
    with wave.open(str(path),"rb") as source:
        if (source.getnchannels(),source.getsampwidth(),source.getframerate()) != (1,2,48000):
            raise ValueError(f"Expected the dry 48 kHz mono camera track for {path}")
        samples = np.frombuffer(source.readframes(source.getnframes()),"<i2").astype(float)/32768
    return np.sqrt(np.mean(samples.reshape(-1,2000)**2,axis=1))


INNER_LIP = (78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95)


def bright_mouth(frame,ring,span):
    """A white patch filling an open mouth can pass every timing check."""
    x,y,w,h = cv2.boundingRect(ring)
    if x<0 or y<0 or w<6 or h<4 or x+w>frame.shape[1] or y+h>frame.shape[0]:
        return False
    mask = np.zeros((h,w),np.uint8)
    cv2.fillPoly(mask,[ring-(x,y)],1)
    inside = frame[y:y+h,x:x+w][mask!=0]
    # Require both a large fraction of the opening and substantial area
    # relative to the mouth width. A thin row of teeth can be pure white.
    white = np.count_nonzero(inside.min(axis=1)>219)
    return bool(white>max(.4*len(inside),.12*span*span))


def screen_turn(xy):
    """Signed nose displacement in cheek widths along the face's own horizontal axis."""
    a,b=xy[234],xy[454]
    axis=b-a
    return float((xy[1]-(a+b)/2)@axis/max(1.,axis@axis))


def speaking_sides(project, *, fixed=False):
    """Only judge a single when the guide clearly holds the same eyeline throughout."""
    path=project/"blocking"/"timeline.json"
    if not path.is_file() or not (project/"blocking.json").is_file():
        return {}
    timeline=json.loads(path.read_bytes())
    stage=json.loads((project/"blocking.json").read_bytes())
    sides={}
    for shot in stage["shots"]:
        c=shot.get("physical",{})
        if c.get("op")!="say" or shot.get("camera",{}).get("framing") not in ("shoulder","close","medium"):
            continue
        name=shot["id"]
        frames=timeline.get(name,{}).get("projection",[])
        if len(frames)<3:
            continue
        faces=[f["people"][c["actor"]] for f in frames]
        if fixed:
            angles=[face.get("yaw_deg",0) for face in faces]
            if (shot["camera"].get("move","still")!="still" or c.get("gesture") or
                    max(angles)-min(angles)>8 or min(map(abs,angles))<10):
                continue
        offsets=[p["look"][0]-p["face"][0] for p in faces]
        if min(offsets)>.012 or max(offsets)<-.012:
            sides[name]="left" if offsets[0]<0 else "right"
    return sides


def compare_turn(report,turn,side):
    report["signed_turn"]=round(turn,3)
    if side:
        report["guide_side"]=side
        if (turn if side=="right" else -turn)<-.065:
            report["direction_warning"]="speaker facing away from the listener"
        elif abs(turn)<.035:
            report["direction_warning"]="speaker facing the lens"


def check_turns(report,turns,side):
    """Locate sustained deviations from a staged eyeline, allowing brief glances."""
    if not side:
        return
    trace=np.asarray(turns,dtype=float)
    valid=trace[np.isfinite(trace)]
    if len(valid)<max(6,len(trace)*.4):
        return
    compare_turn(report,float(np.median(valid)),side)
    signed=trace if side=="right" else -trace
    beginning=signed[:6]
    beginning=beginning[np.isfinite(beginning)]
    # The same frontal pose can have a small bias from perspective or the face
    # model. Only use a wider tolerance when this very take starts clearly turned.
    opening=float(np.median(beginning)) if len(beginning)>=4 else 0.
    # In a three-quarter view the eyes can turn to the lens while the
    # nose is still displaced. Look for a loss of half the original turn,
    # capped so an extreme profile does not penalize a normal oblique pose.
    limit=min(.23,.5*opening) if opening>.25 else .035
    length=longest=start=0
    for i,offset in enumerate(signed):
        length=length+1 if offset<limit else 0  # Missing faces break the run.
        if length>longest:
            longest,start=length,i-length+1
    if longest>=18:  # Three quarters of a second at the production rate.
        back=float(np.median(signed[start:start+longest]))<-.065
        report.update(direction_start=start,direction_frames=longest,
                      direction_warning="speaker facing away from the listener" if back else
                                        "speaker turning toward the lens")


def aperture(frame, mesh, faces=None, highlights=None, turns=None):
    found = mesh.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).multi_face_landmarks
    if faces is not None:
        faces.append(len(found or ()))
    if highlights is not None:
        highlights.append(False)
    if not found or len(found)!=1:
        return np.nan
    landmarks = found[0].landmark
    h,w = frame.shape[:2]
    if turns is not None:
        turns.append(screen_turn({i:np.array([landmarks[i].x*w,landmarks[i].y*h]) for i in (1,234,454)}))
    def distance(a,b):
        return np.hypot((landmarks[a].x-landmarks[b].x)*w,(landmarks[a].y-landmarks[b].y)*h)
    span = max(1,distance(61,291))
    opening = distance(13,14)/span
    if highlights is not None and span>=16 and opening>.32:
        ring = np.rint([(landmarks[i].x*w,landmarks[i].y*h) for i in INNER_LIP]).astype(np.int32)
        highlights[-1] = bright_mouth(frame,ring,span)
    return opening


def stage_report(project):
    """Screen visible singles at the intended render size before committing to H3."""
    direction = json.loads((project/"motion.json").read_text(encoding="utf-8"))
    w,h = direction["camera_width"],direction["camera_height"]
    sides=speaking_sides(project)
    report = {}
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,
                                        min_detection_confidence=.45) as mesh:
        for name in direction["shots"]:
            rms = signal(project/(name+"-camera.wav"))
            if not np.any(rms):
                continue
            src = project/"looks"/(name+".png")
            frame = cv2.imdecode(np.fromfile(str(src),dtype=np.uint8),cv2.IMREAD_COLOR)
            frame = cv2.resize(frame,(w,h),interpolation=cv2.INTER_AREA)
            result = mesh.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
            row = {"warning":"no trackable face"}
            if result.multi_face_landmarks:
                xy = np.array([(p.x*w,p.y*h) for p in result.multi_face_landmarks[0].landmark])
                span = np.linalg.norm(xy[61]-xy[291])
                mid = (xy[13]+xy[14])/2
                cheek = np.linalg.norm(xy[234]-xy[454])
                turn = abs(xy[1,0]-(xy[234,0]+xy[454,0])/2)/max(1,cheek)
                warning = ""
                if span<max(12,w*.046):
                    warning = "small mouth"
                # The station and hotel tests showed visibly pinched lips once
                # the nose moved beyond a little over half the cheek span.
                elif turn>.58:
                    warning = "extreme profile"
                elif not (0<mid[0]<w and 0<mid[1]<h):
                    warning = "mouth out of frame"
                row = {"mouth_pixels":round(float(span),1),"turn":round(float(turn),2),"warning":warning}
                compare_turn(row,screen_turn(xy),sides.get(name))
            report[name] = row
    return report


def summary(audio,lips,highlights=None):
    valid = np.isfinite(lips)
    active = audio>.018
    data = {"frames":len(audio),"single_face":int(valid.sum()),"voiced":int(active.sum())}
    if active.any():
        data["first_voiced"]=int(np.flatnonzero(active)[0])
    for label,mask in (("speech",active),("quiet",~active)):
        vals = lips[valid & mask]
        if len(vals):
            data[label+"_median"] = round(float(np.median(vals)),3)
            data[label+"_p90"] = round(float(np.quantile(vals,.9)),3)
    spoken = lips[valid & active]
    if active.sum() >= 12:
        if len(spoken) < .5 * active.sum():
            data["speech_warning"] = "speaker out of view or untrackable"
        else:
            # Compare only voiced frames. A nod, zoom or blink can pass a
            # whole-frame motion check while the speaker's lips stay fixed.
            low,high = np.quantile(spoken,[.1,.9])
            data["speech_span"] = round(float(high-low),3)
            if high-low < .07:
                data["speech_warning"] = "little mouth movement during speech"
    if highlights is not None and active.any():
        # A momentary glint can be legitimate. Three consecutive frames
        # cover 125 ms on the edit clock and warrant a second native take.
        for i in range(len(highlights)-2):
            if all(highlights[i:i+3]):
                data["mouth_flash_frame"] = i
                data.setdefault("speech_warning","bright patch inside the open mouth")
                break
    if valid.sum()<24 or active.sum()<8 or np.nanstd(lips)<.005:
        return data

    # Compare voiced energy against aperture over a small range of delays.
    def correlation(delay):
        a,b = (audio,lips) if not delay else ((audio[:-delay],lips[delay:]) if delay>0
                                               else (audio[-delay:],lips[:delay]))
        selected = np.isfinite(b)
        amp = np.sqrt(a[selected])
        if len(amp)<16 or min(np.std(amp),np.std(b[selected]))<.001:
            return 0.
        return round(float(np.corrcoef(amp,b[selected])[0,1]),3)
    correlations = {delay:correlation(delay) for delay in range(-8,9)}
    peak = max(correlations,key=correlations.get)
    data.update(zero_lag=correlations[0],peak=correlations[peak],mouth_lag_frames=peak)
    # A delayed performance can move enough during the last few words to
    # pass the range check. Compare sustained silence outside the whole
    # line, leaving four frames on each side for anticipation and release.
    if ("speech_warning" not in data and len(spoken)>=16 and valid.mean()>=.8
            and correlations[0]<-.2 and correlations[peak]<.1):
        first,last = np.flatnonzero(active)[[0,-1]]
        outside = np.r_[lips[:max(0,first-4)],lips[last+5:]]
        outside = outside[np.isfinite(outside)]
        if len(outside)>=12 and np.median(outside)>np.median(spoken)+.05:
            data["speech_warning"] = "mouth opens mainly outside the spoken line"
    return data


def review(project, video, names, sides=None):
    if sides is None:
        sides=speaking_sides(project,fixed=True)
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened() or abs(cap.get(cv2.CAP_PROP_FPS)-24)>.001:
        raise ValueError(f"Expected a playable 24 fps clip at {video}")
    report = {}
    try:
        for name in names:
            rms = signal(project/(name+"-camera.wav"))
            with mp.solutions.face_mesh.FaceMesh(max_num_faces=2,min_detection_confidence=.45) as mesh:
                lips,faces,highlights,turns = [],[],[],[]
                for _ in rms:
                    ok,frame = cap.read()
                    if not ok:
                        raise ValueError(f"Missing frames in {name}")
                    lips.append(aperture(frame,mesh,faces,highlights,turns))
                    if len(turns)<len(lips):
                        turns.append(np.nan)
            report[name] = summary(rms,np.array(lips),highlights)
            check_turns(report[name],turns,sides.get(name))
            report[name]["multiple_faces"] = faces.count(2)
            report[name]["any_face"] = len(faces)-faces.count(0)
            print(name,json.dumps(report[name]),flush=True)
    finally:
        cap.release()
    return report


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project",type=Path)
    cli.add_argument("--shot",help="Inspect just one raw take (requires --video)")
    cli.add_argument("--video",type=Path)
    cli.add_argument("--takes",type=Path,nargs="+",help="Check unedited H3 files named after their shots")
    cli.add_argument("--motion",type=Path,help="Use this attempt's camera settings with --takes")
    cli.add_argument("--report",type=Path)
    cli.add_argument("--openings",action="store_true",help="Check speaker staging before motion generation")
    args = cli.parse_args()
    if args.shot and not args.video:
        cli.error("--shot requires --video")
    scene = json.loads((args.project/"scene.json").read_text(encoding="utf-8"))
    names = [s["id"] for s in scene["shots"]]
    if args.shot and args.shot not in names:
        cli.error("Unknown shot")
    if args.takes:
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from review_camera import measure
        cv2.setNumThreads(2)
        motion = json.loads((args.motion or args.project/"motion.json").read_text(encoding="utf8"))["shots"]
        sides=speaking_sides(args.project,fixed=True)
        director=args.project/"director.json"
        edits=json.loads(director.read_bytes()).get("editable_inputs",{}) if director.is_file() else {}
        result = {}
        for path in args.takes:
            if path.stem not in names:
                cli.error(f"Unknown shot {path.stem}")
            result.update(review(args.project,path,[path.stem],sides))
            shot = motion[path.stem]
            if (result[path.stem].get("direction_frames") and shot.get("guide")
                    and shot.get("speech_retry") and path.stem not in edits.get("motion_prompt",{})):
                result[path.stem]["direction_retry"]=True
            locked = shot.get("locked_camera","Locked tripod camera." in shot.get("prompt",""))
            still = args.project/"looks"/(path.stem+".png") if shot.get("hold_opening") else None
            result[path.stem]["camera"] = measure(path,locked,still=still,limit=result[path.stem]["frames"])
    elif args.openings:
        result = stage_report(args.project)
        print(json.dumps(result),flush=True)
    else:
        result = review(args.project,args.video or args.project/"film.mp4", [args.shot] if args.shot else names)
    if args.report:
        args.report.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
