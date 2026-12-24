from pathlib import Path
import shutil

BUILD = Path("/tmp/wave1_build")
if BUILD.exists():
    shutil.rmtree(BUILD)
for sub in ("TakeFive/takefive", "TakeFive/generation", "TakeFive/steering", "TakeFive/tests"):
    (BUILD / sub).mkdir(parents=True, exist_ok=True)

# 1. TakeFive/takefive/voice_providers.py
(BUILD / "TakeFive/takefive/voice_providers.py").write_text('''"""Pluggable local and API voice synthesis providers for TakeFive.

Keeps 48 kHz mono dry stems deterministic and cached by content digest while
allowing projects to mix bundled Piper voices, multi-speaker local Kokoro ONNX,
short-lived GPU voice-cloning subprocesses (which exit before ComfyUI claims VRAM),
and paid cloud TTS APIs (OpenAI, ElevenLabs, generic HTTP).
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import numpy as np

from .audio import RATE, read_wav, resample_audio, save_wav, speech, trim_silence
from .script import ROOT, binary, digest, dump, file_stamp

PIPER_ALIASES = {
    "Kristin": "en_US-kristin-medium",
    "Ryan": "en_US-ryan-medium",
}

KOKORO_PRESETS = {
    "af_heart", "af_bella", "af_nicole", "af_sarah", "af_sky",
    "am_adam", "am_michael", "bf_emma", "bf_isabella", "bm_george", "bm_lewis",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def is_valid_voice_spec(spec: str, runtime: Path | None = None) -> bool:
    """Validate legacy Piper names, local ONNX files, or provider-prefixed voice specs."""
    if not isinstance(spec, str) or not spec.strip():
        return False
    spec = spec.strip()
    if spec in PIPER_ALIASES or spec in KOKORO_PRESETS:
        return True
    if spec.startswith(("piper:", "kokoro:", "clone:", "cmd:")):
        parts = spec.split(":", 1)
        return len(parts) == 2 and bool(parts[1].strip())
    if spec.startswith("api:"):
        parts = spec.split(":", 2)
        return len(parts) == 3 and all(p.strip() for p in parts[1:])
    rt = runtime or (ROOT / "runtime")
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", spec):
        if (rt / "voices" / f"{spec}.onnx").is_file():
            return True
    return False


def resolve_voice_spec(voice: str, default_provider: str = "local:piper") -> tuple[str, str]:
    """Normalize a role voice string and episode-level --voice-provider into (provider, voice_id)."""
    voice = voice.strip()
    if voice.startswith("piper:"):
        target = voice.split(":", 1)[1].strip()
        return "local:piper", PIPER_ALIASES.get(target, target)
    if voice.startswith("kokoro:"):
        return "local:kokoro", voice.split(":", 1)[1].strip()
    if voice.startswith("clone:"):
        return "local:clone", voice.split(":", 1)[1].strip()
    if voice.startswith("cmd:"):
        return "local:command", voice.split(":", 1)[1].strip()
    if voice.startswith("api:"):
        rest = voice.split(":", 1)[1].strip()
        service, sep, voice_id = rest.partition(":")
        if not sep or not voice_id.strip():
            raise ValueError(f"API voice needs api:<service>:<voice_id>, got {voice!r}")
        return f"api:{service.strip().lower()}", voice_id.strip()
    if voice in KOKORO_PRESETS or default_provider == "local:kokoro":
        return "local:kokoro", voice
    if default_provider.startswith("api:") and voice not in PIPER_ALIASES:
        return default_provider, voice
    if default_provider.startswith(("local:command", "local:clone")):
        return default_provider, voice
    return "local:piper", PIPER_ALIASES.get(voice, voice)


def voice_source_label(voice: str, is_recording: bool, default_provider: str = "local:piper") -> str:
    """Return the canonical event['source'] label for dialogue.json receipts."""
    if is_recording:
        return "recording"
    provider, voice_id = resolve_voice_spec(voice, default_provider)
    if provider == "local:piper":
        return voice_id
    if provider == "local:kokoro":
        return f"kokoro:{voice_id}"
    if provider in ("local:clone", "local:command") or provider.startswith("local:command:"):
        return f"clone:{voice_id}"
    return f"{provider}:{voice_id}"


def _record_cost(project: Path | None, record: dict) -> None:
    if project is None or not project.is_dir():
        return
    entry = {"stage": "voice", "utc": datetime.now(timezone.utc).isoformat(), **record}
    with (project / "costs.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\\n")


def _decode_bytes_to_48k(raw_bytes: bytes, fmt: str = "mp3") -> np.ndarray:
    proc = subprocess.run(
        [binary("ffmpeg"), "-v", "error", "-xerror", "-nostdin", "-f", fmt, "-i", "pipe:0",
         "-ac", "1", "-ar", str(RATE), "-f", "s16le", "pipe:1"],
        input=raw_bytes,
        capture_output=True,
    )
    if proc.returncode:
        raise ValueError("Could not decode synthesized audio stream: " + proc.stderr.decode("utf-8", "replace")[-400:])
    samples = np.frombuffer(proc.stdout, dtype="<i2").astype(np.float64) / 32768.0
    return trim_silence(samples, RATE)


def _synthesize_kokoro(voice_id: str, text: str, pace: float, cache: Path) -> tuple[np.ndarray, str]:
    speed = round(1.0 / max(0.5, min(2.0, pace)), 3)
    model_dir = ROOT / "runtime" / "kokoro"
    model_path = Path(os.environ.get("TAKEFIVE_KOKORO_MODEL", model_dir / "kokoro-v1.0.onnx"))
    voices_path = Path(os.environ.get("TAKEFIVE_KOKORO_VOICES", model_dir / "voices-v1.0.bin"))
    if not model_path.is_file() or not voices_path.is_file():
        raise FileNotFoundError(
            f"Kokoro ONNX files not found at {model_path} and {voices_path}. "
            "Place kokoro-v1.0.onnx and voices-v1.0.bin in runtime/kokoro or set TAKEFIVE_KOKORO_MODEL."
        )
    key = digest("kokoro-v1", text, voice_id, speed, file_stamp(model_path), file_stamp(voices_path))
    target = cache / f"kokoro-{key}.wav"
    if target.is_file():
        arr, sr = read_wav(target, allow_multichannel=True)
        return resample_audio(arr, sr, RATE), f"kokoro:{voice_id}"
    try:
        from kokoro_onnx import Kokoro
    except ImportError as exc:
        raise RuntimeError("Install kokoro-onnx in the Python environment to use local:kokoro voices.") from exc
    engine = Kokoro(str(model_path), str(voices_path))
    samples, sr = engine.create(text, voice=voice_id, speed=speed, lang="en-us")
    samples = trim_silence(np.asarray(samples, dtype=np.float64), int(sr))
    samples_48k = resample_audio(samples, int(sr), RATE)
    with tempfile.NamedTemporaryFile(dir=cache, suffix=".wav", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    save_wav(tmp_path, samples_48k, RATE)
    os.replace(tmp_path, target)
    return samples_48k, f"kokoro:{voice_id}"


def _synthesize_command(template: str, voice_id: str, text: str, pace: float, cache: Path) -> tuple[np.ndarray, str]:
    """Run an isolated local voice-cloning subprocess that exits and frees VRAM before ComfyUI."""
    cmd_template = os.environ.get("TAKEFIVE_TTS_COMMAND", "").strip()
    if template.startswith("local:command:"):
        cmd_template = template.split("local:command:", 1)[1].strip()
    if not cmd_template:
        raise ValueError(
            "Set TAKEFIVE_TTS_COMMAND or pass --voice-provider \\"local:command:<exe> --text {text_file} --voice {voice} --out {out}\\""
        )
    ref_path = Path(voice_id)
    if not ref_path.is_file():
        candidate = ROOT / "output" / "actors" / voice_id / "voice.wav"
        if candidate.is_file():
            ref_path = candidate
    ref_stamp = file_stamp(ref_path) if ref_path.is_file() else voice_id
    key = digest("cmd-tts-v1", cmd_template, ref_stamp, text, pace)
    target = cache / f"cmd-{key}.wav"
    if target.is_file():
        arr, sr = read_wav(target, allow_multichannel=True)
        return resample_audio(arr, sr, RATE), f"clone:{voice_id}"

    with tempfile.TemporaryDirectory(dir=cache) as scratch:
        folder = Path(scratch)
        txt_file = folder / "line.txt"
        out_wav = folder / "raw.wav"
        txt_file.write_text(text, encoding="utf-8")
        tokens = [
            part.format(
                text=text,
                text_file=str(txt_file),
                voice=str(ref_path if ref_path.is_file() else voice_id),
                out=str(out_wav),
                pace=pace,
                speed=round(1.0 / max(0.5, pace), 3),
            )
            for part in shlex.split(cmd_template, posix=(os.name != "nt"))
        ]
        result = subprocess.run(tokens, capture_output=True, timeout=600)
        if result.returncode or not out_wav.is_file():
            detail = result.stderr.decode("utf-8", "replace")[-600:]
            raise RuntimeError(f"Local TTS command failed ({result.returncode}): {detail}")
        arr, sr = read_wav(out_wav, allow_multichannel=True)
        cleaned = resample_audio(trim_silence(arr, sr), sr, RATE)
        staged = folder / "ready.wav"
        save_wav(staged, cleaned, RATE)
        os.replace(staged, target)
    return cleaned, f"clone:{voice_id}"


def _read_api_key(env_var: str, key_file: Path | None = None) -> str:
    if key_file and key_file.is_file():
        for raw in key_file.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                k, _, v = line.partition("=")
                if k.strip().removeprefix("export").strip() == env_var:
                    return v.strip().strip("'\\"")
            elif len(line) > 16:
                return line
    val = os.environ.get(env_var, "").strip()
    if not val:
        raise ValueError(f"Missing {env_var} for cloud voice synthesis.")
    return val


def _synthesize_api(
    provider: str,
    voice_id: str,
    text: str,
    pace: float,
    cache: Path,
    *,
    project: Path | None = None,
    key_file: Path | None = None,
) -> tuple[np.ndarray, str]:
    service = provider.split(":", 1)[1].lower()
    speed = round(1.0 / max(0.5, min(2.0, pace)), 3)
    key = digest("api-tts-v1", service, voice_id, text, speed)
    target = cache / f"api-{service}-{key}.wav"
    receipt_path = cache / f"api-{service}-{key}.json"
    if target.is_file():
        arr, sr = read_wav(target, allow_multichannel=True)
        return resample_audio(arr, sr, RATE), f"api:{service}:{voice_id}"

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    if service == "openai":
        api_key = _read_api_key("OPENAI_API_KEY", key_file)
        model = os.environ.get("TAKEFIVE_OPENAI_TTS_MODEL", "gpt-4o-mini-tts")
        url = "https://api.openai.com/v1/audio/speech"
        payload = json.dumps({"model": model, "voice": voice_id, "input": text, "speed": speed, "response_format": "wav"}).encode("utf-8")
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        fmt = "wav"
        est_usd = round(len(text) * 0.000015, 6)
    elif service == "elevenlabs":
        api_key = _read_api_key("ELEVENLABS_API_KEY", key_file)
        model = os.environ.get("TAKEFIVE_ELEVENLABS_MODEL", "eleven_multilingual_v2")
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{urllib.parse.quote(voice_id, safe='')}"
        payload = json.dumps({"text": text, "model_id": model, "voice_settings": {"stability": 0.52, "similarity_boost": 0.78, "speed": speed}}).encode("utf-8")
        headers = {"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"}
        fmt = "mp3"
        est_usd = round(len(text) * 0.00018, 6)
    else:
        endpoint = os.environ.get("TAKEFIVE_TTS_API_URL", "").strip()
        if not endpoint:
            raise ValueError(f"Unsupported API voice provider {provider!r}; set TAKEFIVE_TTS_API_URL for custom endpoints.")
        api_key = os.environ.get("TAKEFIVE_TTS_API_KEY", "").strip()
        url = endpoint
        payload = json.dumps({"voice": voice_id, "text": text, "speed": speed}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        fmt = os.environ.get("TAKEFIVE_TTS_API_FORMAT", "wav")
        est_usd = 0.0

    req = urllib.request.Request(url, data=payload, headers=headers)
    try:
        with opener.open(req, timeout=120) as resp:
            raw_audio = resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read(1000).decode("utf-8", "replace")
        raise RuntimeError(f"{provider} HTTP {exc.code}: {detail}") from None

    if fmt == "wav":
        with tempfile.NamedTemporaryFile(dir=cache, suffix=".wav", delete=False) as tmp:
            raw_path = Path(tmp.name)
            tmp.write(raw_audio)
        try:
            arr, sr = read_wav(raw_path, allow_multichannel=True)
            samples_48k = resample_audio(trim_silence(arr, sr), sr, RATE)
        finally:
            raw_path.unlink(missing_ok=True)
    else:
        samples_48k = _decode_bytes_to_48k(raw_audio, fmt=fmt)

    with tempfile.NamedTemporaryFile(dir=cache, suffix=".wav", delete=False) as tmp:
        staged = Path(tmp.name)
    save_wav(staged, samples_48k, RATE)
    os.replace(staged, target)
    receipt = {"provider": provider, "voice": voice_id, "chars": len(text), "estimated_usd": est_usd}
    dump(receipt_path, receipt)
    _record_cost(project, receipt)
    return samples_48k, f"api:{service}:{voice_id}"


def synthesize_line(
    voice: str,
    text: str,
    pace: float,
    cache: Path,
    *,
    default_provider: str = "local:piper",
    speech_fn=None,
    project: Path | None = None,
    key_file: Path | None = None,
) -> tuple[np.ndarray, str]:
    """Synthesize a single line to 48 kHz float64 mono samples and return (samples, source_tag)."""
    cache.mkdir(parents=True, exist_ok=True)
    provider, voice_id = resolve_voice_spec(voice, default_provider)
    if provider == "local:piper":
        runner = speech_fn or speech
        spec = {"voice": voice_id, "line": text, "length_scale": pace, "visemes": False}
        _, samples, _ = runner(spec, cache)
        return np.asarray(samples, dtype=np.float64), voice_id
    if provider == "local:kokoro":
        return _synthesize_kokoro(voice_id, text, pace, cache)
    if provider in ("local:clone", "local:command") or provider.startswith("local:command:"):
        return _synthesize_command(provider, voice_id, text, pace, cache)
    if provider.startswith("api:"):
        return _synthesize_api(provider, voice_id, text, pace, cache, project=project, key_file=key_file)
    raise ValueError(f"Unknown voice provider {provider!r} for voice {voice!r}")
''', encoding="utf-8")

# 2. TakeFive/takefive/audio.py
(BUILD / "TakeFive/takefive/audio.py").write_text('''"""Offline voices, optional visemes and a continuous sample-aligned scene sound mix."""
import json
import math
from pathlib import Path
import subprocess
import tempfile
import wave
import numpy as np
from scipy.signal import resample_poly

from .script import FPS, ROOT, binary, digest, file_stamp

RATE = 48000


def save_wav(path, samples, rate=RATE):
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", ""))
        f.writeframes(np.int16(np.clip(samples, -1, 1) * 32767).tobytes())


def read_wav(path, *, allow_multichannel=False):
    with wave.open(str(path), "rb") as f:
        channels, width, sr, nframes = f.getnchannels(), f.getsampwidth(), f.getframerate(), f.getnframes()
        if width != 2 or (channels != 1 and not allow_multichannel):
            raise ValueError(f"Expected mono 16-bit speech from Piper: {path}")
        raw = np.frombuffer(f.readframes(nframes), dtype="<i2").astype(np.float64) / 32768.0
        if channels > 1:
            raw = raw.reshape(-1, channels).mean(axis=1)
        return raw, sr


def resample_audio(samples: np.ndarray, orig_sr: int, target_sr: int = RATE) -> np.ndarray:
    """Anti-aliased polyphase resampling (replaces aliased linear np.interp)."""
    arr = np.asarray(samples, dtype=np.float64)
    if orig_sr == target_sr or len(arr) == 0:
        return arr
    divisor = math.gcd(int(orig_sr), int(target_sr))
    up = int(target_sr) // divisor
    down = int(orig_sr) // divisor
    if max(up, down) <= 2048:
        return resample_poly(arr, up, down).astype(np.float64)
    target_len = round(len(arr) * target_sr / orig_sr)
    return resample_poly(arr, target_len, len(arr)).astype(np.float64)


def trim_silence(samples: np.ndarray, sr: int, *, threshold: float = 0.012, lead_s: float = 0.035, tail_s: float = 0.070) -> np.ndarray:
    """Trim dead leading/trailing silence while preserving natural consonant attack and release."""
    arr = np.asarray(samples, dtype=np.float64)
    voiced = np.flatnonzero(np.abs(arr) > threshold)
    if not len(voiced):
        raise ValueError("Piper produced silence.")
    start = max(0, int(voiced[0]) - int(sr * lead_s))
    stop = min(len(arr), int(voiced[-1]) + 1 + int(sr * tail_s))
    return arr[start:stop]


def speech(actor, cache):
    """Synthesize a Piper line. Skips Rhubarb viseme extraction when actor.get('visemes') is False."""
    model = ROOT / "runtime" / "voices" / (actor["voice"] + ".onnx")
    piper = binary("piper")
    need_visemes = bool(actor.get("visemes", True))
    if not model.is_file():
        raise ValueError(f"Missing local voice {model.name} in runtime/voices")
    pace = actor.get("length_scale", 1.0)
    if need_visemes:
        rhubarb = binary("rhubarb")
        key = digest("voice-v2", actor["line"], file_stamp(model), file_stamp(str(model) + ".json"),
                     file_stamp(piper), file_stamp(rhubarb))
    else:
        key = digest("voice-h3-v2", actor["line"], file_stamp(model), file_stamp(str(model) + ".json"),
                     file_stamp(piper))
    if pace != 1.0:
        key = digest(key, "length_scale", pace)
    folder = cache / key
    marker = folder / ("mouth.json" if need_visemes else "line.wav")
    if not marker.is_file():
        with tempfile.TemporaryDirectory(dir=cache) as temp:
            d = Path(temp)
            text = actor["line"].strip()
            (d / "line.txt").write_text(text, encoding="utf-8")
            extra = ["--length_scale", str(pace)] if pace != 1.0 else []
            subprocess.run([piper, "--model", str(model), "--output_file", str(d / "raw.wav"), *extra],
                           input=(text + "\\n").encode(), check=True, stdout=subprocess.DEVNULL)
            arr, sr = read_wav(d / "raw.wav")
            arr = trim_silence(arr, sr)
            save_wav(d / "line.wav", arr, sr)
            ready = d / "ready"
            ready.mkdir()
            (d / "line.wav").rename(ready / "line.wav")
            if need_visemes:
                subprocess.run([rhubarb, "-f", "json", "--quiet", "--threads", "2", "--dialogFile",
                                str(d / "line.txt"), "-o", str(d / "mouth.json"), str(ready / "line.wav")], check=True)
                (d / "mouth.json").rename(ready / "mouth.json")
            try:
                ready.rename(folder)
            except OSError:
                if not marker.is_file():
                    raise
    if need_visemes:
        return saved_speech(folder / "line.wav", folder / "mouth.json")
    arr, sr = read_wav(folder / "line.wav")
    return folder / "line.wav", resample_audio(arr, sr, RATE), []


def saved_speech(wav_path, cue_path):
    arr, sr = read_wav(wav_path)
    resampled = resample_audio(arr, sr, RATE)
    data = json.loads(cue_path.read_text(encoding="utf-8"))
    cues = data["mouthCues"] if isinstance(data, dict) else data
    return wav_path, resampled, cues


def timeline(plan, speeches):
    seconds = [len(speeches[r][1]) / RATE for r in ("employee", "manager")]
    lengths = [round(s["seconds"] * FPS) for s in plan["shots"]]
    bridge = min(plan["bridge"], seconds[0] * .40)
    lengths[1] = max(lengths[1], math.ceil((seconds[0] - bridge + .22) * FPS))
    lengths[2] = max(lengths[2], math.ceil((bridge + plan["reply_beat"] + seconds[1] + .38) * FPS))
    starts = [sum(lengths[:i]) for i in range(len(lengths))]
    cut = starts[2] / FPS
    offsets = {"employee": round((cut + bridge - seconds[0]) * RATE),
               "manager": round((cut + bridge + plan["reply_beat"]) * RATE)}
    return {"fps": FPS, "rate": RATE, "starts": starts, "lengths": lengths, "frames": sum(lengths),
            "speech_samples": offsets, "bridge_seconds": bridge}


def mix(plan, timing, speeches, bundle):
    n = timing["frames"] * (RATE // FPS)
    t = np.arange(n) / RATE
    rng = np.random.default_rng(521)
    ambient = .0024 * np.sin(2 * np.pi * 59 * t) + .0014 * np.sin(2 * np.pi * 119 * t)
    hiss = rng.normal(0, .035, n)
    ambient += np.convolve(hiss, np.ones(24) / 24, mode="same") * .32
    street = np.clip((t - timing["starts"][4] / FPS + .18) / .65, 0, 1)
    ambient += street * (.004 * np.sin(2 * np.pi * (78 * t + .12 * t * t)) + .003 * np.sin(2 * np.pi * 101 * t))

    def hit(at, kind):
        duration = .33 if kind == "step" else .65
        u = np.arange(int(RATE * duration)) / RATE
        if kind == "step":
            effect = (.11 * np.sin(2 * np.pi * (94 * u - 49 * u * u)) * np.exp(-u * 28) +
                      .045 * rng.normal(size=len(u)) * np.exp(-u * 37))
        else:
            effect = (.13 * np.sin(2 * np.pi * 121 * u) * np.exp(-u * 30) +
                      .038 * np.sin(2 * np.pi * 1260 * u) * np.exp(-u * 9))
        i = round(at * RATE)
        if 0 <= i < n:
            ambient[i:i + min(n - i, len(u))] += effect[:min(n - i, len(u))]

    for idx in (0, 3, 4):
        a = timing["starts"][idx] / FPS
        length = timing["lengths"][idx] / FPS
        for when in np.arange(.24 if idx != 3 else .68, length * .86 if idx == 0 else length, .49):
            hit(a + when, "step")
    hit(.65, "door")
    hit(timing["starts"][4] / FPS + .98, "door")
    output = ambient
    for role in speeches:
        wave_data = speeches[role][1]
        first = timing["speech_samples"][role]
        output[first:first + len(wave_data)] += wave_data * .83
    output[:960] *= np.linspace(0, 1, 960)
    output[-4800:] *= np.linspace(1, 0, 4800)
    save_wav(bundle / "mix.wav", output / max(1, np.abs(output).max() / .97))
    for i, role in ((1, "employee"), (2, "manager")):
        start = timing["starts"][i] * (RATE // FPS)
        count = timing["lengths"][i] * (RATE // FPS)
        stem = np.zeros(count)
        data = speeches[role][1]
        offset = timing["speech_samples"][role] - start
        dst, src = max(0, offset), max(0, -offset)
        take = min(count - dst, len(data) - src)
        if take > 0:
            stem[dst:dst + take] = data[src:src + take]
        save_wav(bundle / (role + "-camera.wav"), stem)
''', encoding="utf-8")

# 3. TakeFive/takefive/story_audio.py
(BUILD / "TakeFive/takefive/story_audio.py").write_text('''"""Schedule dialogue once on the film clock and derive the dry camera guides from it."""
import math
from pathlib import Path
import shutil
import subprocess

import numpy as np

from .audio import RATE, read_wav, resample_audio, save_wav, speech, trim_silence
from .script import FPS, binary, dump
from .voice_providers import PIPER_ALIASES, synthesize_line, voice_source_label


FRAME = RATE // FPS
VOICES = dict(PIPER_ALIASES)

# Natural dialogue cut floors when a screenplay beat omits Hold: and (tight).
DEFAULT_SPEAKING_MIN_SECONDS = 1.8
DEFAULT_SILENT_MIN_SECONDS = 2.0


def is_visible_speech(shot: dict, speaker: str, mode: str) -> bool:
    """Return True when an onscreen line belongs on this shot's H3 dry camera stem.

    Supports both solo singles/OTS shots (visible == [speaker]) and wide/two-shots
    where multiple actors are visible and at most one visible character speaks onscreen.
    """
    if mode != "onscreen":
        return False
    visible = shot.get("visible", [])
    if visible == [speaker]:
        return True
    if speaker not in visible or shot.get("suppress_multi_face_sync"):
        return False
    onscreen_speakers = {
        line["speaker"]
        for line in shot.get("lines", [])
        if line.get("mode") == "onscreen" and line.get("speaker") in visible
    }
    return len(onscreen_speakers) <= 1


def timing_for(shots, recordings):
    lengths, starts, offsets = [], [], []
    first = previous_end = 0
    for index, (shot, recording) in enumerate(zip(shots, recordings, strict=True)):
        duration = round(shot["seconds"] * FPS)
        size = len(recording) if recording is not None else 0
        onset = None
        if size:
            across = shot["delivery"] == "across_cut" and index + 1 < len(shots)
            delay = round((1.0 if shot["delivery"] == "after_beat" else .4) * RATE)
            earliest = max(first + delay, previous_end + round(.22 * RATE))
            tail = min(round(.65 * RATE), size // 3) if across else 0
            duration = max(duration, math.ceil((earliest - first + size - tail) / FRAME))
            onset = first + duration * FRAME + tail - size if across else earliest
            previous_end = onset + size
        if index + 1 == len(shots):
            duration = max(duration, math.ceil((previous_end - first + RATE * .2) / FRAME))
        starts.append(first // FRAME)
        lengths.append(duration)
        offsets.append(onset)
        first += duration * FRAME
    return {"fps": FPS, "rate": RATE, "lengths": lengths, "starts": starts, "frames": first // FRAME,
            "speech_samples": offsets}


def add_audio(track, source, start, gain=1.0):
    left, right = max(0, start), min(len(track), start + len(source))
    if right > left:
        track[left:right] += source[left - start:right - start] * gain


def performance(line, cache, recording, *, voice_provider="local:piper", project=None, key_file=None):
    """Synthesize or decode a line and return a 48 kHz mono float64 numpy array."""
    if recording is not None:
        if str(recording).casefold().endswith(".mp3"):
            decoded = subprocess.run(
                [binary("ffmpeg"), "-v", "error", "-xerror", "-nostdin",
                 "-f", "mp3", "-i", str(recording), "-map", "0:a:0", "-t", "16",
                 "-ac", "1", "-ar", str(RATE), "-f", "s16le", "pipe:1"],
                capture_output=True,
            )
            if decoded.returncode:
                raise ValueError(f"Cannot decode MP3 for {line['id']}: {recording}")
            samples, rate = np.frombuffer(decoded.stdout, dtype="<i2").astype(np.float64) / 32768.0, RATE
        else:
            samples, rate = read_wav(recording, allow_multichannel=True)
        if not len(samples) or np.max(np.abs(samples)) < .001:
            raise ValueError(f"Empty performance for {line['id']}")
        if rate != RATE:
            samples = resample_audio(samples, rate, RATE)
        voiced = np.flatnonzero(np.abs(samples) > .012)
        if not len(voiced):
            raise ValueError(f"Silent performance for {line['id']}")
        if voiced[0] > int(RATE * .12) or (len(samples) - 1 - voiced[-1]) > int(RATE * .12):
            samples = trim_silence(samples, RATE)
    else:
        notes = {s.strip().lower() for s in line.get("tone", "").split(",")}
        pace = 1.15 if "slow" in notes else .91 if "quick" in notes else 1.0
        spoken = line.get("spoken_text", line["text"])
        samples, _ = synthesize_line(
            line["voice"],
            spoken,
            pace,
            cache,
            default_provider=voice_provider,
            speech_fn=speech,
            project=project,
            key_file=key_file,
        )
    active = samples[np.abs(samples) > .012]
    if not len(active):
        raise ValueError(f"Silent performance for {line['id']}")
    return samples * min(.86 / np.max(np.abs(samples)), .155 / np.sqrt(np.mean(active ** 2)))


def speech_features(signal):
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(signal, (600, 600)), 1200)[::480]
    spectrum = np.abs(np.fft.rfft(frames * np.hanning(1200)))[:, :192]
    bands = np.log1p(spectrum.reshape(len(frames), 32, 6).sum(axis=2))
    return bands / (np.linalg.norm(bands, axis=1, keepdims=True) + 1e-6)


def word_boundary(line, signal, cache, *, voice_provider="local:piper"):
    suffix = line["cut_before"]
    prefix = line["text"][:-len(suffix)].strip()

    def reference(text):
        part = dict(line, text=text, spoken_text=text)
        if voice_provider == "local:piper":
            clip = performance(part, cache, None)
        else:
            clip = performance(part, cache, None, voice_provider=voice_provider)
        return speech_features(clip)

    a, b = reference(prefix), reference(suffix)
    target = speech_features(signal)

    def costs(ref, track):
        prev = np.full(len(track) + 1, np.inf)
        prev[0] = 0.
        for frame in ref:
            penalty = 1. - track @ frame
            candidate = np.minimum(prev[:-1], prev[1:] + .11) + penalty
            acc = np.cumsum(penalty + .11)
            prev[1:] = acc + np.minimum.accumulate(candidate - acc)
            prev[0] = np.inf
        return prev

    split = costs(a, target) + costs(b[::-1], target[::-1])[::-1]
    index = int(np.argmin(split))
    boundary = index * 480
    if not FRAME <= boundary <= len(signal) - FRAME:
        raise ValueError(f"{line['id']} could not align [cut] inside the recording")
    return boundary


def write_performances(
    shots,
    output,
    cache,
    seed,
    recordings=None,
    *,
    voice_provider="local:piper",
    voice_key_file=None,
    speaking_min_seconds=DEFAULT_SPEAKING_MIN_SECONDS,
    silent_min_seconds=DEFAULT_SILENT_MIN_SECONDS,
):
    """Use the same sample positions for dialogue, the editor and H3's dry stems."""
    recordings = recordings or {}
    cache.mkdir(parents=True, exist_ok=True)
    voices = output / "voices"
    voices.mkdir(exist_ok=True)
    events, audio, starts, lengths = [], {}, [], []

    valid_ids = {}
    for shot in shots:
        for idx, line in enumerate(shot["lines"], 1):
            valid_ids[line["id"]] = line["id"]
            if shot.get("beat_id"):
                valid_ids[f"{shot['beat_id']}-l{idx}"] = line["id"]
    unknown = set(recordings) - set(valid_ids)
    if unknown:
        raise ValueError(f"Unknown recording IDs: {sorted(unknown)}")
    resolved_recordings = {valid_ids[k]: v for k, v in recordings.items()}

    first = end = 0
    for i, shot in enumerate(shots):
        starts.append(first // FRAME)
        lines = shot["lines"]
        tight = bool(lines and (lines[0]["delivery"] == "tight" or lines[0].get("cut_before")))
        default_floor = 0.75 if tight else (speaking_min_seconds if lines else silent_min_seconds)
        minimum = round((shot["seconds"] or default_floor) * FPS)
        length = minimum
        for j, line in enumerate(lines):
            key = line["id"]
            if voice_provider == "local:piper" and voice_key_file is None:
                signal = performance(line, cache, resolved_recordings.get(key))
            else:
                signal = performance(
                    line,
                    cache,
                    resolved_recordings.get(key),
                    voice_provider=voice_provider,
                    project=output,
                    key_file=voice_key_file,
                )
            save_wav(voices / (key + ".wav"), signal)
            audio[key] = signal
            delay = .78 if line["delivery"] == "after_beat" else .32
            if line["delivery"] == "tight":
                onset = max(first + 2 * FRAME, end + 3 * FRAME if end else 0)
            else:
                onset = max(first + round(delay * RATE), end + round((.25 if j == 0 else delay) * RATE))
            across = (line["delivery"] == "across_cut" and j == len(lines) - 1 and i + 1 < len(shots))
            tail = min(round(.55 * RATE), len(signal) // 3) if across else 0
            if line.get("cut_before"):
                if not across:
                    raise ValueError("A word cut needs an outgoing line and another shot")
                boundary = word_boundary(line, signal, cache, voice_provider=voice_provider)
                tail = len(signal) - boundary
                onset = max(onset, first + minimum * FRAME - boundary)
                onset += (-(onset + boundary)) % FRAME
            elif across:
                onset = max(onset, first + minimum * FRAME + tail - len(signal))
            end = onset + len(signal)
            release = 3 * FRAME if tight else round(.38 * RATE)
            length = max(length, math.ceil((end - first - tail + (0 if across else release)) / FRAME))
            events.append({
                **line,
                "shot": shot["id"],
                "at_sample": onset,
                "samples": len(signal),
                "source": voice_source_label(line["voice"], key in resolved_recordings, voice_provider),
            })
        if not lines and end > first:
            length = max(length, math.ceil((end - first) / FRAME))
        if length > 15 * FPS:
            raise ValueError(f"{shot['id']} needs {length / FPS:.1f}s. Split the speech at a sentence or add a cut.")
        lengths.append(length)
        first += length * FRAME

    rng = np.random.default_rng(seed)
    mix = np.convolve(rng.normal(0, .009, first), np.ones(24) / 24, mode="same")
    for event in events:
        signal = audio[event["id"]]
        if event["mode"] == "radio":
            low = np.convolve(signal, np.ones(6) / 6, mode="same")
            signal = .5 * np.tanh(3 * (low - np.convolve(low, np.ones(92) / 92, mode="same")))
        add_audio(mix, signal, event["at_sample"])
    for shot, start, length in zip(shots, starts, lengths, strict=True):
        practical(mix, shot, start * FRAME, length * FRAME, rng)
        guide = np.zeros(length * FRAME)
        for event in events:
            if is_visible_speech(shot, event["speaker"], event["mode"]):
                add_audio(guide, audio[event["id"]], event["at_sample"] - start * FRAME)
        save_wav(output / (shot["id"] + "-camera.wav"), guide)
    mix_gain = 1.0 / max(1.0, float(np.max(np.abs(mix))) / .96) if len(mix) else 1.0
    save_wav(output / "mix.wav", mix * mix_gain)
    dump(output / "dialogue.json", events)
    return {
        "fps": FPS,
        "rate": RATE,
        "frames": first // FRAME,
        "lengths": lengths,
        "starts": starts,
        "mix_gain": round(mix_gain, 6),
    }, events


def practical(track, shot, first, length, rng):
    cue = shot["cue"]
    if cue == "none":
        return
    if cue == "typing":
        at = .025
        while at + .12 < length / RATE - .16:
            pitch = rng.uniform(540, 830)
            for offset, gain in ((0, .085), (.063, .036)):
                t = np.arange(round(RATE * .055)) / RATE
                tap = (np.sin(2 * np.pi * pitch * t) + .5 * np.sin(2 * np.pi * 3.7 * pitch * t)
                       + rng.normal(0, .64, len(t))) * np.exp(-125 * t)
                add_audio(track, tap, first + round((at + offset) * RATE), gain)
            at += rng.uniform(.105, .205)
        return
    if cue in ("rain", "wind", "static"):
        noise = rng.normal(0, .07, length)
        window = {"rain": 8, "wind": 160, "static": 3}[cue]
        sound = np.convolve(noise, np.ones(window) / math.sqrt(window), mode="same") * .36
        fade = min(RATE // 3, length // 2)
        sound[:fade] *= np.linspace(0, 1, fade)
        sound[-fade:] *= np.linspace(1, 0, fade)
        add_audio(track, sound, first)
        return
    hz, decay, volume = {"knock": (142, 15, .18), "footsteps": (84, 16, .12),
                         "door": (103, 9, .13), "bell": (820, 4, .09), "click": (420, 45, .09)}[cue]
    t = np.arange(round(RATE * .65)) / RATE
    hit = (np.sin(2 * np.pi * hz * t) + .39 * rng.normal(size=len(t))) * np.exp(-t * decay) * volume
    offsets = [.45, .80, 1.16] if cue == "knock" else (np.arange(.35, length / RATE - .20, .54)
                                                       if cue == "footsteps" else [.65])
    for delay in offsets:
        add_audio(track, hit, first + round(delay * RATE))


def write_audio(plan, names, output, cache, seed, *, voice_provider="local:piper"):
    cache.mkdir(parents=True, exist_ok=True)
    voices = output / "voices"
    voices.mkdir(exist_ok=True)
    by_person = {p["name"]: VOICES.get(p["voice"], p["voice"]) for p in plan["people"]}
    shots = plan["shots"]
    recordings = []
    for name, shot in zip(names, shots, strict=True):
        if not shot["line"]:
            recordings.append(None)
            continue
        voice_name = by_person[shot["speaker"]]
        if voice_provider == "local:piper" and not str(voice_name).startswith(("kokoro:", "api:", "clone:", "cmd:")):
            path, samples, visemes = speech({"voice": voice_name, "line": shot["line"], "visemes": False}, cache)
            recordings.append(samples)
            if path and Path(path).is_file():
                shutil.copyfile(path, voices / (name + ".wav"))
            else:
                save_wav(voices / (name + ".wav"), samples)
            if visemes:
                dump(voices / (name + ".mouth.json"), visemes)
        else:
            samples, _ = synthesize_line(voice_name, shot["line"], 1.0, cache, default_provider=voice_provider, speech_fn=speech, project=output)
            recordings.append(samples)
            save_wav(voices / (name + ".wav"), samples)
    timing = timing_for(shots, recordings)
    rng = np.random.default_rng(seed)
    mix = np.convolve(rng.normal(0, .008, timing["frames"] * FRAME), np.ones(24) / 24, mode="same")
    events = []
    for i, (shot, recording) in enumerate(zip(shots, recordings, strict=True)):
        first, length = timing["starts"][i] * FRAME, timing["lengths"][i] * FRAME
        practical(mix, shot, first, length, rng)
        if recording is None:
            continue
        onset = timing["speech_samples"][i]
        signal = recording
        if shot["mode"] == "radio":
            low = np.convolve(recording, np.ones(6) / 6, mode="same")
            high = low - np.convolve(low, np.ones(92) / 92, mode="same")
            signal = np.tanh(high * 3.0) * .56
        add_audio(mix, signal, onset, .84)
        events.append({"shot": names[i], "speaker": shot["speaker"], "mode": shot["mode"],
                       "text": shot["line"], "voice": by_person[shot["speaker"]],
                       "at_sample": onset, "samples": len(recording)})
    mix[-2400:] *= np.linspace(1, 0, 2400)
    save_wav(output / "mix.wav", mix / max(1.0, float(np.abs(mix).max()) / .96))
    for i, (name, shot) in enumerate(zip(names, shots, strict=True)):
        start = timing["starts"][i] * FRAME
        guide = np.zeros(timing["lengths"][i] * FRAME)
        for j, source in enumerate(shots):
            if source["mode"] == "onscreen" and (j == i or shot["visible"] == [source["speaker"]]):
                add_audio(guide, recordings[j], timing["speech_samples"][j] - start)
        save_wav(output / (name + "-camera.wav"), guide)
    dump(output / "dialogue.json", events)
    return timing
''', encoding="utf-8")

# 4. TakeFive/takefive/score.py
(BUILD / "TakeFive/takefive/score.py").write_text('''"""A quiet original suspense cue for the optional vertical delivery."""
import math
import re
import wave

import numpy as np

from .audio import RATE, read_wav

EXTERIOR_RE = re.compile(r"\\b(ext\\.?|exterior|outside|outdoors|street|platform|sidewalk|snow|park|road|harbor)\\b", re.I)


def _tone(midi, duration, held):
    t = np.arange(int(duration * RATE)) / RATE
    hz = 440. * 2 ** ((midi - 69) / 12)
    phase = 2 * np.pi * hz * t
    if held:
        drift = .11 * np.sin(2 * np.pi * 4.3 * t)
        notes = np.sin(phase + drift) + .58 * np.sin(phase * 1.004 - drift)
        notes += .35 * np.sin(phase * 2.003) + .18 * np.sin(phase * 3 + drift)
        envelope = np.sin(math.pi * t / duration) ** 1.4
    else:
        notes = np.zeros(len(t))
        for index, gain in enumerate((1., .48, .19, .13, .075, .043, .022, .012), 1):
            angle = phase * index * (1 + index ** 2 * .00004)
            notes += gain * (np.sin(angle) + .52 * np.sin(angle * 1.0017)) * np.exp(-t * (.83 + .31 * index))
        envelope = (1 - np.exp(-t * 93)) * np.minimum(1, (duration - t) * 8)
    return (notes * envelope).astype(np.float32)


def _place(out, at, samples, level, pan):
    start = round(at * RATE)
    n = min(len(samples), len(out) - start)
    if n > 0:
        out[start:start + n, 0] += samples[:n] * level * math.sqrt(1 - pan)
        out[start:start + n, 1] += samples[:n] * level * math.sqrt(1 + pan)


def theme(count, episode):
    bed = np.zeros((count, 2), np.float32)
    chords = [(38, 45, 53, 64), (34, 41, 53, 57), (31, 43, 50, 57), (33, 45, 52, 58)]
    motifs = [((.15, 76), (1., 74), (2.55, 69)), ((1.15, 69), (1.80, 65)),
              ((.28, 74), (1.82, 69), (2.80, 70)), ((1.23, 64), (2.86, 73))]
    beat = 60 / (66 + 2 * ((episode - 1) % 4))
    for bar in range(math.ceil(count / RATE / (beat * 4))):
        at = bar * 4 * beat
        root, fifth, third, color = chords[bar % 4]
        for pitch, pan, level in ((root, 0, .43), (fifth, -.3, .25), (third, .45, .17), (color, -.6, .08)):
            _place(bed, at, _tone(pitch, beat * 5.1, True), level, pan)
        _place(bed, at, _tone(root + 12, 4., False), .41, -.2)
        if bar % 3 != 2:
            for i, (step, pitch) in enumerate(motifs[bar % 4]):
                _place(bed, at + step * beat, _tone(pitch, 3.5, False), .35 - .042 * i, .33)
        if bar % 4 in (1, 3):
            for step in (2., 2.38):
                _place(bed, at + step * beat, _tone(root + 12, .57, False), .14, -.12)
    end = count / RATE
    if end > 8:
        _place(bed, end - 1.14, _tone(62, 1.14, False), .54, -.17)
        _place(bed, end - .87, _tone(76, .87, False), .37, .37)
    dry = bed.copy()
    for tap, sec in enumerate((.061, .107, .173, .279, .357, .526, .668, .903)):
        delay = round(RATE * sec)
        bed[delay:] += dry[:-delay, ::(-1 if tap % 2 else 1)] * (.25 * .82 ** tap)
    return bed


def room_reflection_mask(count: int, events: list[dict], scene: dict | None = None, timing: dict | None = None) -> np.ndarray:
    """Keep indoor room reflections off filtered radio voices and exterior shots."""
    mask = np.ones(count, dtype=np.float32)
    if scene and timing:
        places = scene.get("places", {})
        for shot, start_f, len_f in zip(scene.get("shots", []), timing.get("starts", []), timing.get("lengths", [])):
            place = shot.get("place", "")
            desc = places.get(place, {}).get("appearance", "") if isinstance(places.get(place), dict) else ""
            if shot.get("exterior") or EXTERIOR_RE.search(place) or EXTERIOR_RE.search(desc):
                a = max(0, start_f * (RATE // 24))
                b = min(count, (start_f + len_f) * (RATE // 24))
                mask[a:b] = 0.0
    for event in events:
        if event.get("mode") == "radio":
            a = max(0, int(event["at_sample"]))
            b = min(count, int(event["at_sample"] + event["samples"]))
            mask[a:b] = 0.0
    ramp = max(1, round(RATE * 0.02))
    if ramp > 1 and count > ramp and not np.all(mask == 1.0):
        kernel = np.hanning(ramp * 2 + 1).astype(np.float32)
        kernel /= kernel.sum()
        mask = np.convolve(np.pad(mask, ramp, mode="edge"), kernel, mode="valid")[:count]
    return mask


def mix(source, target, events, episode, *, scene=None, timing=None):
    voice, rate = read_wav(source)
    if rate != RATE or not len(voice):
        raise ValueError("Expected a 48 kHz production mix")
    count = len(voice)
    music = theme(count, episode)
    tick = RATE // 100
    envelope = np.ones(count // tick + 1)
    for event in events:
        first = event["at_sample"] // tick
        last = (event["at_sample"] + event["samples"]) // tick
        envelope[first:last + 1] = .54
    smooth = np.hanning(85)
    envelope = np.convolve(np.pad(envelope, 42, mode="edge"), smooth / smooth.sum(), mode="valid")
    music *= .026 / max(.001, float(np.sqrt(np.mean(music ** 2))))
    music *= np.repeat(envelope, tick)[:count, None]
    fade = min(round(RATE * .43), count)
    music[-fade:] *= np.linspace(1, 0, fade)[:, None]
    wet_voice = voice * room_reflection_mask(count, events, scene, timing)
    for channel in (0, 1):
        music[:, channel] += voice
        for delay, level in ((.022, .061), (.041, .037), (.063, .023), (.092, .016)):
            shift = round((delay + .003 * channel) * RATE)
            if shift < count:
                music[shift:, channel] += wet_voice[:-shift] * level
    music *= min(1., .95 / np.max(np.abs(music)))
    with wave.open(str(target), "wb") as out:
        out.setparams((2, 2, RATE, count, "NONE", ""))
        out.writeframes(np.rint(music * 32767).astype("<i2").tobytes())
''', encoding="utf-8")

# 5. TakeFive/takefive/social.py (pass scene & timing into score.mix so EXT. & radio lines stay dry!)
(BUILD / "TakeFive/takefive/social.py").write_text('''"""Export a captioned, scored portrait episode without rerunning the camera or the actors."""
import json
import os
from pathlib import Path
import subprocess
import time

import numpy as np

from . import score
from .audio import RATE, read_wav
from .casting import read_json, verified
from .finishing import checksum
from .production import staging, verify_film
from .script import binary, digest, dump

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Lines,Segoe UI,76,&H00F4F8FF,&H00FFFFFF,&H15120C08,&H70030000,-1,0,0,0,100,100,0,0,1,4,3,2,70,70,352,1
Style: Name,Georgia,46,&H00BEE6FF,&H00FFFFFF,&H66110900,&H70030000,0,0,0,0,100,100,5,0,1,1,2,8,50,50,154,1
Style: Number,Segoe UI,32,&H00F2F7FF,&H00FFFFFF,&H66110900,&H70030000,-1,0,0,0,100,100,5,0,1,1,2,8,50,50,220,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""


def split_lines(words):
    if len(" ".join(words)) <= 23 or len(words) < 2:
        return [" ".join(words)]
    breaks = [(i, len(" ".join(words[:i])), len(" ".join(words[i:]))) for i in range(1, len(words))]
    i, _, _ = min(breaks, key=lambda b: (max(b[1:]) > 25, abs(b[1] - b[2]) -
                                         (16 if words[b[0] - 1].endswith((",", ".", "?", "!")) else 0)))
    return [" ".join(words[:i]), " ".join(words[i:])]


def phrases(words):
    while len(words) > 1 and len(" ".join(words)) > 45:
        choices = []
        for i in range(1, len(words)):
            left = " ".join(words[:i])
            if len(left) > 42 and choices:
                break
            right = " ".join(words[i:])
            target = min(34, (len(left) + len(right)) / 2)
            choices.append((abs(target - len(left)) + (14 if len(right) < 10 else 0) -
                            (12 if left.endswith((",", ".", "?", "!")) else 0), i))
        i = min(choices)[1]
        yield split_lines(words[:i])
        words = words[i:]
    if words:
        yield split_lines(words)


def captions(events, audio):
    result = []
    for index, event in enumerate(events):
        start = event["at_sample"]
        end = start + event["samples"]
        if not 0 <= start < end <= len(audio) or (index and start < last):
            raise ValueError("Dialogue timing is outside the mix or overlaps another line")
        last = end
        following = events[index + 1]["at_sample"] if index + 1 < len(events) else len(audio)
        chunks = list(phrases(event["text"].split()))
        weights = [len(" ".join(chunk)) for chunk in chunks]
        cursor = max(0, start - int(.04 * RATE))
        for i, chunk in enumerate(chunks):
            if i == len(chunks) - 1:
                stop = min(len(audio), following - int(.05 * RATE), end + int(.16 * RATE))
                stop = max(end, stop)
            else:
                estimate = start + round((end - start) * sum(weights[:i + 1]) / sum(weights))
                radius = min(int(.16 * RATE), (end - start) // (4 * len(chunks)))
                ends = range(max(cursor + 1, estimate - radius), min(end, estimate + radius) + 1, RATE // 100)
                def cost(sample):
                    amplitude = np.mean(abs(audio[max(start, sample - 576):min(end, sample + 576)]))
                    return amplitude + .035 * abs(sample - estimate) / max(1, radius)
                stop = min(ends, key=cost, default=estimate)
            result.append((cursor / RATE, stop / RATE, chunk, event["mode"]))
            cursor = stop
    return result


def timestamp(seconds, ass=False):
    scale = 100 if ass else 1000
    minutes, rest = divmod(round(seconds * scale), 60 * scale)
    hours, minutes = divmod(minutes, 60)
    seconds, frac = divmod(rest, scale)
    if ass:
        return f"{hours}:{minutes:02}:{seconds:02}.{frac:02}"
    return f"{hours:02}:{minutes:02}:{seconds:02},{frac:03}"


def text_artifacts(folder, cues, title, episode, duration):
    def clean(text):
        return text.translate(str.maketrans({"\\\\": "＼", "{": "(", "}": ")", "\\n": " "}))
    lines = [HEADER]
    def add(start, end, style, text):
        lines.append(f"Dialogue: 0,{timestamp(start, True)},{timestamp(end, True)},{style},,0,0,0,,{text}\\n")
    title = clean(title.split(" - ")[0]).strip().upper()
    if title and len(title) <= 26:
        for style, label in [("Name", title), ("Number", f"EPISODE   {episode:02}")]:
            add(0, min(2.65, duration), style, r"{\\fad(110,400)\\blur0.4}" + label)
    srt = []
    for index, (start, stop, parts, mode) in enumerate(cues, 1):
        marker = r"{\\i1}" if mode != "onscreen" else ""
        add(start, stop, "Lines", marker + r"\\N".join(map(clean, parts)))
        srt.extend([str(index), timestamp(start) + " --> " + timestamp(stop), *parts, ""])
    (folder / "captions.ass").write_text("".join(lines), encoding="utf-8")
    (folder / "captions.srt").write_text("\\n".join(srt) + "\\n", encoding="utf-8")


def loudness(wav):
    filters = "loudnorm=I=-16:TP=-1.5:LRA=9"
    result = subprocess.run([binary("ffmpeg"), "-hide_banner", "-nostdin", "-i", wav, "-af", filters +
                             ":print_format=json", "-f", "null", "-"], check=True, capture_output=True)
    log = result.stderr.decode("utf-8", "replace")
    levels = json.loads(log[log.rfind("{"):log.rfind("}") + 1])
    measured = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
    if not all(np.isfinite(float(levels[field])) for field in measured):
        return "anull"
    return (filters + f":measured_I={levels['input_i']}:measured_TP={levels['input_tp']}"
            f":measured_LRA={levels['input_lra']}:measured_thresh={levels['input_thresh']}"
            f":offset={levels['target_offset']}:linear=true")


def export(project, episode, *, overlay=True):
    """Master stereo audio independently of optional titles and captions."""
    start = time.monotonic()
    receipt = read_json(project / "run.json")
    movie = verified(project / "film.mp4", receipt["sha256"])
    media = receipt["media"]
    events = read_json(project / "dialogue.json")
    scene = read_json(project / "scene.json")
    render_spec = read_json(project / "render.json") if (project / "render.json").is_file() else {}
    title = scene["title"]
    width, height = (720, 1280) if media["width"] < 540 else (1080, 1920)
    inputs = [receipt["sha256"], checksum(project / "mix.wav"), events, title, episode,
              checksum(Path(__file__)), checksum(Path(score.__file__))]
    key = digest(*inputs, overlay)
    folder = project / "exports" / key[:16]
    folder.mkdir(exist_ok=True, parents=True)
    delivery, report = folder / "episode.mp4", folder / "delivery.json"
    if report.is_file():
        prior = read_json(report)
        if prior["key"] == key and all((folder / file).is_file() and checksum(folder / file) == sha
                                       for file, sha in prior["files"].items()):
            verify_film(delivery, media["frames"], width, height)
            print("Reused verified social export.", flush=True)
            return delivery
    with staging(folder) as temp:
        audio, rate = read_wav(project / "mix.wav")
        if rate != RATE or len(audio) != media["frames"] * (RATE // 24):
            raise ValueError("Production audio has changed length or sample rate")
        cues = captions(events, audio) if overlay else []
        del audio
        score.mix(project / "mix.wav", temp / "stereo.wav", events, episode,
                  scene=scene, timing=render_spec.get("timing"))
        vf = (f"scale={width}:{height}:flags=lanczos:out_color_matrix=bt709,setsar=1,"
              "unsharp=5:5:0.24:3:3:0")
        outputs = ["episode.mp4"]
        if overlay:
            text_artifacts(temp, cues, title, episode, media["seconds"])
            outputs.extend(["captions.ass", "captions.srt"])
            vf += ",ass=captions.ass"
        subprocess.run([binary("ffmpeg"), "-v", "error", "-xerror", "-nostdin", "-i", movie.resolve(),
                        "-i", "stereo.wav", "-map", "0:v:0", "-map", "1:a:0", "-vf", vf,
                        "-af", loudness(temp / "stereo.wav"), "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "fast", "-colorspace", "bt709",
                        "-color_trc", "bt709", "-color_primaries", "bt709", "-movflags", "+faststart",
                        "-metadata", "title=" + title, "episode.mp4"], check=True, cwd=temp)
        checked = verify_film(temp / "episode.mp4", media["frames"], width, height)
        files = {file: checksum(temp / file) for file in outputs}
        dump(temp / "delivery.json", {"key": key, "episode": episode, "film": receipt["sha256"], "media": checked,
                                      "overlay": overlay, "titles": len(cues), "files": files,
                                      "seconds": round(time.monotonic() - start, 2)})
        for name in [*files, "delivery.json"]:
            os.replace(temp / name, folder / name)
    return delivery
''', encoding="utf-8")

# 6. TakeFive/takefive/extension.py (gain-matched & 20ms boundary crossfade on joined mix.wav)
(BUILD / "TakeFive/takefive/extension.py").write_text('''"""Carry an existing edit forward without sending its shots through inference again."""
import shutil

import numpy as np

from .audio import read_wav, save_wav
from .casting import read_json, verified
from .finishing import write_shot_list
from .script import dump, shot_ids
from .story_audio import FRAME, RATE


def join_soundtracks(first_wav, first_frames, second_wav, second_frames, out_wav, *, first_gain=1.0, second_gain=1.0, fade_samples=960):
    """Join two frame-aligned mixes with unified peak normalization and a smooth boundary crossfade."""
    a, sr_a = read_wav(first_wav)
    b, sr_b = read_wav(second_wav)
    if (sr_a, len(a)) != (RATE, first_frames * FRAME) or (sr_b, len(b)) != (RATE, second_frames * FRAME):
        raise ValueError("Soundtrack length or sample format changed across extension join")
    # Undo independent peak normalizations when recorded in render.json, then re-normalize once
    raw_a = a / (first_gain if first_gain > 0 else 1.0)
    raw_b = b / (second_gain if second_gain > 0 else 1.0)
    joined = np.concatenate([raw_a, raw_b])
    join_at = len(raw_a)
    half = min(fade_samples // 2, join_at, len(raw_b))
    if half >= 16:
        # Smooth DC/room-tone step across the splice while preserving exact total sample length
        step = float(raw_b[0] - raw_a[-1])
        if abs(step) > 1e-5:
            ramp_left = np.linspace(0.0, 0.5 * step, half)
            ramp_right = np.linspace(-0.5 * step, 0.0, half)
            joined[join_at - half:join_at] += ramp_left
            joined[join_at:join_at + half] += ramp_right
    peak = float(np.max(np.abs(joined))) if len(joined) else 0.0
    unified_gain = 1.0 / max(1.0, peak / .96) if peak > 0 else 1.0
    save_wav(out_wav, joined * unified_gain, RATE)
    return round(unified_gain, 6)


def prefix(project, width, height):
    receipt = read_json(project / "run.json")
    media = receipt["media"]
    if (media["width"], media["height"]) != (width, height):
        raise ValueError("Use the same preview or production size as the edit being extended")
    verified(project / "film.mp4", receipt["sha256"])
    cut = (project / receipt["edit"]).resolve()
    if not cut.is_relative_to((project / "edits").resolve()):
        raise ValueError("The saved edit must live in this project's edits directory")
    scene = read_json(cut / "scene.json")
    spec = read_json(cut / "render.json")
    names = shot_ids(scene)
    if sum(spec["timing"]["lengths"]) != media["frames"] or len(names) != len(spec["timing"]["lengths"]):
        raise ValueError("Previous shot lengths disagree with the published film")
    for name in names:
        path = cut / "shots" / (name + ".mp4")
        if "edit_sha256" in receipt:
            verified(path, receipt["edit_sha256"][name])
        elif not path.is_file():
            raise ValueError(f"Missing previous shot {name}")
    return receipt, cut, scene, spec


def prepend(base, project, previous):
    """Only the new shots were staged and rendered. Restore the original edit before finishing."""
    receipt, cut, old, old_spec = base
    scene, spec = read_json(project / "scene.json"), read_json(project / "render.json")
    names = shot_ids(old)
    scene["shots"] = old["shots"] + scene["shots"]
    all_names = shot_ids(scene)
    timing, before = spec["timing"], old_spec["timing"]
    frames = before["frames"]
    new_frames = timing["frames"]
    timing["frames"] += frames
    timing["lengths"] = before["lengths"] + timing["lengths"]
    timing["starts"] = before["starts"] + [frames + t for t in timing["starts"]]
    spec["shot_keys"] = old_spec["shot_keys"]
    (project / "shots").mkdir(exist_ok=True)
    for name in names:
        shutil.copyfile(cut / "shots" / (name + ".mp4"), project / "shots" / (name + ".mp4"))
        shutil.copyfile(cut / (name + "-camera.wav"), project / (name + "-camera.wav"))
        shutil.copyfile(previous / "looks" / (name + ".png"), project / "looks" / (name + ".png"))
    shutil.copytree(cut / "voices", project / "voices", dirs_exist_ok=True)
    events = read_json(previous / "dialogue.json")
    events.extend({**e, "at_sample": e["at_sample"] + frames * FRAME} for e in read_json(project / "dialogue.json"))
    joined_gain = join_soundtracks(
        cut / "mix.wav",
        frames,
        project / "mix.wav",
        new_frames,
        project / "joined.wav",
        first_gain=before.get("mix_gain", 1.0),
        second_gain=timing.get("mix_gain", 1.0),
    )
    timing["mix_gain"] = joined_gain
    (project / "joined.wav").replace(project / "mix.wav")
    dump(project / "scene.json", scene)
    dump(project / "render.json", spec)
    dump(project / "dialogue.json", events)
    dump(project / "extension.json", {"version": previous.name, "film_sha256": receipt["sha256"],
                                      "retained_shots": names, "retained_frames": frames})
    write_shot_list(project, all_names, timing["lengths"])
    return timing
''', encoding="utf-8")

# 7. TakeFive/takefive/casting.py (accepts VoiceProvider specs while keeping v1 actor digests identical)
(BUILD / "TakeFive/takefive/casting.py").write_text('''"""Small, versioned library of neutral portraits and voice choices."""
import json
import os
import re
import shutil

from .finishing import checksum
from .production import staging
from .screenplay import tag
from .script import digest, dump
from .voice_providers import is_valid_voice_spec


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def actor_dir(library, actor):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", actor):
        raise ValueError("Actor IDs use lowercase letters, digits, underscores and dashes")
    return library / actor


def verified(path, expected):
    if not path.is_file() or checksum(path) != expected:
        raise ValueError(f"Missing or changed reference {path}")
    return path


def save_actor(project, library, role, actor):
    state = read_json(project / "continuity.json")
    if role not in state["people"]:
        raise ValueError(f"Unknown role {role}")
    person = state["people"][role]
    key = person["portrait"]
    sha = state["references"][key]
    source = verified(project / "looks" / (key + ".png"), sha)
    info = {"appearance": person["appearance"], "voice": person["voice"], "sha256": sha}
    version = digest(info)[:16]
    folder = actor_dir(library, actor)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / version
    with staging(folder) as temp:
        if not dest.exists():
            payload = temp / "version"
            payload.mkdir()
            shutil.copyfile(source, payload / "portrait.png")
            dump(payload / "actor.json", info)
            payload.rename(dest)
        if read_json(dest / "actor.json") != info:
            raise ValueError(f"Unexpected actor version data in {dest}")
        verified(dest / "portrait.png", sha)
        dump(temp / "current.json", {"version": version})
        os.replace(temp / "current.json", folder / "current.json")
    return actor + "@" + version


def load_actor(library, selector):
    name, sep, version = selector.partition("@")
    folder = actor_dir(library, name)
    if not sep:
        version = read_json(folder / "current.json")["version"]
    if not re.fullmatch(r"[0-9a-f]{16}", version):
        raise ValueError(f"Bad actor version {selector}")
    folder = folder / version
    info = read_json(folder / "actor.json")
    if digest(info)[:16] != version or not is_valid_voice_spec(info["voice"]):
        raise ValueError(f"Corrupt actor version {selector}")
    image = verified(folder / "portrait.png", info["sha256"])
    return name + "@" + version, info, image


def cast(plan, library, assigned, voices, prior=None):
    """Return immutable image inputs to copy. New portraits are rendered by FLUX."""
    state = plan["state"]
    people = state["people"]
    unknown = (assigned.keys() | voices.keys()) - people.keys()
    if unknown:
        raise ValueError("Unknown roles: " + ", ".join(sorted(unknown)))
    sources = {}
    if prior:
        for key, sha in state.get("references", {}).items():
            if not re.fullmatch(r"[a-z0-9_-]+", key):
                raise ValueError(f"Invalid reference name {key}")
            sources[key] = verified(prior / "looks" / (key + ".png"), sha)
    for role, person in people.items():
        if role in assigned:
            version, info, source = load_actor(library, assigned[role])
            person.update(appearance=info["appearance"], voice=info["voice"], actor=version)
            prefix = "look_" + tag(role) + "_"
            sources = {k: v for k, v in sources.items() if not k.startswith(prefix)}
            sources["face_" + tag(role)] = source
        person["portrait"] = "face_" + tag(role)
        if role in voices:
            if not is_valid_voice_spec(voices[role]):
                raise ValueError(f"Unknown voice for {role}: {voices[role]}")
            person["voice"] = voices[role]
        if role in assigned or role in voices:
            for shot in plan["shots"]:
                for line in shot["lines"]:
                    if line["speaker"] == role:
                        line["voice"] = person["voice"]
    state["references"] = {name: checksum(p) for name, p in sources.items()}
    return sources


def materialize(project, sources):
    looks = project / "looks"
    looks.mkdir(exist_ok=True)
    for key, source in sources.items():
        target = looks / (key + ".png")
        if not target.exists() or checksum(target) != checksum(source):
            with staging(looks) as temp:
                shutil.copyfile(source, temp / target.name)
                os.replace(temp / target.name, target)


def freeze(project, plan, assets):
    state = plan["state"]
    for name in assets:
        state["references"][name] = checksum(project / "looks" / (name + ".png"))
    for person in state["people"].values():
        person["identity_sha256"] = state["references"][person["portrait"]]
    dump(project / "continuity.json", state)
''', encoding="utf-8")

print("Step 1 modules written.")