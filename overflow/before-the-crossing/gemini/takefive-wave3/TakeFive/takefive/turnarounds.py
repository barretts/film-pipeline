"""Actor v2 turnaround manifest (front / 3/4 / profile + voice_ref.wav) and H3 RefMod helper."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal


AngleView = Literal["front", "three_quarter", "profile"]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def select_view_for_yaw(yaw_deg: float) -> AngleView:
    """Select the closest neutral actor reference view from Blender's projected camera-to-face yaw."""
    a = abs(yaw_deg)
    if a <= 22.0:
        return "front"
    if a <= 62.0:
        return "three_quarter"
    return "profile"


def build_actor_v2_manifest(
    *,
    appearance: str,
    voice: str,
    front_png: Path,
    three_quarter_png: Path | None = None,
    profile_png: Path | None = None,
    voice_ref_wav: Path | None = None,
    refmod_file: Path | None = None,
) -> dict[str, Any]:
    """Create a backward-compatible actor.json v2 record retaining v1 sha256 + portrait.png fields."""
    views: dict[str, dict[str, str]] = {
        "front": {"file": front_png.name, "sha256": _sha256(front_png)},
    }
    if three_quarter_png and three_quarter_png.is_file():
        views["three_quarter"] = {"file": three_quarter_png.name, "sha256": _sha256(three_quarter_png)}
    if profile_png and profile_png.is_file():
        views["profile"] = {"file": profile_png.name, "sha256": _sha256(profile_png)}

    manifest: dict[str, Any] = {
        "format": 2,
        "appearance": appearance,
        "voice": voice,
        "sha256": views["front"]["sha256"],  # backward-compatible with casting.py v1
        "views": views,
    }
    if voice_ref_wav and voice_ref_wav.is_file():
        manifest["voice_ref"] = {"file": voice_ref_wav.name, "sha256": _sha256(voice_ref_wav)}
    if refmod_file and refmod_file.is_file():
        manifest["refmod"] = {"file": refmod_file.name, "sha256": _sha256(refmod_file)}
    return manifest


def resolve_actor_view(actor_dir: Path, manifest: dict[str, Any], yaw_deg: float) -> Path:
    """Return the best available neutral portrait PNG for the requested camera yaw."""
    desired = select_view_for_yaw(yaw_deg)
    views = manifest.get("views") or {}
    for candidate in (desired, "three_quarter", "front"):
        if candidate in views:
            path = actor_dir / views[candidate]["file"]
            if path.is_file():
                return path
    return actor_dir / "portrait.png"


def attach_refmod_node(graph: Any, conditioning: Any, refmod_filename: str, strength: float = 0.85) -> Any:
    """Wire an optional pre-encoded H3 RefMod conditioning node onto an FL2VA graph."""
    loaded = graph.add("MiniMaxH3LoadRefMod", refmod_name=refmod_filename)
    return graph.add(
        "MiniMaxH3ApplyRefMod",
        conditioning=conditioning,
        refmod=loaded,
        strength=strength,
    )
