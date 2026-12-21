"""Slip the picture cut using real frames from the same performance. Sound never moves."""
import json
import os
import shutil
import wave

from .finishing import checksum
from .production import probe, staging
from .script import WORK, dump

HOME=WORK/"story-motion"/"handles"


def capture(graph,name):
    """Add an untrimmed output to an already decoded batch, with no second sampling job."""
    trim=next((node["inputs"] for node in graph.values() if node["class_type"]=="ImageFromBatch"),None)
    if trim is None:
        return None
    first=max(int(k) for k in graph)+1
    key=str(first+1)
    graph[str(first)]=dict(class_type="CreateVideo",inputs=dict(images=trim["image"],fps=24))
    graph[key]=dict(class_type="SaveVideo",inputs={"video":[str(first),0],"format":"mp4",
                   "format.codec":"auto","filename_prefix":"source-"+name})
    return dict(output=key,head=trim["batch_index"],length=trim["length"])


def count(path):
    stream=next(s for s in probe(path)["streams"] if s["codec_type"]=="video")
    if stream["avg_frame_rate"]!="24/1":
        raise ValueError("Use 24 fps source material for a frame-accurate reaction cut")
    return int(stream["nb_frames"])


def remember(trimmed,source,record,home=HOME):
    """Retain native speech handles under the exact selected picture hash, even after a renumbering."""
    key=checksum(trimmed)
    frames=count(source)
    head=record["head"]
    if head<0 or frames<head+record["length"]:
        raise ValueError("The untrimmed picture ends before the selected take")
    home.mkdir(exist_ok=True,parents=True)
    with staging(home) as scratch:
        full=scratch/"full.mp4"
        shutil.copyfile(source,full)
        dump(scratch/"receipt.json",dict(trimmed=key,source=checksum(full),frames=frames,head=head,
                                        length=record["length"]))
        os.replace(full,home/(key+".mp4"))
        os.replace(scratch/"receipt.json",home/(key+".json"))


def window(take,frames,home=HOME):
    key=checksum(take)
    receipt=home/(key+".json")
    full=home/(key+".mp4")
    if receipt.is_file() and full.is_file():
        info=json.loads(receipt.read_bytes())
        if (info["trimmed"]==key and info["length"]==frames and checksum(full)==info["source"]
                and info["frames"]>=frames+info["head"] and info["head"]>=0):
            return full,info["head"],info["frames"]-frames-info["head"]
    return take,0,max(0,count(take)-frames)


def material(takes,names,timing):
    rows={}
    for name,length in zip(names,timing["lengths"],strict=True):
        if name in takes:
            path,left,right=window(takes[name],length)
            rows[name]=dict(head=left,tail=right,take=checksum(takes[name]),source=checksum(path))
    return rows


def retained(project):
    """Read a new receipt or recover available tail lengths from a verified older take cache."""
    recorded=project/"handles.json"
    if recorded.is_file():
        return json.loads(recorded.read_bytes())
    selection=project/"take-selection.json"
    if not selection.is_file():
        return {}
    saved=json.loads(selection.read_bytes())
    plan=json.loads((project/"director.json").read_bytes())
    names=[s["id"] for s in plan["shots"]]
    clock=json.loads((project/"render.json").read_bytes())["timing"]
    takes={}
    for name,index in saved["selected"].items():
        take=saved["attempts"][name][index]
        graph=take.get("graph_key","")
        if len(graph)!=64 or any(c not in "0123456789abcdef" for c in graph):
            continue
        folder=WORK/"story-motion"/"shot-cache"/graph/"accepted"/"picture"
        for path in folder.glob("*.mp4"):
            if checksum(path)==take["sha256"]:
                takes[name]=path
                break
    return material(takes,names,clock)


def published_timing(rev):
    """The rehearsal keeps its own clock. Scrub the released picture using the selected cuts."""
    slip=rev/"cut-timing.json"
    if slip.is_file():
        return json.loads(slip.read_bytes())
    return json.loads((rev/"render.json").read_bytes())["timing"]


def cuts(names,timing,shifts,available):
    """Move a cut after a named shot by a signed number of frames. Never stretch picture or sound."""
    if not shifts:
        return timing,{}
    impossible=set(shifts)-set(names[:-1])
    if impossible:
        raise ValueError(f"Choose a shot with another shot after it. No cut follows {sorted(impossible)}")
    delta=[0]+[shifts.get(n,0) for n in names]
    offsets={}
    starts=[]
    lengths=[]
    for i,name in enumerate(names):
        length=timing["lengths"][i]+delta[i+1]-delta[i]
        if length<1:
            raise ValueError(f"This cut would remove {name}")
        starts.append(timing["starts"][i]+delta[i])
        lengths.append(length)
        if not (delta[i] or delta[i+1]):
            continue
        left=max(0,-delta[i])
        right=max(0,delta[i+1])
        media=available.get(name,{})
        for side,requested in (("head",left),("tail",right)):
            retained=media.get(side,0)
            if requested>retained:
                raise ValueError(f"{name} has {retained} {side} frames. This cut needs {requested-retained} "
                                 f"additional frames at its {side}. Choose a smaller shift or generate a longer take.")
        expanded=bool(left or right)
        offsets[name]=dict(first=(media["head"] if expanded else 0)+delta[i],
                           shift=delta[i],expanded=expanded)
    return dict(timing,starts=starts,lengths=lengths),offsets


def apply(takes,names,spec,shifts,crops,available):
    original=spec["timing"]
    timing,offsets=cuts(names,original,shifts,available)
    sources=dict(takes)
    for i,name in enumerate(names):
        if name not in offsets:
            continue
        edit=offsets[name]
        if edit["expanded"]:
            path,head,tail=window(takes[name],original["lengths"][i])
            if checksum(path)!=available[name]["source"] or head!=available[name]["head"]:
                raise ValueError(f"Handle source changed for {name}. Check its retained picture.")
            sources[name]=path
        crop=crops.setdefault(name,{})
        if "reaction_lead" in crop:
            raise ValueError(f"Remove the earlier reaction replacement before moving the cut on {name}")
        crop["first_frame"]=edit["first"]
    spec.update(timing=timing,source_timing=original,cut_shifts=shifts)
    return sources


def camera_stems(folder,names,spec):
    """Update the visible speech track in the export only. The source stem and continuous mix stay intact."""
    old,new=spec["source_timing"],spec["timing"]
    for i,name in enumerate(names):
        shift=new["starts"][i]-old["starts"][i]
        length=new["lengths"][i]
        if not shift and length==old["lengths"][i]:
            continue
        path=folder/(name+"-camera.wav")
        with wave.open(str(path),"rb") as src:
            if src.getparams()[:3]!=(1,2,48000):
                raise ValueError(f"Unexpected guide audio format on {name}")
            data=src.readframes(src.getnframes())
        step=2000*2
        trimmed=(bytes(max(0,-shift)*step)+data[max(0,shift)*step:])[:length*step]
        with wave.open(str(path),"wb") as dst:
            dst.setparams((1,2,48000,0,"NONE",""))
            dst.writeframes(trimmed.ljust(length*step,b"\0"))
