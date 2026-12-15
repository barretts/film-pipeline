"""Carry an existing edit forward without sending its shots through inference again."""
import shutil
import wave

from .casting import read_json, verified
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
    for name in names:
        shutil.copyfile(cut/"shots"/(name+".mp4"),project/"shots"/(name+".mp4"))
        shutil.copyfile(cut/(name+"-camera.wav"),project/(name+"-camera.wav"))
        shutil.copyfile(previous/"looks"/(name+".png"),project/"looks"/(name+".png"))
    shutil.copytree(cut/"voices",project/"voices",dirs_exist_ok=True)
    events = read_json(previous/"dialogue.json")
    events.extend({**e,"at_sample":e["at_sample"]+frames*FRAME} for e in read_json(project/"dialogue.json"))
    with wave.open(str(project/"joined.wav"),"wb") as output:
        output.setparams((1,2,RATE,0,"NONE",""))
        for parent,expected in ((cut,frames),(project,timing["frames"]-frames)):
            with wave.open(str(parent/"mix.wav"),"rb") as source:
                if source.getparams()[:4] != (1,2,RATE,expected*FRAME):
                    raise ValueError(f"Soundtrack length or sample format changed in {parent}")
                output.writeframes(source.readframes(source.getnframes()))
    (project/"joined.wav").replace(project/"mix.wav")
    dump(project/"scene.json",scene)
    dump(project/"render.json",spec)
    dump(project/"dialogue.json",events)
    dump(project/"extension.json",{"version":previous.name,"film_sha256":receipt["sha256"],
                                    "retained_shots":names,"retained_frames":frames})
    (project/"edit.ffconcat").write_text("ffconcat version 1.0\n"+"".join(f"file shots/{n}.mp4\n" for n in all_names),
                                         encoding="ascii")
    return timing
