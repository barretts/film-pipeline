"""Word-level audio alignment for [cut] dialogue bridges and phrase-locked captions.

Replaces story_audio.py::word_boundary()'s scratch-Piper DTW so [cut] markers align
accurately on any voice (Piper, Kokoro, cloned voices, or human --recording WAV/MP3s).
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
from typing import Any

RATE = 48000
FRAME = 2000  # 48000 / 24 fps


@dataclass(frozen=True)
class WordSpan:
    word: str
    start_s: float
    end_s: float

    @property
    def start_sample(self) -> int:
        return round(self.start_s * RATE)

    @property
    def end_sample(self) -> int:
        return round(self.end_s * RATE)


def _norm_tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.casefold())


def find_cut_sample(
    full_text: str,
    cut_before: str,
    words: list[WordSpan],
    total_samples: int,
) -> int:
    """Locate the exact 48 kHz sample boundary immediately before `cut_before` using aligned WordSpans."""
    suffix_tokens = _norm_tokens(cut_before)
    if not suffix_tokens:
        raise ValueError("cut_before must contain at least one spoken word")
    aligned_tokens = [_norm_tokens(w.word)[0] if _norm_tokens(w.word) else "" for w in words]

    # Search from the end to match the final occurrence of the suffix phrase
    n = len(suffix_tokens)
    match_idx: int | None = None
    for i in range(len(aligned_tokens) - n, -1, -1):
        if aligned_tokens[i : i + n] == suffix_tokens:
            match_idx = i
            break

    if match_idx is None:
        # Fallback: proportional character ratio if Whisper dropped a short function word
        prefix_len = max(1, len(full_text) - len(cut_before))
        ratio = prefix_len / max(1, len(full_text))
        boundary = round(total_samples * ratio)
    else:
        boundary = words[match_idx].start_sample
        if match_idx > 0:
            # Midpoint in the micro-pause between the previous word's end and the cut word's start
            prev_end = words[match_idx - 1].end_sample
            if prev_end <= boundary:
                boundary = (prev_end + boundary) // 2

    if not FRAME <= boundary <= total_samples - FRAME:
        boundary = max(FRAME, min(total_samples - FRAME, boundary))
    return boundary


def align_with_whisper_subprocess(
    wav_path: Path,
    *,
    python_exe: Path,
    model_size: str = "base.en",
    device: str = "cpu",
) -> list[WordSpan]:
    """Run faster-whisper / openai-whisper in an isolated subprocess to extract word timestamps."""
    code = (
        "import json, sys; "
        "from faster_whisper import WhisperModel; "
        "m = WhisperModel(sys.argv[2], device=sys.argv[3]); "
        "segs, _ = m.transcribe(sys.argv[1], word_timestamps=True); "
        "out = [{'word': w.word.strip(), 'start': w.start, 'end': w.end} "
        "for s in segs for w in (s.words or [])]; "
        "print(json.dumps(out))"
    )
    raw = subprocess.check_output(
        [str(python_exe), "-I", "-B", "-c", code, str(wav_path), model_size, device],
        text=True,
        timeout=180,
    )
    items = json.loads(raw)
    return [WordSpan(word=i["word"], start_s=float(i["start"]), end_s=float(i["end"])) for i in items]


def phrase_timings_from_words(
    phrases: list[str],
    words: list[WordSpan],
    clip_start_sample: int,
    clip_end_sample: int,
) -> list[tuple[float, float, str]]:
    """Map social.py caption phrases onto exact word timestamps instead of character-length estimates."""
    cursor = 0
    results: list[tuple[float, float, str]] = []
    for idx, phrase in enumerate(phrases):
        count = max(1, len(_norm_tokens(phrase)))
        span = words[cursor : cursor + count]
        if span:
            start_s = (clip_start_sample + span[0].start_sample) / RATE
            end_s = (clip_start_sample + span[-1].end_sample) / RATE
            cursor += len(span)
        else:
            start_s = clip_start_sample / RATE
            end_s = clip_end_sample / RATE
        if idx == len(phrases) - 1:
            end_s = max(end_s, clip_end_sample / RATE)
        results.append((round(start_s, 3), round(end_s, 3), phrase))
    return results
