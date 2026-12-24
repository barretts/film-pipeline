"""GPU-offloaded (-ngl 99) local GGUF scene director and partial-window dirty-beat replanning.

Runs llama-completion with full GPU offload before ComfyUI starts (exiting cleanly to free
all 16 GB VRAM), and upgrades --reuse-unchanged to re-direct only dirty beats against frozen
neighbors instead of falling back to static local heuristics.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import tempfile
from typing import Any, Callable


CUDA_LLAMA_DLL_PATTERNS = (
    "llama-completion-impl.dll",
    "llama-common.dll",
    "llama.dll",
    "ggml.dll",
    "ggml-base.dll",
    "ggml-cpu*.dll",
    "ggml-cuda*.dll",
    "cudart64_*.dll",
    "cublas64_*.dll",
    "cublasLt64_*.dll",
    "mtmd.dll",
    "libomp.dll",
    "LICENSE*",
)


def llama_command(
    exe: Path,
    model: Path,
    schema_path: Path,
    prompt_path: Path,
    *,
    seed: int = 41,
    max_tokens: int = 2048,
    ctx_size: int = 8192,
    gpu_layers: int = 99,
    threads: int = 6,
) -> list[str]:
    """Build a llama-completion command with GPU offload (-ngl 99) for fast 8B-14B GGUF planning."""
    return [
        str(exe),
        "-m", str(model),
        "-ngl", str(gpu_layers),
        "-t", str(threads),
        "-c", str(ctx_size),
        "-n", str(max_tokens),
        "--temp", "0",
        "--seed", str(seed),
        "-no-cnv",
        "--no-display-prompt",
        "--no-warmup",
        "-jf", str(schema_path),
        "-f", str(prompt_path),
    ]


def ask_local_gguf(
    system: str,
    user: str,
    schema: dict[str, Any],
    *,
    exe: Path,
    model: Path,
    seed: int = 41,
    max_tokens: int = 2048,
    gpu_layers: int = 99,
    check: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Invoke llama-completion in a short-lived subprocess so 100% of VRAM is freed on exit."""
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        schema_file = d / "schema.json"
        prompt_file = d / "prompt.txt"
        schema_file.write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8")
        message = user
        for attempt in range(3):
            prompt = (
                f"<|im_start|>system\n{system}<|im_end|>\n"
                f"<|im_start|>user\n{message}<|im_end|>\n"
                f"<|im_start|>assistant\n"
            )
            prompt_file.write_text(prompt, encoding="utf-8")
            cmd = llama_command(
                exe, model, schema_file, prompt_file,
                seed=seed, max_tokens=max_tokens, gpu_layers=gpu_layers,
            )
            res = subprocess.run(cmd, capture_output=True, timeout=600)
            if res.returncode != 0:
                raise RuntimeError(f"llama-completion failed ({res.returncode}): {res.stderr.decode(errors='replace')[-1000:]}")
            raw = res.stdout.decode("utf-8", errors="replace")
            try:
                answer, _ = json.JSONDecoder().raw_decode(raw[raw.index("{"):])
                if check is not None:
                    check(answer)
                return answer
            except (ValueError, KeyError, TypeError) as exc:
                if attempt == 2:
                    raise ValueError(f"Local GGUF director failed after 3 attempts: {exc}") from exc
                message = f"{user}\n\nFix this validation error in your JSON: {exc}"
    raise RuntimeError("Unreachable")


def build_dirty_window_payload(
    beats: list[dict[str, Any]],
    saved_decisions: dict[str, dict[str, Any]],
    dirty_ids: list[str],
) -> dict[str, Any]:
    """Construct a compact partial-window prompt containing only dirty beats + frozen neighbors."""
    dirty_set = set(dirty_ids)
    by_id = {b["id"]: b for b in beats}
    order = [b["id"] for b in beats]
    frozen_neighbors: dict[str, dict[str, Any]] = {}
    for idx, bid in enumerate(order):
        if bid not in dirty_set:
            continue
        for neighbor_idx in (idx - 1, idx + 1):
            if 0 <= neighbor_idx < len(order):
                nid = order[neighbor_idx]
                if nid not in dirty_set and nid in saved_decisions:
                    frozen_neighbors[nid] = saved_decisions[nid]
    return {
        "dirty_beats": [by_id[bid] for bid in order if bid in dirty_set],
        "frozen_neighbor_decisions": frozen_neighbors,
    }


def replan_dirty_beats(
    beats: list[dict[str, Any]],
    full_schema: dict[str, Any],
    saved_decisions: dict[str, dict[str, Any]],
    dirty_ids: list[str],
    planner_fn: Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Re-direct only dirty_ids via planner_fn while preserving every unchanged beat decision."""
    merged = {bid: dict(saved_decisions[bid]) for bid in saved_decisions if bid not in set(dirty_ids)}
    if not dirty_ids:
        return merged
    sub_schema = {
        "type": "object",
        "properties": {bid: full_schema["properties"][bid] for bid in dirty_ids},
        "required": list(dirty_ids),
        "additionalProperties": False,
    }
    payload = build_dirty_window_payload(beats, saved_decisions, dirty_ids)
    updated = planner_fn(payload, sub_schema)
    for bid in dirty_ids:
        if bid not in updated:
            raise ValueError(f"Partial replan missing decision for dirty beat {bid}")
        merged[bid] = updated[bid]
    return merged
