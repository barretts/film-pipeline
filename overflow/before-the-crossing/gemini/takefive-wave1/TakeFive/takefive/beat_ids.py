"""Stable content-slug beat IDs, scene-scoped cast resolution, and per-shot guide reuse."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

BEAT_TAG_RE = re.compile(r"^\s*\[beat:([a-zA-Z0-9][a-zA-Z0-9_-]{0,47})\]\s*$")


def _slug(text: str, max_len: int = 20) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", text.casefold()).strip("_")
    return cleaned[:max_len].strip("_") or "beat"


def assign_beat_ids(shots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Assign stable, insertion-safe beat_ids decoupled from positional shot001 numbering.

    If a shot already carries an explicit `beat_anchor` (e.g. from `[beat:eli_tie]`),
    that exact ID is preserved. Otherwise a deterministic slug is derived from
    (place, visible/speaker, first 4 content words of action/dialogue) with a
    collision suffix only when two beats in the same episode share the same slug.
    """
    seen: dict[str, int] = {}
    for idx, shot in enumerate(shots):
        shot["index"] = idx
        anchor = shot.get("beat_anchor")
        if anchor:
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", anchor):
                raise ValueError(f"Invalid explicit beat anchor: {anchor!r}")
            if anchor in seen:
                raise ValueError(f"Duplicate explicit beat anchor: {anchor!r}")
            seen[anchor] = 1
            shot["beat_id"] = anchor
            continue

        place_slug = _slug(shot.get("place", "set"), 12)
        who = (shot.get("visible") or ["insert"])[0]
        who_slug = _slug(who, 10)
        lines = shot.get("lines") or []
        snippet_src = lines[0]["text"] if lines else shot.get("action", "")
        words = re.findall(r"[a-zA-Z0-9]+", snippet_src.casefold())[:4]
        snip = "_".join(words)[:20] or "beat"
        base_id = f"{place_slug}_{who_slug}_{snip}"
        count = seen.get(base_id, 0) + 1
        seen[base_id] = count
        shot["beat_id"] = base_id if count == 1 else f"{base_id}_{count}"
    return shots


def stable_seed(base_seed: int, stage: str, beat_id: str) -> int:
    """Derive deterministic FLUX/H3 seeds from beat_id so inserting earlier beats never mutates downstream seeds."""
    raw = json.dumps([base_seed, stage, beat_id], ensure_ascii=False).encode("utf-8")
    return int(hashlib.sha256(raw).hexdigest()[:8], 16)


def scene_active_cast(shots: list[dict[str, Any]], shot_index: int) -> list[str]:
    """Compute the active cast for the contiguous scene containing shot_index.

    Fixes scene_director.py's 3rd-character series bug where len(plan['state']['people']) > 2
    disabled over-the-shoulder and pair coverage for every future 2-person scene.
    """
    place = shots[shot_index]["place"]
    lo = shot_index
    while lo > 0 and shots[lo - 1]["place"] == place:
        lo -= 1
    hi = shot_index
    while hi + 1 < len(shots) and shots[hi + 1]["place"] == place:
        hi += 1

    active: list[str] = []
    for s in shots[lo : hi + 1]:
        for person in s.get("visible", []):
            if person not in active:
                active.append(person)
        for line in s.get("lines", []):
            if line.get("mode") == "onscreen" and line.get("speaker") not in active:
                active.append(line["speaker"])
    return active


def per_shot_guide_compatible(
    prior_stage: dict[str, Any],
    new_stage: dict[str, Any],
    prior_shot: dict[str, Any],
    new_shot: dict[str, Any],
) -> bool:
    """Scope Blender guide reuse to the per-shot subset of sets, cast, and props.

    Adding a new prop in Shot 19 or a walk-on actor in Shot 20 will no longer invalidate
    cached Blender guides for Shots 1..18.
    """
    if any(prior_stage.get(k) != new_stage.get(k) for k in ("width", "height", "fps")):
        return False
    if prior_shot != new_shot:
        return False
    place = new_shot["set"]
    if prior_stage.get("sets", {}).get(place) != new_stage.get("sets", {}).get(place):
        return False
    for actor in new_shot.get("actors", {}):
        if prior_stage.get("cast", {}).get(actor) != new_stage.get("cast", {}).get(actor):
            return False
    for prop in new_shot.get("props", {}):
        if prior_stage.get("props", {}).get(prop) != new_stage.get("props", {}).get(prop):
            return False
    return True
