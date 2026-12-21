"""Composable Blender room kits, scaled prop primitives, and 3D eyeline projection."""
from __future__ import annotations

import math
import re
from typing import Any


ROOM_KITS = (
    "counter_lobby",
    "bedroom",
    "corridor",
    "table_room",
    "radio_room",
    "exterior",
    "unfurnished",
)

# Default bounding boxes (length, width, height) in meters for parametric prop proxies
PROP_DIMENSIONS_M: dict[str, tuple[float, float, float]] = {
    "flat_card": (0.16, 0.009, 0.10),
    "small_hardware": (0.08, 0.015, 0.12),
    "cylinder_cup": (0.085, 0.085, 0.10),
    "handset": (0.065, 0.035, 0.17),
    "bag_box": (0.34, 0.16, 0.24),
    "wearable": (0.12, 0.02, 0.14),
}


def infer_room_kit(place_name: str, description: str) -> str:
    """Select a coarse furniture kit from location metadata without leaking office desks into bedrooms."""
    blob = f"{place_name} {description}".lower()
    if re.search(r"\b(street|sidewalk|platform|outside|exterior|outdoors|snowfield|yard)\b", blob):
        return "exterior"
    if re.search(r"\b(front desk|reception desk|check[- ]in counter|concierge)\b", blob):
        return "counter_lobby"
    if re.search(r"\b(suite|bedroom|bed\b|headboard|nightstand|hotel room|ward|hospital)\b", blob):
        return "bedroom"
    if re.search(r"\b(corridor|hallway|landing|elevator|lift|stairwell)\b", blob):
        return "corridor"
    if re.search(r"\b(radio|transceiver|polar station|workbench)\b", blob):
        return "radio_room"
    if re.search(r"\b(table|diner|booth|cafe|office|desk|ticket office)\b", blob):
        return "table_room"
    return "unfurnished"


def infer_prop_shape(name: str, appearance: str) -> str:
    blob = f"{name} {appearance}".lower()
    if re.search(r"\b(key|fob|latch|coin|ring|locket|pin)\b", blob):
        return "small_hardware"
    if re.search(r"\b(cup|mug|glass|bottle|flask|thermos)\b", blob):
        return "cylinder_cup"
    if re.search(r"\b(walkie|radio|phone|handset|flashlight|torch)\b", blob):
        return "handset"
    if re.search(r"\b(bag|case|briefcase|box|parcel|package)\b", blob):
        return "bag_box"
    if re.search(r"\b(pendant|necklace|wristband|bracelet|watch|glasses|hat)\b", blob):
        return "wearable"
    return "flat_card"


def compute_eyeline_vector(
    cam_pos: tuple[float, float, float],
    cam_target: tuple[float, float, float],
    subject_eye: tuple[float, float, float],
    partner_eye: tuple[float, float, float],
    partner_name: str | None = None,
) -> dict[str, Any]:
    """Project a subject->partner gaze ray into camera view space.

    Replaces the brittle `actor_index % 2` eyeline heuristic so 3+ character scenes
    and height-mismatched (seated vs standing) exchanges maintain true 180-degree geography.
    """
    def sub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    def norm(v):
        mag = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
        return (v[0] / mag, v[1] / mag, v[2] / mag) if mag > 1e-8 else (0.0, 1.0, 0.0)

    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

    def dot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    cam_fwd = norm(sub(cam_target, cam_pos))
    world_up = (0.0, 0.0, 1.0)
    cam_right = norm(cross(cam_fwd, world_up))
    cam_up = norm(cross(cam_right, cam_fwd))

    gaze = norm(sub(partner_eye, subject_eye))
    gx = dot(gaze, cam_right)
    gy = dot(gaze, cam_up)
    gz = dot(gaze, cam_fwd)

    # Positive horizontal_deg = looking toward screen right; negative = screen left
    horiz_deg = math.degrees(math.atan2(gx, max(0.05, abs(gz))))
    vert_deg = math.degrees(math.asin(max(-1.0, min(1.0, gy))))
    side = "right" if horiz_deg > 4.0 else "left" if horiz_deg < -4.0 else "center"
    return {
        "horizontal_deg": round(horiz_deg, 1),
        "vertical_deg": round(vert_deg, 1),
        "screen_side": side,
        "target_name": partner_name,
    }


def workbench_settings(scene: Any) -> None:
    """Configure Blender Workbench for sub-second flat clay pre-vis (replaces CPU Cycles)."""
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "OBJECT"
    shading.show_shadows = False
    shading.show_specular_highlight = False
    scene.display.render_aa = "OFF"
    scene.view_settings.view_transform = "Standard"


def build_kit_furniture(kit: str, box_fn: Any, wx: float) -> dict[str, tuple[float, float, float]]:
    """Populate only kit-appropriate coarse landmarks and return floor marks."""
    marks: dict[str, tuple[float, float, float]] = {
        "center": (0.0, -0.23, 0.0),
        "left": (-1.8, -0.20, 0.0),
        "right": (1.8, -0.20, 0.0),
        "work": (wx, -0.25, 0.0),
        "staff": (wx, 0.93, 0.0),
        "visitor": (wx * 0.44, -0.38, 0.0),
    }
    if kit == "bedroom":
        box_fn("Bed frame", (wx, 0.55, 0.30), (1.85, 2.05, 0.52), "6B4B35")
        box_fn("Headboard", (wx, 1.56, 0.85), (1.90, 0.10, 1.15), "5A3D2B")
        box_fn("Nightstand", (wx + 1.25, 1.25, 0.34), (0.55, 0.48, 0.68), "6B4B35")
        marks.update(work=(wx + 1.25, 0.45, 0.0), staff=(wx - 1.2, 0.20, 0.0))
    elif kit == "corridor":
        box_fn("Corridor wall near", (0.0, -1.65, 1.80), (12.0, 0.16, 3.60), "274352")
        marks.update(left=(-2.2, -0.15, 0.0), right=(2.2, -0.15, 0.0))
    elif kit == "table_room":
        box_fn("Table top", (wx, 0.36, 0.76), (1.45, 0.78, 0.08), "8E694E")
    elif kit == "unfurnished":
        pass  # Empty room shell only; zero hallucinated office desks
    return marks
