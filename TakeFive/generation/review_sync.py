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


def aperture(frame, mesh):
    found = mesh.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).multi_face_landmarks
    if not found or len(found)!=1:
        return np.nan
    landmarks = found[0].landmark
    h,w = frame.shape[:2]
    def distance(a,b):
        return np.hypot((landmarks[a].x-landmarks[b].x)*w,(landmarks[a].y-landmarks[b].y)*h)
    return distance(13,14)/max(1,distance(61,291))


def summary(audio,lips):
    valid = np.isfinite(lips)
    active = audio>.018
    data = {"frames":len(audio),"single_face":int(valid.sum()),"voiced":int(active.sum())}
    for label,mask in (("speech",active),("quiet",~active)):
        vals = lips[valid & mask]
        if len(vals):
            data[label+"_median"] = round(float(np.median(vals)),3)
            data[label+"_p90"] = round(float(np.quantile(vals,.9)),3)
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
    return data


def review(project, video, names):
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened() or abs(cap.get(cv2.CAP_PROP_FPS)-24)>.001:
        raise ValueError(f"Expected a playable 24 fps clip at {video}")
    report = {}
    try:
        for name in names:
            rms = signal(project/(name+"-camera.wav"))
            with mp.solutions.face_mesh.FaceMesh(max_num_faces=1,min_detection_confidence=.45) as mesh:
                lips = []
                for _ in rms:
                    ok,frame = cap.read()
                    if not ok:
                        raise ValueError(f"Missing frames in {name}")
                    lips.append(aperture(frame,mesh))
            report[name] = summary(rms,np.array(lips))
            print(name,json.dumps(report[name]),flush=True)
    finally:
        cap.release()
    return report


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project",type=Path)
    cli.add_argument("--shot",help="Inspect just one raw take (requires --video)")
    cli.add_argument("--video",type=Path)
    cli.add_argument("--report",type=Path)
    args = cli.parse_args()
    if args.shot and not args.video:
        cli.error("--shot requires --video")
    scene = json.loads((args.project/"scene.json").read_text(encoding="utf-8"))
    names = [s["id"] for s in scene["shots"]]
    if args.shot and args.shot not in names:
        cli.error("Unknown shot")
    result = review(args.project,args.video or args.project/"film.mp4", [args.shot] if args.shot else names)
    if args.report:
        args.report.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
