"""Carry an existing edit forward without sending its shots through inference again."""
import shutil
import wave

import numpy as np

from .casting import read_json, verified
from .finishing import write_shot_list
from .script import dump, shot_ids
from .story_audio import FRAME, RATE


def prefix(project, width, height):
    receipt = read_json(project/"run.json")
    media = receipt["media"]
    if (media["width"],media["height"]) != (width,height):
        raise ValueError("Use the same preview or production size as the edit being extended")
    verified(project/"film.mp4",receipt["sha256"])
    cut = (project/receipt["edit"]).resolve()
    if not cut.is_relative_to((project/"edits").resolve()):
        raise ValueError("The saved edit must live in this project's edits directory")
    scene = read_json(cut/"scene.json")
    spec = read_json(cut/"render.json")
    names = shot_ids(scene)
    if sum(spec["timing"]["lengths"])!=media["frames"] or len(names)!=len(spec["timing"]["lengths"]):
        raise ValueError("Previous shot lengths disagree with the published film")
    for name in names:
        path = cut/"shots"/(name+".mp4")
        if "edit_sha256" in receipt:
            verified(path,receipt["edit_sha256"][name])
        elif not path.is_file():
            raise ValueError(f"Missing previous shot {name}")
    return receipt,cut,scene,spec


def blend_room_tone(left, right, events):
    """Join quiet ambience over 20 ms, keeping every dialogue sample on its frame."""
    # Both sides have their own mix. Reflect a short handle from each bed so
    # the equal-power overlap neither shortens the timeline nor adds silence.
    cut = len(left)//2
    n = min(RATE//100,cut,len(right)//2)
    for line in events:
        start = line["at_sample"]
        if start >= cut:
            n = min(n,start-cut)
        elif "samples" in line:
            n = min(n,cut-start-line["samples"])
        else:
            n = 0  # Old receipt cannot prove this is free of speech.
    if n<2:
        return left,right,0
    a = np.frombuffer(left[-2*n:],"<i2").astype(float)
    b = np.frombuffer(right[:2*n],"<i2").astype(float)
    if max(abs(a).max(),abs(b).max()) > .08*32768:
        return left,right,0  # Protect a practical effect at the join.
    angle = np.linspace(0,np.pi/2,2*n)
    overlap = np.r_[a,a[::-1]]*np.cos(angle) + np.r_[b[::-1],b]*np.sin(angle)
    data = np.rint(overlap).astype("<i2").tobytes()
    return left[:-2*n]+data[:2*n],data[2*n:]+right[2*n:],2*n


def opening_records(project):
    """Include prior photographed shots without charging them to the new shoot."""
    retained = project/"extension.json"
    old = read_json(retained).get("retained_openings",{}) if retained.is_file() else {}
    current = project/"opening-takes.json"
    new = read_json(current) if current.is_file() else {}
    if old.keys() & new.keys():
        raise ValueError("An extended shot conflicts with a retained opening")
    return {**old,**new}


def prepend(base, project, previous):
    """Only the new shots were staged and rendered. Restore the original edit before finishing."""
    receipt,cut,old,old_spec = base
    scene,spec = read_json(project/"scene.json"),read_json(project/"render.json")
    names = shot_ids(old)
    scene["shots"] = old["shots"]+scene["shots"]
    all_names = shot_ids(scene)
    timing,before = spec["timing"],old_spec["timing"]
    frames = before["frames"]
    timing["frames"] += frames
    timing["lengths"] = before["lengths"]+timing["lengths"]
    timing["starts"] = before["starts"]+[frames+t for t in timing["starts"]]
    spec["shot_keys"] = old_spec["shot_keys"]
    (project/"shots").mkdir(exist_ok=True)
    openings = opening_records(previous)
    retained = {}
    for name in names:
        shutil.copyfile(cut/"shots"/(name+".mp4"),project/"shots"/(name+".mp4"))
        shutil.copyfile(cut/(name+"-camera.wav"),project/(name+"-camera.wav"))
        for still in (name,"end_"+name):
            source = previous/"looks"/(still+".png")
            record = openings.get(still,{})
            if record.get("sha256"):
                verified(source,record["sha256"])
                retained[still] = {key:record[key] for key in ("sha256","references") if key in record}
            elif still!=name:
                continue
            shutil.copyfile(source,project/"looks"/source.name)
    shutil.copytree(cut/"voices",project/"voices",dirs_exist_ok=True)
    events = read_json(previous/"dialogue.json")
    events.extend({**e,"at_sample":e["at_sample"]+frames*FRAME} for e in read_json(project/"dialogue.json"))
    effects = read_json(previous/"effects.json") if (previous/"effects.json").is_file() else []
    if (project/"effects.json").is_file():
        for cue in read_json(project/"effects.json"):
            if cue.get("at_sample") is not None:
                cue["at_sample"] += frames*FRAME
            effects.append(cue)
    with wave.open(str(project/"joined.wav"),"wb") as output:
        output.setparams((1,2,RATE,0,"NONE",""))
        parts = []
        for parent,expected in ((cut,frames),(project,timing["frames"]-frames)):
            with wave.open(str(parent/"mix.wav"),"rb") as source:
                if source.getparams()[:4] != (1,2,RATE,expected*FRAME):
                    raise ValueError(f"Soundtrack length or sample format changed in {parent}")
                parts.append(source.readframes(source.getnframes()))
                if len(parts[-1])!=expected*FRAME*2:
                    raise ValueError(f"Truncated soundtrack in {parent}")
        head,tail,blended = blend_room_tone(*parts,events)
        output.writeframes(head)
        output.writeframes(tail)
    (project/"joined.wav").replace(project/"mix.wav")
    dump(project/"scene.json",scene)
    dump(project/"render.json",spec)
    dump(project/"dialogue.json",events)
    dump(project/"effects.json",effects)
    dump(project/"extension.json",{"version":previous.name,"film_sha256":receipt["sha256"],"retained_openings":retained,
                                    "retained_shots":names,"retained_frames":frames,"room_tone_blend_samples":blended})
    write_shot_list(project, all_names, timing["lengths"])
    return timing
