"""Check the actual episode and its recorded dialogue. Run with python -m takefive.review PATH."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess

import numpy as np

from .audio import RATE, read_wav
from .casting import read_json, verified
from .extension import prefix
from .production import verify_film
from .script import FPS, ROOT, WORK, binary
from .story_audio import FRAME, add_audio


def check_timestamps(path, frames):
    """Check the picture against the sound clock even when average fps is correct."""
    info = json.loads(subprocess.check_output([
        binary("ffprobe"), "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=time_base,duration_ts:packet=pts", "-of", "json", path
    ]))
    stream = info["streams"][0]
    seconds = Fraction(stream["time_base"])
    # H.264 B frames can appear out of presentation order in the file.
    stamps = sorted(int(packet["pts"]) for packet in info["packets"])
    if len(stamps) != frames:
        raise ValueError(f"Expected {frames} video timestamps, found {len(stamps)}")
    for i, pts in enumerate(stamps):
        delta = pts * seconds - Fraction(i, FPS)
        if delta:
            raise ValueError(f"Video frame {i} is off the edit timeline by {float(delta)*1000:+.3f} ms")
    if int(stream["duration_ts"]) * seconds != Fraction(frames, FPS):
        raise ValueError("Video track ends off the edit timeline")


def decode(path):
    # Decode both tracks in one pass. The null muxer consumes the video.
    result = subprocess.run([
        binary("ffmpeg"), "-hide_banner", "-nostats", "-nostdin", "-xerror", "-i", path,
        "-map", "0:v:0", "-vf", "blackdetect=d=0.15:pix_th=0.01,freezedetect=n=-60dB:d=1",
        "-f", "null", "-", "-map", "0:a:0", "-ar", str(RATE), "-ac", "1", "-f", "s16le", "pipe:1"
    ], capture_output=True)
    log = result.stderr.decode("utf-8", "replace")
    if result.returncode:
        raise ValueError(log[-1000:])
    warnings = [line for line in log.splitlines() if "black_start:" in line or "freeze_start:" in line]
    return np.frombuffer(result.stdout, "<i2").astype(float) / 32768, warnings


def track(path, samples):
    signal, rate = read_wav(path)
    if rate != RATE or len(signal) != samples:
        raise ValueError(f"Unexpected rate or sample count in {path}")
    return signal


def check_dialogue(project, scene, timing, decoded):
    """Check the guide routing and find missing or displaced speech in the decoded mix."""
    events = read_json(project / "dialogue.json")
    lines = [(s["id"], line) for s in scene["shots"] for line in s["lines"]]
    size = timing["frames"] * FRAME
    # AAC encoders can pad a partial block at the end.
    if abs(len(decoded) - size) > FRAME:
        raise ValueError("Decoded soundtrack length differs by more than a frame")
    audio, matches = {}, {}
    end = 0
    for (shot, line), event in zip(lines, events, strict=True):
        key = line["id"]
        if (event["shot"] != shot or key in audio or
                any(event[k] != line[k] for k in ("id", "speaker", "voice", "text", "mode"))):
            raise ValueError(f"Inconsistent recording for {key}")
        start = event["at_sample"]
        if start < end:
            raise ValueError(f"Overlapping dialogue at {key}")
        end = start + event["samples"]
        if end > min(size, len(decoded)):
            raise ValueError(f"Truncated dialogue at {key}")
        ref = track(project / "voices" / (key + ".wav"), event["samples"])
        audio[key] = ref
        part = decoded[start:end]
        # Measure the match at the scheduled position, without searching for a better offset.
        power = np.sqrt(np.sum(ref**2) * np.sum(part**2))
        matches[key] = round(float(np.sum(ref * part) / power), 4) if power else 0.
        if matches[key] < (.3 if event["mode"] == "radio" else .65):
            raise ValueError(f"Review missing or mistimed audio at {key} (match {matches[key]})")

    bridges, voiced, first = [], [], 0
    for shot, start, length in zip(scene["shots"], timing["starts"], timing["lengths"], strict=True):
        if start != first or length <= 0:
            raise ValueError(f"Gap in edit at {shot['id']}")
        first += length
        expected = np.zeros(length * FRAME)
        for event in events:
            at = event["at_sample"]
            if at < first * FRAME < at + event["samples"]:
                bridges.append(event["id"])
            if event["mode"] == "onscreen" and shot["visible"] == [event["speaker"]]:
                add_audio(expected, audio[event["id"]], at - start * FRAME)
        guide = track(project / (shot["id"] + "-camera.wav"), len(expected))
        if not np.array_equal(guide, expected):
            raise ValueError(f"Incorrect visible speech on {shot['id']}")
        if np.any(guide):
            voiced.append(shot["id"])
    if first != timing["frames"]:
        raise ValueError("Shot lengths disagree with the film")
    return {"lines": len(lines), "speaking_shots": len(voiced), "bridges": bridges,
            "min_audio_match": min(matches.values(), default=None)}


def costs(project, run, delivery=None, *, photos=ROOT/"work"/"opening-frames", motion=WORK/"story-motion"/"shot-cache"):
    """Distinguish the price of the selected jobs from the work on the last completed run."""
    selection = read_json(project/"take-selection.json")
    takes = {name:selection["attempts"][name][idx] for name, idx in selection["selected"].items()}
    openings = read_json(project/"opening-takes.json")
    performed = project/"performances.json"
    speech = read_json(performed) if performed.is_file() else {}
    missing = []

    def seconds(stage, records, cache=None):
        total = 0.
        before = len(missing)
        for name, item in records.items():
            elapsed = item.get("seconds")
            if not elapsed and cache is not None:
                key = item["key"][:18] if stage=="stills" else item["graph_key"]
                if not re.fullmatch(r"[a-f0-9]{18}|[a-f0-9]{64}", key):
                    raise ValueError(f"Invalid {stage} cache key for {name}")
                receipt = cache/key/"cost.json"
                if receipt.is_file():
                    elapsed = read_json(receipt).get("seconds")
            if not elapsed:
                missing.append(f"{stage}/{name}")
            else:
                total += elapsed
        return round(total, 2) if len(missing)==before else None

    selected = {
        "stills":seconds("stills", openings, photos),
        "motion":seconds("motion", takes, motion),
        "speech":seconds("speech", {k:v for k,v in speech.items() if v["action"]!="original"}),
    }
    durations = [run.get(k) for k in ("frames_seconds","motion_seconds","performance_seconds")]
    return {"selected_job_seconds":selected,"missing_job_times":missing,
            "motion_reused":sum(t["source"]!="generated" for t in takes.values()),
            "run_stage_seconds":round(sum(durations), 2) if None not in durations else None,
            "run_board_wh":run.get("gpu_board_wh"), "export_seconds":delivery["seconds"] if delivery else None}


def review(path, include_costs=False):
    if path.is_dir():
        path = path / "film.mp4"
    social = path.name == "episode.mp4"
    project = path.parents[2] if social else path.parent
    data = read_json(project / "run.json")
    media = data["media"]
    _, _, scene, spec = prefix(project, media["width"], media["height"])
    verified(project / "input.txt", data["input_sha256"])
    state = read_json(project / "continuity.json")
    for key, sha in state["references"].items():
        verified(project / "looks" / (key + ".png"), sha)
    if social:
        delivery = read_json(path.parent / "delivery.json")
        if delivery["film"] != data["sha256"]:
            raise ValueError("Export belongs to a different master")
        outputs = ["episode.mp4"]
        if delivery.get("overlay", True):
            outputs.extend(["captions.ass", "captions.srt"])
        for name in outputs:
            verified(path.parent / name, delivery["files"][name])
        media = delivery["media"]
    else:
        verified(path, data["sha256"])
    timing = spec["timing"]
    if (timing["rate"], timing["fps"]) != (RATE, FPS):
        raise ValueError("Unexpected timeline rate")
    checked = verify_film(path, timing["frames"], media["width"], media["height"])
    check_timestamps(path, timing["frames"])
    decoded, warnings = decode(path)
    result = check_dialogue(project, scene, timing, decoded)
    if include_costs:
        result["costs"] = costs(project, data, delivery if social else None)
    return {"title": scene["title"], "media": checked, "shots": len(scene["shots"]),
            "references": len(state["references"]), **result, "picture_warnings": warnings}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path, help="Episode revision directory, film.mp4 or its exported episode.mp4")
    cli.add_argument("--costs", action="store_true", help="Show selected job times and last run costs separately")
    args = cli.parse_args()
    result = review(args.path.resolve(), args.costs)
    print(json.dumps(result, indent=2))
    if result["picture_warnings"]:
        raise SystemExit(1)
