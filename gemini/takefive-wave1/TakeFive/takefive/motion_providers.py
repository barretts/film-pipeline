"""Persistent ComfyUI engine flags, H3 checkpoint batching, voiced REF2VA tuning, and MotionProviders."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class H3SamplingProfile:
    """Sampling parameters tuned separately for FL2VA, voiced REF2VA, and silent REF2VA."""
    model: str
    steps: int
    sparsity: float | None
    shift_video: float
    shift_audio: float
    use_turbo_lora: bool


def h3_profile_for_shot(shot: dict[str, Any], has_onscreen_speech: bool) -> H3SamplingProfile:
    """Prevent voiced guided shots from degrading to aggressive 4-step 0.75-sparsity b-roll settings."""
    model = shot.get("model", "ref2va")
    if model == "fl2va":
        return H3SamplingProfile(
            model="fl2va",
            steps=8,
            sparsity=None,
            shift_video=12.0,
            shift_audio=3.0,
            use_turbo_lora=False,
        )
    if has_onscreen_speech:
        # Voiced REF2VA (e.g. guided acting/walking dialogue): keep lower VSA sparsity & 6 steps for crisp lips
        return H3SamplingProfile(
            model="ref2va",
            steps=int(shot.get("voiced_steps", 6)),
            sparsity=float(shot.get("voiced_sparsity", 0.45)),
            shift_video=6.0,
            shift_audio=3.0,
            use_turbo_lora=True,
        )
    # Silent listeners, wide walks, and prop inserts: fast 4-step Turbo + 0.75 VSA sparsity
    return H3SamplingProfile(
        model="ref2va",
        steps=int(shot.get("steps", 4)),
        sparsity=float(shot.get("sparsity", 0.75)),
        shift_video=6.0,
        shift_audio=3.0,
        use_turbo_lora=True,
    )


def batch_h3_shots(shot_ids: list[str], direction_shots: dict[str, dict[str, Any]]) -> list[str]:
    """Order missing H3 shots by (checkpoint, adapter) so ComfyUI loads each 20GB+ model at most once.

    Groups all FL2VA shots first, then all REF2VA shots, sub-grouped by optional LoRA adapter name,
    preserving original timeline order within each group.
    """
    def sort_key(idx_and_id: tuple[int, str]) -> tuple[int, str, int]:
        idx, sid = idx_and_id
        cfg = direction_shots.get(sid, {})
        model_rank = 0 if cfg.get("model") == "fl2va" else 1
        adapter = (cfg.get("adapter") or {}).get("name", "")
        return (model_rank, adapter, idx)

    return [sid for _, sid in sorted(enumerate(shot_ids), key=sort_key)]


def comfy_engine_flags(*, cpu: bool = False, reserve_vram_gb: float = 1.0, extensions: tuple[str, ...] = ()) -> list[str]:
    """Build ComfyUI CLI flags WITHOUT --cache-none so UNET/CLIP/VAE stay resident across batched shots."""
    if cpu:
        flags = ["--cpu", "--disable-xformers", "--disable-dynamic-vram"]
    else:
        # Omit --cache-none; keep --lowvram and --reserve-vram so 16GB RTX 4060 Ti avoids WDDM spillover
        flags = ["--lowvram", "--reserve-vram", f"{reserve_vram_gb:.1f}"]
    if extensions:
        flags.extend(["--whitelist-custom-nodes", *extensions])
    return flags


def resolve_motion_provider(beat_id: str, overrides: dict[str, str] | None = None, default: str = "local:minimax-h3") -> str:
    """Resolve per-shot motion provider (defaults to local MiniMax H3; opt-in API fallback per beat)."""
    if overrides and beat_id in overrides:
        provider = overrides[beat_id]
    else:
        provider = default
    if provider != "local:minimax-h3" and not provider.startswith("api:"):
        raise ValueError(f"Unsupported motion provider for {beat_id}: {provider!r}")
    return provider
