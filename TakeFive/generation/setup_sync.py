"""Install the local speech renderer from a prepared, trusted offline runtime."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FILES = ("musetalkV15/musetalk.json","musetalkV15/unet.pth",
         "sd-vae/config.json","sd-vae/diffusion_pytorch_model.bin",
         "whisper/config.json","whisper/preprocessor_config.json","whisper/pytorch_model.bin")


def install(python,packages,models):
    target = ROOT/"runtime"/"sync"
    if (target/"installed.json").exists():
        raise FileExistsError("The speech runtime is already installed")
    for path in [python/"python.exe",packages/"torch"/"__init__.py",*(models/p for p in FILES)]:
        if not path.is_file():
            raise FileNotFoundError(path)

    def copy(source,out):
        if Path(out).exists():
            if not os.path.samefile(source,out) and os.path.getsize(source)!=os.path.getsize(out):
                raise ValueError(f"Unexpected existing file {out}")
            return
        try:
            os.link(source,out)
        except OSError:
            shutil.copy2(source,out)

    # Use an isolated interpreter. No packages are added to the ComfyUI environment.
    ignore = shutil.ignore_patterns("__pycache__","*.pyc","*.whl",".cache")
    target.mkdir(parents=True,exist_ok=True)
    for name in ("DLLs","Lib"):
        shutil.copytree(python/name,target/name,copy_function=copy,ignore=ignore,dirs_exist_ok=True)
    for p in python.iterdir():
        if p.suffix.lower() in (".dll",".exe",".txt"):
            copy(p,target/p.name)
    print("Preparing the speech environment",flush=True)
    bootstrap = shutil.ignore_patterns("setuptools","setuptools-*.dist-info","pip","pip-*.dist-info",
                                       "_distutils_hack","distutils-precedence.pth")
    def ignore_packages(folder,names):
        skipped = ignore(folder,names)
        if Path(folder)==packages:
            skipped.update(bootstrap(folder,names))
        return skipped
    shutil.copytree(packages,target/"Lib"/"site-packages",copy_function=copy,ignore=ignore_packages,
                    dirs_exist_ok=True)
    digests = {}
    for name in FILES:
        dest = target/"models"/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        copy(models/name,dest)
        with dest.open("rb") as f:
            digests[name] = hashlib.file_digest(f,"sha256").hexdigest()
    check = ("import cv2,mediapipe,torch; from transformers import WhisperModel,WhisperFeatureExtractor; "
             "from diffusers import UNet2DConditionModel, AutoencoderKL; "
             "print(torch.__version__,mediapipe.__version__,cv2.__version__)")
    subprocess.run([target/"python.exe","-I","-B","-c",check],check=True,timeout=240,
                   env=dict(os.environ,HF_HOME=str(target/"hf"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1"))
    (target/"installed.json").write_text(json.dumps(digests,indent=2),encoding="utf-8")
    print("Prepared",target)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--python",type=Path,required=True,help="Standalone Windows Python 3.10 directory")
    cli.add_argument("--packages",type=Path,required=True,help="Compatible site-packages")
    cli.add_argument("--models",type=Path,required=True,help="Directory containing MuseTalk 1.5, SD VAE and Whisper")
    args = cli.parse_args()
    install(args.python.resolve(),args.packages.resolve(),args.models.resolve())
