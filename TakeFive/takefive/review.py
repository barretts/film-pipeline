"""Check the actual episode and its recorded dialogue. Run with python -m takefive.review PATH."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import subprocess

import numpy as np

from .audio import RATE, read_wav
from .casting import read_json, verified
from . import extension
from .production import verify_film
from .script import FPS, ROOT, WORK, binary, digest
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


def effect_matches(events,decoded):
    """Measure known tones at their exact sample, with no search for a better offset."""
    from .story_audio import practical
    starts=sorted({row["at_sample"] for row in events if row.get("at_sample") is not None})
    report=[]
    for cue in events:
        start=cue.get("at_sample")
        match=None
        if start is not None and cue["cue"] in ("shopbell","scanner","approved"):
            if not 0<=start<len(decoded):
                raise ValueError(f'{cue["shot"]} sound falls outside the finished movie')
            # Use only the audible window of this reproducible effect. Other library
            # sounds use random textures or a user recording and have no such template.
            # A bell can decay into a second cue. Measure only up to that cue.
            stop=next((time for time in starts if time>start),len(decoded))
            reference=np.zeros(min(2*RATE,min(stop,len(decoded))-start))
            practical(reference,cue,0,len(reference),None,offset=0)
            active=np.flatnonzero(abs(reference)>1e-5)
            if len(active) and active[-1]>=RATE//100:
                reference=reference[:active[-1]+1]
                part=decoded[start:start+len(reference)]
                power=math.sqrt(float(np.sum(reference**2)*np.sum(part**2)))
                match=round(float(np.sum(reference*part))/power,4) if power else 0.
        report.append(dict(shot=cue["shot"],cue=cue["cue"],event=cue.get("event"),
                           seconds=round(start/RATE,4) if start is not None else None,
                           waveform_match=match))
    return report


def check_dialogue(project, scene, timing, decoded, *, stems=None):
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
        guide = track((stems or project) / (shot["id"] + "-camera.wav"), len(expected))
        if not np.array_equal(guide, expected):
            raise ValueError(f"Incorrect visible speech on {shot['id']}")
        if np.any(guide):
            voiced.append(shot["id"])
    if first != timing["frames"]:
        raise ValueError("Shot lengths disagree with the film")
    return {"lines": len(lines), "speaking_shots": len(voiced), "bridges": bridges,
            "min_audio_match": min(matches.values(), default=None)}


def legacy_photo_cost(folder,expected):
    """Older migrated stills sometimes left their cost with the original cache entry."""
    from .finishing import checksum
    graph = folder/"graph.json"
    if not graph.is_file() or not expected:
        return None
    record = read_json(graph)
    old = folder.parent/digest(record["graph"],record["references"])[:18]
    receipt = old/"cost.json"
    if receipt.is_file() and any(checksum(path)==expected for path in (old/"accepted"/"look").glob("*.png")):
        return read_json(receipt).get("seconds")
    return None


def recorded_stages(project):
    """Sum this revision's recorded GPU stages, including work stopped before a movie was saved."""
    path = project/"costs.jsonl"
    if not path.is_file():
        return None
    seconds, energy, interrupted, missing = [], [], 0, 0
    for line in path.read_bytes().splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            duration, wh = row["seconds"], row["board_wh"]
            if (type(duration) not in (float,int) or duration < 0 or not math.isfinite(duration)
                    or type(row["finished"]) is not bool):
                raise ValueError
        except (ValueError, TypeError, KeyError, OverflowError):
            # A partial write or missing reading cannot justify a zero-cost claim.
            missing += 1
            continue
        seconds.append(duration)
        interrupted += int(not row["finished"])
        if type(wh) in (float,int) and 0 <= wh < math.inf:
            energy.append(wh)
        else:
            missing += 1
    if not seconds and not missing:
        return None
    return dict(stages=len(seconds),interrupted=interrupted,missing=missing,
                seconds=round(sum(seconds),2) if seconds else None,
                board_wh=None if missing else round(sum(energy),4))


def selected_concerns(selection):
    """Retain measurable concerns on the chosen takes even when neither option was better."""
    result=[]
    for shot,index in selection.get("selected",{}).items():
        inspection=selection["attempts"][shot][index].get("inspection",{})
        face=inspection.get("dialogue",{})
        if face.get("direction_warning"):
            issue=f"Check the eyeline. Blender faces screen {face['guide_side']}, possible {face['direction_warning']}."
            if face.get("direction_frames"):
                issue+=f" From {face['direction_start']/24:.2f} s into the shot for {face['direction_frames']/24:.2f} s."
            result.append(dict(shot=shot,issue=issue,reason="screen direction"))
        for reason in inspection.get("review",[]):
            if reason=="screen direction" and face.get("direction_warning"):
                continue
            description={"speech timing":"Check mouth timing against the line",
                         "locked camera drift":"Check for movement in the locked camera",
                         "change in stationary insert":"Check for movement around the fixed object"}.get(reason,reason)
            lag=inspection.get("dialogue",{}).get("mouth_lag_frames")
            if reason=="speech timing" and lag:
                description+=f" · estimate {abs(lag)} frames {'early' if lag<0 else 'late'}"
            result.append(dict(shot=shot,issue=description,reason=reason))
    return result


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
                elif stage=="stills":
                    elapsed = legacy_photo_cost(cache/key,item.get("sha256"))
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
    return {"selected_job_seconds":selected,"missing_job_times":missing,"recorded_stages":recorded_stages(project),
            "selected_concerns":selected_concerns(selection),
            "motion_reused":sum(t["source"]!="generated" for t in takes.values()),
            "run_stage_seconds":round(sum(durations), 2) if None not in durations else None,
            "run_board_wh":run.get("gpu_board_wh"), "export_seconds":delivery["seconds"] if delivery else None}


def prop_cuts(project, scene, timing, state, prop):
    """Trace real reference inputs. A matching hash alone can't certify a visible result."""
    from .prop_photos import photo
    info = state.get("props",{}).get(prop,{})
    openings = extension.opening_records(project)
    recipes = project/"opening-frames.json"
    planned = read_json(recipes)["shots"] if recipes.is_file() else {}
    cuts = []
    for shot, start, length in zip(scene["shots"],timing["starts"],timing["lengths"],strict=True):
        if prop not in shot.get("props",{}):
            continue
        name = shot["id"]
        obj = shot.get("objects",{}).get(prop,{})
        key = photo(prop,info,obj.get("start"))
        expected = state["references"].get(key)
        if not expected or openings.get(name,{}).get("references",{}).get(key)!=expected:
            raise ValueError(f"{name} has no matching opening reference for {prop} in {project}")
        if obj:
            verified(project/"looks"/(key+".png"),expected)
        if sha := openings[name].get("sha256"):
            verified(project/"looks"/(name+".png"),sha)
        moving = obj and obj["start"]!=obj["end"]
        cuts.append({"shot":name,"holder":shot["props"][prop],"location":shot["place"],
                     "frame":start if moving else start+min(FPS//2,length//2)})
        if obj:
            cuts[-1].update(asset=obj["start"]["asset"],reference_sha256=expected,
                            holder=obj["start"]["holder"] or shot["place"])
        # The hand or position can change without changing the product photo.
        # Show both ends of that action and verify the actual last-frame inputs.
        end = "end_"+name
        if moving and (end in openings or end in planned):
            last = photo(prop,info,obj["end"])
            final = state["references"].get(last)
            record = openings.get(end,{})
            refs = record.get("references",{})
            # An authored pose edit can use the verified opening directly.
            # That proves the same object only when its state has not changed.
            via_opening = (last==key and last not in refs and refs.get(name)
                           and refs[name]==openings[name].get("sha256"))
            if not final or (refs.get(last)!=final and not via_opening) or not record.get("sha256"):
                raise ValueError(f"{name} has no matching ending reference for {prop} in {project}")
            verified(project/"looks"/(last+".png"),final)
            verified(project/"looks"/(end+".png"),record["sha256"])
            cuts[-1]["phase"] = "start"
            cuts.append({**cuts[-1],"frame":start+length-1,"phase":"end",
                         "holder":obj["end"]["holder"] or shot["place"],
                         "asset":obj["end"]["asset"],"reference_sha256":final})
    if not cuts:
        raise ValueError(f"No shots show {prop} in {project}")
    return {"name":prop,"reference_sha256":cuts[0].get("reference_sha256",expected),"cuts":cuts}


def prop_sheet(paths, results, target):
    """Decode frames from verified movies so changes in appearance are easy to see."""
    from PIL import Image, ImageDraw, ImageFont
    for older,newer in zip(results,results[1:]):
        if older["prop"]["cuts"][-1].get("reference_sha256",older["prop"]["reference_sha256"]) != newer["prop"]["reference_sha256"]:
            raise ValueError("The prop reference changed between episodes")
    if target.suffix.lower() not in (".png",".jpg",".jpeg"):
        raise ValueError("Use a .png or .jpg file for the prop review")
    cells = [(p,c) for p,r in zip(paths,results,strict=True) for c in r["prop"]["cuts"]]
    w,h = 324,576
    columns = min(4,len(cells))
    board = Image.new("RGB",((w+10)*columns+10,(h+82)*((len(cells)+columns-1)//columns)+10),"#101b1d")
    draw = ImageDraw.Draw(board)
    try:
        bold = ImageFont.truetype("segoeuib.ttf",20)
        normal = ImageFont.truetype("segoeui.ttf",18)
    except OSError:
        bold = normal = ImageFont.load_default()
    for i,(path,cut) in enumerate(cells):
        video = path/"film.mp4" if path.is_dir() else path
        episode = video.parents[3 if video.name=="episode.mp4" else 1].name.upper()
        x,y = 10+(i%columns)*(w+10),10+(i//columns)*(h+82)
        rgb = subprocess.check_output([binary("ffmpeg"),"-v","error","-ss",str(cut["frame"]/FPS),
              "-i",video,"-frames:v","1","-vf",f"scale={w}:{h}:flags=lanczos",
              "-f","rawvideo","-pix_fmt","rgb24","pipe:1"])
        board.paste(Image.frombytes("RGB",(w,h),rgb),(x,y+34))
        phase = "   /   "+cut["phase"].upper() if cut.get("phase") else ""
        draw.text((x+4,y+1),f"{episode}   /   {cut['shot'].upper()}{phase}",font=bold,fill="#efc47c")
        label = cut["location"]
        if cut.get("holder") and cut["holder"]!=label:
            label += "   /   "+cut["holder"]
        draw.text((x+4,y+h+41),f"{label}   /   {cut['frame']/FPS:.2f} s",font=normal,fill="#f2f1e7")
    board.save(target,quality=94,subsampling=0)


def watch_source(path):
    """Find the exact delivery beside a Watch link even if another edit is now current."""
    path = path.resolve()
    if path.parent.parent.name.casefold()!="watch" or path.suffix.lower()!=".mp4":
        return path
    from .dailies import h, url
    from .finishing import checksum
    link = path.with_suffix(".html")
    number = re.fullmatch(r"(\d{2,4})(?:-preview)?",path.stem)
    if not (number and path.is_file() and link.is_file()):
        raise ValueError("Choose a finished Watch movie with its matching HTML link, or the original episode.mp4")
    home = path.parents[2]
    output = ROOT/"output"/"series" if home==ROOT else home
    folder = output/path.parent.name/("e"+number[1])
    # Compare links to known local projects. Never follow a path supplied by the HTML.
    page = link.read_text(encoding="utf8")
    matches = [p for p in folder.glob("*") if re.fullmatch("[0-9a-f]{16}",p.name)
               and (p/"run.json").is_file() and f'href="{h(url(path.parent,p/"review.html"))}"' in page]
    if len(matches)!=1:
        raise ValueError(f"Cannot identify the episode revision linked by {link}")
    sha = checksum(path)
    for receipt in sorted((matches[0]/"exports").glob("*/delivery.json")):
        if read_json(receipt)["files"].get("episode.mp4")==sha:
            return verified(receipt.parent/"episode.mp4",sha)
    raise ValueError(f"The Watch copy does not match any export of {matches[0]}")


def episode_folder(path):
    path = watch_source(path)
    return path if path.is_dir() else path.parents[2] if path.name=="episode.mp4" else path.parent


def compare_edits(before, after):
    """Report continuity between adjacent episodes or picture reuse within one episode."""
    from .screenplay import tag
    first,second = (episode_folder(p.resolve()) for p in (before,after))
    run,latest = (read_json(p/"run.json") for p in (first,second))
    a,b = (read_json(p/"scene.json")["shots"] for p in (first,second))
    if first.parent==second.parent:
        def beats(shots):
            result = {s.get("beat_id",s["id"]):s["id"] for s in shots}
            if len(result)!=len(shots):
                raise ValueError("Repeated beat names in an extended edit. Compare the individual cuts instead.")
            return result
        old,new = beats(a),beats(b)
        common = [k for k in new if k in old]
        if not run.get("edit_sha256") or not latest.get("edit_sha256"):
            raise ValueError("Comparing revisions needs the per-shot edit checksums")
        same = [key for key in common if run["edit_sha256"][old[key]]==latest["edit_sha256"][new[key]]]
        return dict(revision=first.name,unchanged=[new[k] for k in same],
                    renumbered={old[k]:new[k] for k in same if old[k]!=new[k]},
                    changed=[new[k] for k in common if k not in same],
                    added=[new[k] for k in new if k not in old],removed=[old[k] for k in old if k not in new])
    if first.parent.parent!=second.parent.parent or latest.get("previous")!=first.name:
        raise ValueError(f"{second} did not continue {first}. Compare the actual preceding revision.")
    old,new = (read_json(p/"continuity.json") for p in (first,second))
    matched,changed = [],[]
    def compare(label,left,right):
        (matched if left is not None and left==right else changed).append(label)
    active = set()
    for shot in b:
        active.update(shot["visible"])
        active.update(line["speaker"] for line in shot["lines"])
    for name in sorted(active & old["people"].keys()):
        role = old["people"][name]
        cast = new["people"][name]
        compare(f"{name} portrait",old["references"].get(role["portrait"]),new["references"].get(cast["portrait"]))
        for side,key in sorted(role.get("views",{}).items()):
            current = cast.get("views",{}).get(side)
            compare(f"{name} {side}",old["references"].get(key),new["references"].get(current))
        compare(f"{name} voice",role["voice"],cast["voice"])
        worn = next((s["wardrobe"][name] for s in b if name in s["visible"]),None)
        if worn is not None:
            compare(f"{name} wardrobe",role["wardrobe"],worn)
    for place in sorted({s["place"] for s in b} & old["places"].keys()):
        plate = "set_"+tag(place)
        compare(f"{place} set",old["references"].get(plate),new["references"].get(plate))
    for prop in sorted({k for s in b for k in s["props"]} & old["props"].keys()):
        from .prop_photos import photo
        info = old["props"][prop]
        key = photo(prop,info,info.get("physical"))
        first_seen = next(s for s in b if prop in s["props"])
        opening = first_seen.get("objects",{}).get(prop,{}).get("start")
        compare("@"+prop,old["references"].get(key),
                new["references"].get(photo(prop,new["props"][prop],opening)))
    # Check the images actually fed to each opening as well as the series library.
    # A new reverse angle or outfit can legitimately require a new reference.
    references = None
    if (second/"opening-takes.json").is_file():
        openings = extension.opening_records(second)
        reused,fresh = set(),set()
        for shot in b:
            for key,value in openings.get(shot["id"],{}).get("references",{}).items():
                if not key.startswith(("look_","angle_","face_","prop_","set_")):
                    continue
                if not value or new["references"].get(key)!=value:
                    raise ValueError(f'{shot["id"]} did not use the recorded {key} image')
                if key in old["references"]:
                    if old["references"][key]==value:
                        reused.add(key)
                    elif key not in changed:
                        changed.append(key)
                else:
                    fresh.add(key)
        references = dict(reused=sorted(reused),added=sorted(fresh))
    return dict(continued_from=first.name,matched=matched,review_changes=changed,
                new_cast=sorted(active-old["people"].keys()),opening_images=references)


def review(path, include_costs=False, prop=None):
    path = watch_source(path)
    if path.is_dir():
        path = path / "film.mp4"
    social = path.name == "episode.mp4"
    project = path.parents[2] if social else path.parent
    data = read_json(project / "run.json")
    media = data["media"]
    _, cut, scene, spec = extension.prefix(project, media["width"], media["height"])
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
    result = check_dialogue(project, scene, timing, decoded,stems=cut if "cut_shifts" in spec else None)
    if (project/"effects.json").is_file():
        events=read_json(project/"effects.json")
        if events:
            result["effects"]=effect_matches(events,decoded)
    if prop:
        result["prop"] = prop_cuts(project,scene,timing,state,prop)
    if include_costs:
        result["costs"] = costs(project, data, delivery if social else None)
    return {"title": scene["title"], "media": checked, "shots": len(scene["shots"]),
            "references": len(state["references"]), **result, "picture_warnings": warnings}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path, nargs="+", help="Watch movie, episode revision directory, film.mp4 or exported episode.mp4")
    cli.add_argument("--costs", action="store_true", help="Show selected job times and last run costs separately")
    cli.add_argument("--html",action="store_true",help="Regenerate each local review.html alongside the master")
    cli.add_argument("--watch-copy",type=Path,help="Refresh the review link beside an existing, matching Watch MP4")
    cli.add_argument("--compare",action="store_true",help="Check returning cast and sets, or compare retained cuts between revisions")
    cli.add_argument("--prop",help="Verify this prop's opening and ending references and report the relevant cuts")
    cli.add_argument("--sheet",type=Path,help="Compare a prop across the supplied edits in one PNG or JPEG")
    args = cli.parse_args()
    if args.sheet and not args.prop:
        cli.error("Choose a prop for the sheet with --prop")
    if args.compare and len(args.path)<2:
        cli.error("Give at least two revisions in story or edit order")
    if args.watch_copy and len(args.path)!=1:
        cli.error("Give one movie for --watch-copy")
    paths = [watch_source(p) for p in args.path]
    results = [review(p,args.costs,args.prop) for p in paths]
    if args.compare:
        for i in range(1,len(paths)):
            results[i]["comparison"] = compare_edits(paths[i-1],paths[i])
    if args.html or args.watch_copy:
        from .dailies import write, watch_link
        for p,result in zip(paths,results,strict=True):
            project = episode_folder(p)
            result["review"] = str(write(project,None if p.is_dir() else p))
            if args.watch_copy:
                result["watch_review"] = str(watch_link(project,p/"film.mp4" if p.is_dir() else p,args.watch_copy.resolve()))
    if args.sheet:
        prop_sheet(paths,results,args.sheet)
    print(json.dumps(results[0] if len(results)==1 else results, indent=2))
    if any(r["picture_warnings"] for r in results):
        raise SystemExit(1)
