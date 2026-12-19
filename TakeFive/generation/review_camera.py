"""Measure apparent scale and background changes in uncut takes.

Run under runtime/sync. A moving subject may dominate the measurement. Confirm
the camera against background landmarks before deciding to order another take.
"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def step(first, second):
    points = cv2.goodFeaturesToTrack(first, 240, .005, 6)
    if points is None or len(points) < 12:
        return None
    moved, found, err = cv2.calcOpticalFlowPyrLK(first, second, points, None, winSize=(17, 17))
    mask = (found > 0) & (err < 20)
    if mask.sum() < 12:
        return None
    matrix, inliers = cv2.estimateAffinePartial2D(points[mask], moved[mask], ransacReprojThreshold=1.5)
    if matrix is None or inliers.sum() < 10:
        return None
    return float(np.linalg.norm(matrix[0, :2]))


def upper_corners(frame):
    # Keep a face in the middle of a portrait out of the background check.
    small = cv2.resize(frame, (108,192), interpolation=cv2.INTER_AREA)
    blurred = cv2.GaussianBlur(small, (7,7), 1.8)
    return np.stack((blurred[:54,:24], blurred[:54,-24:])).astype(np.float32)


def measure(path, locked=False):
    video = cv2.VideoCapture(str(path))
    previous = None
    background = None
    changes = {}
    scales = [1.]
    missed = 0
    try:
        count = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
        if not video.isOpened() or count < 2:
            raise ValueError(f"Unreadable clip in {path}")
        for index in range(count):
            if not video.grab():
                raise ValueError(f"Missing frame {index} in {path}")
            if index % 4 and index != count-1:
                continue
            ok, frame = video.retrieve()
            if not ok:
                raise ValueError(f"Unreadable frame {index} in {path}")
            corners = upper_corners(frame)
            if background is None:
                background = corners
            changes[index] = float(np.abs(corners - background).mean())
            height, width = frame.shape[:2]
            size = (round(width*512/max(width,height)), round(height*512/max(width,height)))
            current = cv2.cvtColor(cv2.resize(frame, size), cv2.COLOR_BGR2GRAY)
            if previous is not None:
                zoom = step(previous, current)
                if zoom is None:
                    missed += 1
                else:
                    scales.append(scales[-1]*zoom)
            previous = current
    finally:
        video.release()
    peak = max(changes, key=changes.get)
    delta = float(np.percentile(list(changes.values()), 90))
    result = {"corner_delta_p90":round(delta,1), "peak_frame":peak}
    if missed > .1*(len(scales)-1+missed):
        result["warning"] = "insufficient tracks"
    else:
        result.update(min=round(min(scales),3), max=round(max(scales),3),
                      end=round(scales[-1],3), missed=missed)
    if locked and (delta > 15 or max(scales)>1.1 or min(scales)<.9):
        result["inspect"] = "movement in locked shot"
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path",type=Path,nargs="+",help="Single clips or episode revision directories")
    cv2.setNumThreads(2)
    for src in cli.parse_args().path:
        if src.is_dir():
            receipt = json.loads((src/"run.json").read_text(encoding="utf-8"))
            motion = src/"motion.json"
            shots = json.loads(motion.read_text(encoding="utf-8"))["shots"] if motion.exists() else {}
            for clip in sorted((src/receipt["edit"]/"shots").glob("*.mp4")):
                shot = shots.get(clip.stem,{})
                locked = shot.get("locked_camera",False) or len(shot.get("photo_frames",[])) > 1
                print(clip.stem, json.dumps(measure(clip,locked)), flush=True)
        else:
            print(src.name, json.dumps(measure(src)), flush=True)
