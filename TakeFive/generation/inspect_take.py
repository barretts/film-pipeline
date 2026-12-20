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
    if (speech.get("voiced",0)>=24 and abs(speech.get("mouth_lag_frames",0))>=5
            and speech.get("peak",0)>.50 and speech.get("peak",0)-speech.get("zero_lag",0)>.25):
        issues.append("speech timing")
    if (camera.get("inspect") and camera.get("corner_delta_p90",0)>18 and
            (camera.get("max",1)>1.12 or camera.get("min",1)<.88)):
        issues.append("locked camera drift")
    return issues


def rank(assessment):
    return (*defects(assessment),len(concerns(assessment)))
