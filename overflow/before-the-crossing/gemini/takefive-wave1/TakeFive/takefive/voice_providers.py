"""Pluggable voice synthesis, anti-aliased 48 kHz resampling, silence trimming, and natural pacing.

Replaces aliased np.interp resampling, drops Rhubarb from the native MiniMax H3 path,
and decouples TakeFive from the 2-voice (Kristin/Ryan) Piper bottleneck while keeping
existing actor@version SHA-256 digests backward-compatible.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
from typing import Any, Protocol
import urllib.request
import wave

import numpy as np
from scipy.signal import resample_poly

RATE = 48000
FPS = 24
FRAME = RATE // FPS  # 2000 samples per 24 fps frame


def resample_48k(samples: np.ndarray, src_rate: int, target_rate: int = RATE) -> np.ndarray:
    """Anti-aliased polyphase resampling to 48 kHz (replaces aliased np.interp)."""
    arr = np.asarray(samples, dtype=np.float64)
    if src_rate == target_rate or len(arr) == 0:
        return arr
    g = math.gcd(int(src_rate), int(target_rate))
    up = int(target_rate) // g
    down = int(src_rate) // g
    return resample_poly(arr, up, down).astype(np.float64)


def trim_silence(
    samples: np.ndarray,
    rate: int = RATE,
    threshold: float = 0.012,
    lead_ms: float = 35.0,
    tail_ms: float = 70.0,
) -> np.ndarray:
    """Trim dead leading/trailing air from TTS or --recording WAV/MP3 imports."""
    arr = np.asarray(samples, dtype=np.float64)
    active = np.flatnonzero(np.abs(arr) > threshold)
    if not len(active):
        raise ValueError("Audio clip contains only silence below threshold")
    lead = int(round(rate * lead_ms / 1000.0))
    tail = int(round(rate * tail_ms / 1000.0))
    start = max(0, int(active[0]) - lead)
    end = min(len(arr), int(active[-1]) + 1 + tail)
    return arr[start:end]


def normalize_voice_level(samples: np.ndarray, target_rms: float = 0.155, peak_cap: float = 0.86) -> np.ndarray:
    """Match voiced RMS without boosting room noise in pauses."""
    arr = np.asarray(samples, dtype=np.float64)
    active = arr[np.abs(arr) > 0.012]
    if not len(active):
        raise ValueError("Silent performance cannot be normalized")
    rms = float(np.sqrt(np.mean(active ** 2)))
    peak = float(np.max(np.abs(arr)))
    gain = min(peak_cap / max(peak, 1e-6), target_rms / max(rms, 1e-6))
    return arr * gain


def natural_shot_frames(
    speech_samples: int,
    *,
    has_lines: bool,
    explicit_seconds: float | None = None,
    tight: bool = False,
    lead_seconds: float = 0.25,
    release_seconds: float = 0.25,
    min_speaking_seconds: float = 1.4,
    min_silent_seconds: float = 2.0,
) -> int:
    """Compute natural shot length in 24 fps frames without the legacy 4.2s / 5.0s dead-air floor."""
    if explicit_seconds is not None:
        base_frames = round(explicit_seconds * FPS)
    elif not has_lines:
        base_frames = round(min_silent_seconds * FPS)
    elif tight:
        base_frames = round(0.75 * FPS)
    else:
        base_frames = round(min_speaking_seconds * FPS)

    if speech_samples > 0:
        needed = math.ceil((speech_samples + round((lead_seconds + release_seconds) * RATE)) / FRAME)
        return max(base_frames, needed)
    return base_frames


def should_apply_room_echo(place_name: str, mode: str) -> bool:
    """Bypass score.py indoor slapback echo on EXT. exteriors and radio lines."""
    if mode == "radio":
        return False
    lower = place_name.strip().lower()
    if lower.startswith("ext.") or any(
        w in lower for w in ("street", "platform", "outside", "exterior", "snow", "sidewalk", "yard")
    ):
        return False
    return True


def read_wav_mono(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wf:
        ch, sw, sr = wf.getnchannels(), wf.getsampwidth(), wf.getframerate()
        if sw != 2:
            raise ValueError(f"Expected 16-bit PCM WAV: {path}")
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2").astype(np.float64) / 32768.0
        if ch > 1:
            raw = raw.reshape(-1, ch).mean(axis=1)
        return raw, sr


def write_wav_mono(path: Path, samples: np.ndarray, rate: int = RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.int16(np.clip(samples, -1.0, 1.0) * 32767.0)
    with wave.open(str(path), "wb") as wf:
        wf.setparams((1, 2, rate, 0, "NONE", ""))
        wf.writeframes(pcm.tobytes())


class VoiceProvider(Protocol):
    name: str

    def synthesize(
        self,
        text: str,
        voice_id: str,
        cache_dir: Path,
        *,
        pace: float = 1.0,
        voice_ref_wav: Path | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        """Return (48 kHz mono float64 samples, provenance receipt)."""
        ...


class PiperLocalProvider:
    """Fast local CPU Piper ONNX provider (skips Rhubarb viseme extraction for native H3)."""
    name = "local:piper"

    def __init__(self, piper_exe: Path, voices_dir: Path):
        self.piper_exe = Path(piper_exe)
        self.voices_dir = Path(voices_dir)

    def synthesize(
        self,
        text: str,
        voice_id: str,
        cache_dir: Path,
        *,
        pace: float = 1.0,
        voice_ref_wav: Path | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        model = self.voices_dir / f"{voice_id}.onnx"
        if not model.is_file():
            raise FileNotFoundError(f"Missing Piper voice model: {model}")
        key = hashlib.sha256(
            json.dumps([self.name, text.strip(), voice_id, round(pace, 3)], sort_keys=True).encode("utf-8")
        ).hexdigest()[:20]
        cached = cache_dir / f"piper-{key}.wav"
        if not cached.is_file():
            cache_dir.mkdir(parents=True, exist_ok=True)
            tmp = cache_dir / f".tmp-{key}.wav"
            cmd = [str(self.piper_exe), "--model", str(model), "--output_file", str(tmp)]
            if pace != 1.0:
                cmd.extend(["--length_scale", str(pace)])
            subprocess.run(cmd, input=(text.strip() + "\n").encode("utf-8"), check=True, stdout=subprocess.DEVNULL)
            raw, sr = read_wav_mono(tmp)
            tmp.unlink(missing_ok=True)
            cleaned = normalize_voice_level(trim_silence(resample_48k(raw, sr, RATE), RATE))
            write_wav_mono(cached, cleaned, RATE)
        samples, sr = read_wav_mono(cached)
        return resample_48k(samples, sr, RATE), {"provider": self.name, "voice": voice_id, "cost_usd": 0.0}


class SubprocessVoiceCloneProvider:
    """Short-lived local GPU/CPU subprocess wrapper (e.g. Kokoro ONNX, Chatterbox, F5-TTS).

    Exits immediately after writing the WAV so 100% of 16 GB VRAM is released before ComfyUI boots.
    Command template supports {text}, {out_wav}, {voice_id}, {ref_wav}.
    """
    name = "local:command"

    def __init__(self, command_template: list[str]):
        self.command_template = list(command_template)

    def synthesize(
        self,
        text: str,
        voice_id: str,
        cache_dir: Path,
        *,
        pace: float = 1.0,
        voice_ref_wav: Path | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        ref_hash = hashlib.sha256(voice_ref_wav.read_bytes()).hexdigest()[:12] if (voice_ref_wav and voice_ref_wav.is_file()) else "none"
        key = hashlib.sha256(
            json.dumps([self.name, self.command_template, text.strip(), voice_id, ref_hash, round(pace, 3)]).encode("utf-8")
        ).hexdigest()[:20]
        cached = cache_dir / f"cmd-{key}.wav"
        if not cached.is_file():
            cache_dir.mkdir(parents=True, exist_ok=True)
            tmp = cache_dir / f".tmp-{key}.wav"
            mapping = {
                "text": text.strip(),
                "out_wav": str(tmp),
                "voice_id": voice_id,
                "ref_wav": str(voice_ref_wav) if voice_ref_wav else "",
                "pace": str(pace),
            }
            cmd = [part.format(**mapping) for part in self.command_template]
            subprocess.run(cmd, check=True)
            raw, sr = read_wav_mono(tmp)
            tmp.unlink(missing_ok=True)
            cleaned = normalize_voice_level(trim_silence(resample_48k(raw, sr, RATE), RATE))
            write_wav_mono(cached, cleaned, RATE)
        samples, sr = read_wav_mono(cached)
        return resample_48k(samples, sr, RATE), {"provider": self.name, "voice": voice_id, "cost_usd": 0.0}


class HttpTtsApiProvider:
    """Opt-in OpenAI-compatible HTTP TTS provider with local WAV caching and USD tracking."""
    name = "api:tts"

    def __init__(
        self,
        endpoint: str = "https://api.openai.com/v1/audio/speech",
        model: str = "gpt-4o-mini-tts",
        api_key: str | None = None,
    ):
        self.endpoint = endpoint
        self.model = model
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")

    def synthesize(
        self,
        text: str,
        voice_id: str,
        cache_dir: Path,
        *,
        pace: float = 1.0,
        voice_ref_wav: Path | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        key = hashlib.sha256(
            json.dumps([self.name, self.endpoint, self.model, text.strip(), voice_id, round(pace, 3)]).encode("utf-8")
        ).hexdigest()[:20]
        cached = cache_dir / f"api-tts-{key}.wav"
        cost_usd = 0.0
        if not cached.is_file():
            if not self.api_key:
                raise RuntimeError("Set OPENAI_API_KEY (or pass api_key) to use api:tts")
            cache_dir.mkdir(parents=True, exist_ok=True)
            payload = {
                "model": self.model,
                "voice": voice_id,
                "input": text.strip(),
                "response_format": "wav",
                "speed": round(1.0 / max(0.5, pace), 2),
            }
            req = urllib.request.Request(
                self.endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            )
            tmp = cache_dir / f".tmp-{key}.wav"
            with urllib.request.urlopen(req, timeout=120) as resp:
                tmp.write_bytes(resp.read())
            raw, sr = read_wav_mono(tmp)
            tmp.unlink(missing_ok=True)
            cleaned = normalize_voice_level(trim_silence(resample_48k(raw, sr, RATE), RATE))
            write_wav_mono(cached, cleaned, RATE)
            cost_usd = round(len(text.strip()) * 0.000015, 6)
        samples, sr = read_wav_mono(cached)
        return resample_48k(samples, sr, RATE), {
            "provider": f"{self.name}:{self.model}",
            "voice": voice_id,
            "cost_usd": cost_usd,
        }
