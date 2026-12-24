"""Read-only local production checks. No model downloads or server launches."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from . import alignment, director, voices
from .script import ROOT, WORK, binary


def file(path, expected=None):
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"Missing or empty file {path}")
    if expected:
        with path.open("rb") as stream:
            if hashlib.file_digest(stream,"sha256").hexdigest()!=expected:
                raise ValueError(f"File differs from the installation receipt: {path}")
    return path.name


def inspect(runtime,deep=False):
    from generation.setup_h3 import WEIGHTS, NODES, FL2VA, FL2VA_SHA256, fl2va_receipt, REFMOD, REFMOD_FILES
    result = []
    def check(name,fn,optional=False):
        try:
            note = fn()
            status = "ready"
        except (ValueError,OSError,KeyError,subprocess.SubprocessError) as exc:
            note = str(exc)
            status = "optional" if optional else "missing"
        result.append(dict(item=name,status=status,detail=str(note)))
    for name in ("ffmpeg","ffprobe","blender","llama-completion","piper"):
        check(name,lambda:binary(name))
    def prop_library():
        from .prop_library import catalog, DOCKS, PAIRS
        db = catalog()
        for keys in (*PAIRS,*DOCKS.items()):
            for key in keys:
                db.prop(key)
        from steering.furniture import ROOMS, layout
        for room in ROOMS:
            layout(room)
        surfaces = sum(len(o["surfaces_cm"]) for o in db.assets.values())
        return f"{len(db.assets)} models, {surfaces} surfaces, library digest matched"
    check("Blender prop library",prop_library)
    check("local planner",lambda:file(director.local_model()))
    check("Python",lambda:file(runtime/"inference-env/Scripts/python.exe"))
    check("OpenCV and face review",lambda:subprocess.check_output(
        [runtime/"sync/python.exe","-I","-B","-c","import cv2,mediapipe as m; print(m.solutions.face_mesh.__name__)"],
        text=True,stderr=subprocess.DEVNULL,timeout=40).strip(),True)
    for name in ("kristin","ryan"):
        for ext in ("onnx","onnx.json"):
            check(f"Piper {name} {ext}",lambda:file(runtime/"voices"/f"en_US-{name}-medium.{ext}"))
    check("Kokoro",lambda:", ".join(file(p) for p in voices.installation()),True)
    def alignment_ready():
        folder = runtime/"whisper"
        for dep in ("whisper","tiktoken","numba","llvmlite"):
            file(folder/dep/"__init__.py")
        return file(folder/"base.en.pt",alignment.MODEL)
    check("Word timing",alignment_ready,True)
    def comfy():
        expected = json.loads((ROOT/"generation/machine.json").read_bytes())["tested_comfy_version"]
        file(runtime/"comfyui/main.py")
        text = (runtime/"comfyui/comfyui_version.py").read_text(encoding="utf8")
        if not re.search(r'''__version__\s*=\s*["']'''+re.escape(expected)+r'''["']''',text):
            raise ValueError(f"Expected tested ComfyUI {expected}. Inspect runtime/comfyui before rendering.")
        return expected
    check("ComfyUI",comfy)
    models = runtime/"h3-models"
    def h3():
        if json.loads((models/"installed.json").read_bytes())!=WEIGHTS:
            raise ValueError("Run generation/setup_h3.py against the local model library.")
        for name,sha in WEIGHTS.items():
            file(models/name,sha if deep else None)
        return f"{len(WEIGHTS)} files, "+("all digests matched" if deep else "sizes nonzero and receipt matched")
    def first_frame():
        if json.loads((models/"fl2va.json").read_bytes())!=fl2va_receipt(models):
            raise ValueError("Verify FL2VA again with generation/setup_h3.py --fl2va")
        return file(models/FL2VA,FL2VA_SHA256 if deep else None)
    check("H3",h3)
    check("FL2VA",first_frame,True)
    for rel,(_,sha) in NODES.items():
        check("H3 "+rel,lambda:file(runtime/"h3-nodes"/rel,sha))
    def verified_refmod():
        for name,sha in REFMOD_FILES.items():
            file(runtime/"h3-nodes"/REFMOD/name,sha)
        return f"{len(REFMOD_FILES)} files verified, loaded only on request"
    check("RefMod",verified_refmod,True)
    for name in ("diffusion_models/flux-2-klein-4b-fp8.safetensors","text_encoders/qwen_3_4b.safetensors","vae/flux2-vae.safetensors"):
        check("FLUX",lambda:file(runtime/"generation-models"/name))
    check("Disk",lambda:f"{shutil.disk_usage(WORK if WORK.exists() else ROOT).free/2**30:.1f} GiB free")
    check("GPU, free / total MiB",lambda:subprocess.check_output(
        ["nvidia-smi","--query-gpu=name,memory.free,memory.total","--format=csv,noheader,nounits"],
        text=True,timeout=15,stderr=subprocess.DEVNULL).strip())
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--deep",action="store_true",help="Hash the large H3 checkpoints too")
    cli.add_argument("--json",action="store_true",help="Print the machine-readable report")
    args = cli.parse_args()
    rows = inspect(ROOT/"runtime",args.deep)
    if args.json:
        print(json.dumps(rows,indent=2))
    else:
        for row in rows:
            print(f'{row["status"]:9} {row["item"]}  {row["detail"]}')
    return int(any(row["status"]=="missing" for row in rows))


if __name__=="__main__":
    sys.exit(main())
