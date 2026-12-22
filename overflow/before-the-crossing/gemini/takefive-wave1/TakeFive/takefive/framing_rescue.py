"""Expose finishing.py's zero-GPU moving_region and reaction_lead rescues to episodes.py."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_framing_overrides(project: Path, explicit_path: Path | None = None) -> dict[str, Any]:
    """Load optional framing.json overrides (crop, moving_region, reaction_lead) for an episode."""
    path = explicit_path or (project / "framing.json")
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return data


def active_framing_for_takes(
    overrides: dict[str, Any],
    take_hashes: dict[str, str],
) -> dict[str, Any]:
    """Return only overrides whose for_take SHA-256 matches the currently selected take."""
    active: dict[str, Any] = {}
    for shot_id, cfg in overrides.items():
        if shot_id not in take_hashes:
            continue
        if isinstance(cfg, dict) and "for_take" in cfg and cfg["for_take"] != take_hashes[shot_id]:
            continue
        active[shot_id] = cfg
    return active
