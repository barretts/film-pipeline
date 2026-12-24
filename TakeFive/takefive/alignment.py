"""Optional offline word timing. Run Whisper out of process to isolate its NumPy ABI."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

HOME = Path(__file__).resolve().parents[1]/"runtime"/"whisper"
MODEL = "25a8566e1d0c1e2231d1c762132cd20e0f96a85d16145c3a00adf5d1ac670ead"


def align(voices,lines,cache):
    from .script import digest,dump
    from .finishing import checksum
    from .production import staging
    work,paths,results = {},{},{}
    for line in lines:
        name = line["id"]
        path = voices/(name+".wav")
        text = line.get("spoken_text",line["text"])
        key = digest("alignment-1",MODEL,checksum(Path(__file__)),checksum(path),text)
        paths[name] = cache/(key+".json")
        if paths[name].exists():
            results[name] = json.loads(paths[name].read_bytes())
        else:
            work[name] = [str(path),text]
    if work:
        process = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve())],
            input=json.dumps(work).encode(),capture_output=True,timeout=max(120,len(work)*10),
            env=dict(os.environ,CUDA_VISIBLE_DEVICES="-1",NUMBA_CACHE_DIR=str(cache/"numba")))
        if process.returncode:
            raise ValueError("Whisper alignment failed. Check runtime/whisper. "+
                             process.stderr.decode(errors="replace")[-700:])
        records = json.loads(process.stdout)
        for name in work:
            results[name] = records[name]
            with staging(cache) as tmp:
                dump(tmp/"words.json",records[name])
                os.replace(tmp/"words.json",paths[name])
    return results


def boundary(line,starts,count):
    # A pronunciation alias may introduce extra words. Do not guess their positions.
    if len(starts)!=len(line["text"].split()):
        return None
    at = starts[-len(line["cut_before"].split())]
    return at if 2000<=at<=count-2000 else None


def worker():
    sys.path.insert(0,str(HOME))
    import torch
    import whisper
    import whisper.timing
    from whisper.tokenizer import get_tokenizer
    with (HOME/"base.en.pt").open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=MODEL:
            raise ValueError("Unexpected Whisper model digest")
    torch.set_num_threads(4)
    model = whisper.load_model("base.en",device="cpu",download_root=str(HOME))
    tokenizer = get_tokenizer(multilingual=False)
    result = {}
    for key,(path,text) in json.load(sys.stdin.buffer).items():
        signal = whisper.load_audio(path)
        mel = whisper.log_mel_spectrogram(whisper.pad_or_trim(signal))
        tokens = tokenizer.encode(" "+" ".join(text.split()))
        words = whisper.timing.find_alignment(model,tokenizer,tokens,mel,len(signal)//160)
        # Punctuation and contractions can occupy separate token spans.
        starts = [round(float(w.start)*48000) for w in words if w.word.startswith(" ")]
        valid = len(starts)==len(text.split()) and all(a<b for a,b in zip(starts,starts[1:]))
        result[key] = starts if valid else []
    print(json.dumps(result))


if __name__=="__main__":
    worker()
