"""Deterministic local checks for defects measurable in a single uncut take."""
import av
import numpy as np


def inspect(path, expected):
    previous = None
    steps, means, spreads = [], [], []
    with av.open(str(path)) as movie:
        for frame in movie.decode(video=0):
            if len(means) >= expected:
                break
            width, height = (72,128) if frame.height > frame.width else (128,72)
            thumb = frame.reformat(width=width,height=height,format="gray").to_ndarray().astype(np.float32)
            if previous is not None:
                steps.append(float(np.sqrt(np.mean(np.square(thumb-previous)))))
            means.append(float(thumb.mean()))
            spreads.append(float(thumb.std()))
            previous = thumb
    if len(means) != expected:
        raise ValueError(f"Only {len(means)} of {expected} required frames decoded in {path}")
    typical = float(np.median(steps)) if steps else 0.0
    jumps = [i+1 for i,delta in enumerate(steps) if delta>max(37,typical*7)]
    blank = max(means)<5 and max(spreads)<4
    frozen = bool(steps) and max(steps)<.32
    return {"decoded_frames":len(means),"black":blank,"frozen":frozen,"possible_cuts":jumps,
            "median_frame_change":round(typical,3),"maximum_frame_change":round(max(steps,default=0),3)}


def defects(assessment):
    return (int(assessment["black"]),int(assessment["frozen"]),len(assessment["possible_cuts"]),
            int(bool(assessment.get("dialogue",{}).get("speech_warning"))))


def concerns(assessment):
    """Conservative reasons to compare a second take. Neither proxy proves a bad performance."""
    speech = assessment.get("dialogue",{})
    camera = assessment.get("camera",{})
    issues = []
    if speech.get("direction_retry"):
        issues.append("screen direction")
    if speech.get("voiced",0)>=16 and abs(speech.get("mouth_lag_frames",0))>=5:
        peak,zero=speech.get("peak",0),speech.get("zero_lag",0)
        # A cut in mid-line may have no quiet tail. A large negative correlation
        # plus wider opening in silence is useful even without a strong later peak.
        gap=speech.get("quiet_median",0)-speech.get("speech_median",0)
        # A clear lead is also visible when a small change in aperture
        # coincides with a large swing from negative to positive correlation.
        leading=speech["mouth_lag_frames"]<0 and gap>0 and peak-zero>.70
        inverted=zero<-.30 and ((peak-zero>.45 and gap>.10) or leading)
        if inverted or (peak>.50 and peak-zero>.25):
            issues.append("speech timing")
    if (camera.get("inspect") and camera.get("corner_delta_p90",0)>18 and
            (camera.get("max",1)>1.12 or camera.get("min",1)<.88)):
        issues.append("locked camera drift")
    if camera.get("changed_area_p90",0)>.12:
        issues.append("change in stationary insert")
    return issues


def early_speech(take,check,*,forecast=False):
    """Only use frame 8 when the opening pose is safe and the lead is quiet."""
    speech=check.get("dialogue",{})
    if concerns(check)!=["speech timing"] or speech["mouth_lag_frames"]>=0:
        return False
    if any(check.get(k) for k in ("black","frozen","possible_cuts")) or speech.get("speech_warning"):
        return False
    head=take.get("head",0)
    last=head+speech.get("frames",0)+take.get("tail",0)-1
    # Older reports omit the onset. Flag a possible retry in the forecast,
    # but require a fresh measurement before changing the actual take.
    onset=speech.get("first_voiced")
    quiet=forecast if onset is None else head+onset>=11
    return bool(quiet and take.get("guide") and take.get("locked_camera") and take.get("speech_retry")
                and take.get("model")=="ref2va" and not take.get("hold_opening")
                and not any(k in take for k in ("adapter","refmod","end_frame"))
                and take.get("photo_frames")==[0,last])


def rank(assessment):
    issues = concerns(assessment)
    # Both attempts can drift. Among otherwise equal locked shots prefer
    # the one that stays closer to the opening scale. Unflagged movement
    # must never trigger a retry or penalize a deliberate camera move.
    drift = 0.
    if "locked camera drift" in issues:
        camera = assessment["camera"]
        drift = max(abs(camera.get(k,1)-1) for k in ("min","max"))
    area = assessment.get("camera",{}).get("changed_area_p90",0) if "change in stationary insert" in issues else 0.
    # A retry may shorten the turn toward the lens without eliminating it.
    turn = assessment["dialogue"].get("direction_frames",0) if "screen direction" in issues else 0
    return (*defects(assessment),len(issues),int("speech timing" in issues),area,drift,turn)
