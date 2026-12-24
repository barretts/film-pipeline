"""Verify and preserve local shot takes independently of the current edit."""
import json
import os
import shutil
import uuid
from PIL import Image
from takefive.finishing import checksum
from takefive.production import probe
from takefive.script import dump


def content_graph(graph, media):
    """Hash input bytes at their graph ports. File labels only identify the current edit."""
    result = {}
    for key,node in graph.items():
        inputs = node["inputs"].copy()
        field = {"LoadAudio":"audio","LoadImage":"image","LoadVideo":"file"}.get(node["class_type"])
        if field:
            inputs[field] = media[inputs[field]]
        if node["class_type"] in ("SaveImage","SaveVideo"):
            inputs.pop("filename_prefix",None)
        result[key] = {**node,"inputs":inputs}
    return result


def cached_asset(folder, kind, name):
    """A content-addressed cache entry may have been saved under another shot number."""
    candidate = saved(folder,kind,name)
    if candidate:
        return candidate
    for receipt in (folder/"accepted"/kind).glob("*.json"):
        if candidate := saved(folder,kind,receipt.stem):
            return candidate
    return None


def saved(job, kind, name):
    out = job/"accepted"/kind/(name+(".png" if kind=="look" else ".mp4"))
    receipt = out.with_suffix(".json")
    if out.is_file() and receipt.is_file() and json.loads(receipt.read_text(encoding="utf-8"))["sha256"]==checksum(out):
        return out
    return None


def accept(source, job, kind, name, plan):
    d = job/"accepted"/kind
    d.mkdir(parents=True,exist_ok=True)
    ext = ".png" if kind=="look" else ".mp4"
    target = d/(name+ext)
    tmp = d/(uuid.uuid4().hex+ext)
    try:
        if kind=="look":
            with Image.open(source) as im:
                im.verify()
            shutil.copyfile(source,tmp)
        else:
            spec = next(s for s in probe(source)["streams"] if s["codec_type"]=="video")
            shot = plan["shots"][name]
            if not shot["frames"]<=int(spec["nb_frames"])<=shot["guide_frames"]:
                raise ValueError("Generated frame count differs from the prepared cut for "+name)
            if (spec["width"],spec["height"],spec["avg_frame_rate"]) != (plan["direction"]["camera_width"],plan["direction"]["camera_height"],"24/1"):
                raise ValueError("Generated framing or rate differs from the prepared shot "+name)
            shutil.copyfile(source,tmp)
        sig = checksum(tmp)
        os.replace(tmp,target)
        record = d/(uuid.uuid4().hex+".json")
        dump(record,{"sha256":sig,"original":source.name})
        os.replace(record,target.with_suffix(".json"))
    finally:
        tmp.unlink(missing_ok=True)
    return target
