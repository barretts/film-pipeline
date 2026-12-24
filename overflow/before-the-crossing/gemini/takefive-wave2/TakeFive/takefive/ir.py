"""Pydantic v2 Intermediate Representation (IR) and topological asset DAG for TakeFive."""
from __future__ import annotations

from graphlib import CycleError, TopologicalSorter
import hashlib
import json
from pathlib import Path
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    def stable_digest(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class ProviderConfig(StrictModel):
    """Per-stage or per-shot provider routing (local-first, API opt-in)."""
    director: str = "local:rules"          # local:rules | local:gguf | api:openrouter
    voice: str = "local:piper"             # local:piper | local:kokoro | local:command | api:tts
    image: str = "local:flux2-klein"       # local:flux2-klein | local:comfy-workflow | api:image
    motion: str = "local:minimax-h3"       # local:minimax-h3 | api:openrouter-video
    budget_usd: float = Field(default=0.0, ge=0.0)


class AssetNode(StrictModel):
    """Hierarchical cast, set, or prop asset node (ported from crossing-first/film.json)."""
    id: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")
    kind: Literal["actor", "wardrobe", "location", "prop", "variant"]
    label: str
    description: str
    parent: str | None = None
    references: list[str] = Field(default_factory=list)
    dimensions_m: tuple[float, float, float] | None = None  # (length, width, height) in meters
    prop_shape: Literal[
        "flat_card", "small_hardware", "cylinder_cup", "handset", "bag_box", "wearable"
    ] | None = None


class EyelineVector(StrictModel):
    """3D camera-space gaze direction projected from Blender."""
    horizontal_deg: float  # negative = screen left, positive = screen right
    vertical_deg: float    # negative = looking down, positive = looking up
    screen_side: Literal["left", "right", "center"]
    target_name: str | None = None

    def to_prompt_phrase(self) -> str:
        if self.screen_side == "center" and abs(self.horizontal_deg) < 4.0:
            horiz = "nearly straight toward the lens"
        else:
            horiz = f"toward screen {self.screen_side} ({abs(self.horizontal_deg):.0f} deg off-axis)"
        if self.vertical_deg < -8.0:
            vert = ", gaze angled slightly downward"
        elif self.vertical_deg > 8.0:
            vert = ", gaze angled slightly upward"
        else:
            vert = " at eye level"
        return f"looking {horiz}{vert}"


class StillIntent(StrictModel):
    """Model-agnostic specification for generating an opening or ending photographic frame.

    Keeps FLUX-specific 'Image 1 / Image 2' slot indices out of screenplays and planning logic.
    """
    beat_id: str
    slot: Literal["opening", "ending", "asset"] = "opening"
    width: int = Field(ge=64, le=4096)
    height: int = Field(ge=64, le=4096)
    seed: int = Field(ge=0)
    style: str
    location_name: str
    location_description: str
    surface_material: str | None = None
    framing: str
    action_pose: str
    visible_cast: list[str] = Field(default_factory=list)
    cast_descriptions: dict[str, str] = Field(default_factory=dict)
    prop_descriptions: dict[str, str] = Field(default_factory=dict)
    eyeline: EyelineVector | None = None
    # Ordered reference image paths keyed by semantic role
    location_plate: str | None = None
    cast_refs: list[str] = Field(default_factory=list)
    prop_refs: list[str] = Field(default_factory=list)
    blender_clay: str | None = None
    blender_depth: str | None = None
    previous_frame: str | None = None

    @field_validator("width", "height")
    @classmethod
    def must_be_even(cls, value: int) -> int:
        if value % 2 != 0:
            raise ValueError("Image dimensions must be even")
        return value


class BeatSpec(StrictModel):
    """Canonical beat record decoupled from positional shot numbering."""
    beat_id: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")
    index: int = Field(ge=0)
    place: str
    room_kit: Literal[
        "counter_lobby", "bedroom", "corridor", "table_room", "radio_room", "exterior", "unfurnished"
    ] = "unfurnished"
    camera: Literal["wide", "medium", "close", "insert"]
    coverage: Literal["written", "angled", "shoulder", "tight", "pair"] = "written"
    visible: list[str] = Field(default_factory=list)
    partner: str | None = None
    props: dict[str, str] = Field(default_factory=dict)
    action: str
    end_mode: Literal["free", "pose", "written"] = "free"
    end_pose: str = ""
    guide_take_pin: str | None = None
    asset_variants: dict[str, str] = Field(default_factory=dict)


class RunCostSummary(StrictModel):
    gpu_seconds: float = 0.0
    gpu_board_wh: float | None = None
    peak_vram_mib: int | None = None
    api_usd: float = 0.0
    reused_shots: int = 0
    generated_shots: int = 0


def resolve_asset_dag(assets: dict[str, AssetNode]) -> list[str]:
    """Return topological build order for hierarchical assets, rejecting missing refs or cycles."""
    graph: dict[str, list[str]] = {}
    for asset_id, node in assets.items():
        deps = list(node.references)
        if node.parent and node.parent not in deps:
            deps.append(node.parent)
        missing = [d for d in deps if d not in assets]
        if missing:
            raise ValueError(f"Asset '{asset_id}' references unknown asset(s): {', '.join(missing)}")
        graph[asset_id] = deps
    try:
        return list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError(f"Cyclic asset dependency detected: {exc}") from exc


def export_json_schema(model: type[BaseModel], destination: Path | None = None) -> dict[str, Any]:
    """Export a strict JSON Schema dict suitable for llama.cpp -jf or OpenRouter structured output."""
    schema = model.model_json_schema()
    if destination is not None:
        destination.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
    return schema
