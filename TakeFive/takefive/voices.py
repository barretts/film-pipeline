"""Local Kokoro voices through an episode-scoped audio.cpp process."""
from contextlib import contextmanager, ExitStack
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import time
import uuid

from .script import ROOT, dump, digest, file_stamp

ENGLISH = """af_alloy af_aoede af_bella af_heart af_jessica af_kore af_nicole af_nova
af_river af_sarah af_sky am_adam am_echo am_eric am_fenrir am_liam am_michael
am_onyx am_puck am_santa bf_alice bf_emma bf_isabella bf_lily bm_daniel bm_fable
bm_george bm_lewis""".split()


def kokoro_text(text):
    """Keep the first-person vowel audible at the start of an English sentence."""
    # The local frontend often swallows a capital I before the next word.
    # Leave contractions, letters, Roman numerals in names and mid-line readings alone.
    return re.sub(r"""(^|[.!?…])(\s*["'“‘(]?)I(?=\s+[A-Za-z])""",r"\1\2i",text)


def installation():
    binary = Path(os.environ.get("TAKEFIVE_AUDIOCPP",Path.home()/".unsloth/audio.cpp/audiocpp_server.exe"))
    model = ROOT/"runtime/voices/kokoro-82m-q8_0.gguf"
    if not model.exists():
        hub = Path(os.environ.get("HF_HOME",Path.home()/".cache/huggingface"))
        model = next(hub.glob("unsloth-audiocpp-links/kokoro-*/kokoro-82m-q8_0.gguf"),model)
    model = Path(os.environ.get("TAKEFIVE_KOKORO",model))
    if not binary.is_file() or not model.is_file():
        raise ValueError("For Kokoro, set TAKEFIVE_AUDIOCPP and TAKEFIVE_KOKORO to the local server and model files.")
    return binary.resolve(),model.resolve()


def signature():
    exe,model = installation()
    return [file_stamp(p) for p in (exe,model,exe.with_name("espeak-ng-data.bin"))]


@contextmanager
def server():
    exe,model = installation()
    name = "takefive-"+uuid.uuid4().hex
    with tempfile.TemporaryDirectory() as temp:
        config = Path(temp)/"server.json"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port = sock.getsockname()[1]
            dump(config,dict(host="127.0.0.1",port=port,backend="cpu",lazy_load=False,
                             models=[dict(id=name,family="kokoro_tts",path=str(model),task="tts",mode="offline")]))
        libs = ROOT/"runtime/inference-env/Lib/site-packages/torch/lib"
        env = dict(os.environ,PATH=str(libs)+os.pathsep+os.environ["PATH"],CUDA_VISIBLE_DEVICES="-1")
        def request(endpoint,body=None):
            client = HTTPConnection("127.0.0.1",port,timeout=60 if body else 2)
            try:
                client.request("POST" if body else "GET",endpoint,json.dumps(body) if body else None,
                               {"Content-Type":"application/json"})
                response = client.getresponse()
                data = response.read()
                if response.status!=200:
                    raise ValueError(f"Kokoro returned {response.status}: {data[:360]!r}")
                return data
            finally:
                client.close()
        with (Path(temp)/"server.log").open("w+b") as log:
            child = subprocess.Popen([str(exe),"--config",str(config),"--no-ui","--threads","4"],
                cwd=exe.parent,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,env=env,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            try:
                until = time.monotonic()+45
                while time.monotonic()<until:
                    if child.poll() is not None:
                        log.seek(0)
                        raise RuntimeError(f"Kokoro stopped ({child.returncode}): "+log.read().decode(errors="replace")[-600:])
                    try:
                        models = json.loads(request("/v1/models"))
                        if any(row.get("id")==name for row in models["data"]):
                            break
                    except OSError:
                        pass
                    time.sleep(.15)
                else:
                    raise TimeoutError("Kokoro did not start on localhost")
                def speak(voice,text,speed):
                    if child.poll() is not None:
                        raise RuntimeError("Local voice server stopped")
                    return request("/v1/audio/speech",dict(model=name,input=text,voice=voice,
                                   options={"speed":speed},response_format="wav"))
                yield speak
            finally:
                if child.poll() is None:
                    child.terminate()
                child.wait(timeout=15)


def cache_path(cache,voice,spoken,speed):
    return cache/(digest("kokoro-1",signature(),voice,spoken,speed)+".wav")


@contextmanager
def studio():
    """Start the voice process only for cache misses, and release it before video generation."""
    with ExitStack() as stack:
        speak = None
        def synthesize(voice,text,speed,cache):
            nonlocal speak
            text = kokoro_text(text)
            path = cache_path(cache,voice,text,speed)
            if not path.is_file():
                if speak is None:
                    speak = stack.enter_context(server())
                audio = speak(voice,text,speed)
                if not audio.startswith(b"RIFF"):
                    raise ValueError("Expected a WAV recording from audio.cpp")
                with tempfile.TemporaryDirectory(dir=cache) as folder:
                    staged = Path(folder)/"line.wav"
                    staged.write_bytes(audio)
                    staged.replace(path)
            return path
        yield synthesize
