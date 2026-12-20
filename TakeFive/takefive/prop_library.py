"""Blender-free lookup and physical measurements for the production prop library."""

from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from .script import digest, ROOT

FOLDER = ROOT / "assets" / "Blender"
PAIRS = (("ring_box", "open_ring_box"), ("invitation", "open_invitation"),
         ("journal", "open_journal"), ("laptop_closed", "laptop"),
         ("phone_up", "phone_down"), ("cake", "cut_cake"))
DOCKS = {"radio_dock": "radio", "phone_base": "handset"}
SIDES = ("center", "left", "right", "front", "back")
# Fraction of the shot occupied by the physical move, shared with the sound edit.
MOVE_START, MOVE_END = .16, .81
# Short phrases bridge screenplay vocabulary and Asset Browser names.
ALIASES = {
    "hotel_key": ("room key", "hotel key", "key and fob", "key with a red", "key tag", "key fob"),
    "keycard": ("key card", "room card"), "key": ("door key", "brass key"),
    "mug": ("coffee mug", "coffee cup", "ceramic cup"),
    "phone_up": ("cell phone", "cellphone", "smartphone", "mobile", "phone"),
    "phone_down": ("face down phone", "phone face down"), "phone_base": ("desk phone", "landline"),
    "bell": ("desk bell", "counter bell", "call bell"),
    "invitation": ("sealed envelope", "envelope"), "open_invitation": ("open envelope", "opened envelope"),
    "ring_box": ("ring box", "velvet box", "ring case"), "open_ring_box": ("open ring box",),
    "band": ("wedding ring",), "engagement_ring": ("diamond ring", "engagement ring", "ring"),
    "pendant": ("necklace", "locket"), "journal": ("notebook", "diary"),
    "laptop": ("computer", "notebook computer"), "laptop_closed": ("closed laptop",),
    "photo_frame": ("framed photo",), "photograph": ("photo",), "handset": ("phone receiver", "telephone receiver"),
    "keyboard": ("computer keyboard",),
    "cake_slice": ("slice of cake",), "teacup": ("tea cup",), "tumbler": ("water glass",),
    "duffel": ("travel bag", "overnight bag", "sports bag", "duffel bag"),
    "wine_glass": ("wineglass",), "radio": ("walkie talkie",), "prescription": ("pill bottle",),
}
# Shared descriptive words alone are poor evidence of object identity.
GENERIC = frozenset("a an the one desk room front box case top small old large black red blue white gold silver "
                    "leather paper wooden metal wood brass ceramic glass office hotel kitchen hand pocket".split())


def family(asset):
    return next((pair for pair in PAIRS if asset in pair), (asset,))


def words(text):
    return " ".join(re.findall("[a-z0-9]+", text.lower()))


def match_score(item, name, description):
    ident = item["id"]
    title = words(ident)
    terms = {title, words(item["name"]), *ALIASES.get(ident, ())}
    full = " " + words(description) + " "
    named = " " + words(name) + " "

    def points(text):
        return max((10 + 6 * term.count(" ") for term in terms if f" {term} " in text), default=0)

    # More specific matches beat bare words. Tags break ties and reinforce partial phrases.
    score = max(points(full), points(named) + (3 if " " in words(name) and points(named) else 0))
    if ident == "laptop_closed" and " closed " in full and " laptop " in full:
        score += 12
    if ident=="hotel_key" and " key " in full and " fob " in full and " car " not in full:
        score += 24
    tokens = set((full + named).split()) - GENERIC
    tags = tokens.intersection(item["tags"])
    parts = tokens.intersection(title.split())
    if not score and not parts and len(tags) < 2:
        return 0
    return score + 2 * len(tags) + 2 * len(parts) + (2 if title == words(name) else 0)


class Catalog:
    def __init__(self, folder=FOLDER):
        self.folder = Path(folder)
        meta = json.loads((self.folder / "catalog.json").read_text("utf8"))
        self.library = self.folder / "TakeFive.blend"
        stamps = json.loads((self.folder / "revisions.json").read_text("utf8"))
        if (meta["library"] != self.library.name or
                hashlib.sha256(self.library.read_bytes()).hexdigest() != stamps["library_sha256"]):
            raise ValueError("The Blender prop library changed. Rebuild the catalog and revisions together.")
        self.assets = {item["id"]: item for item in meta["assets"]}
        if len(self.assets) != len(meta["assets"]) or self.assets.keys() != stamps["revisions"].keys():
            raise ValueError("Mismatched or duplicate Blender asset IDs")
        for key, item in self.assets.items():
            item["revision"] = digest(item, stamps["revisions"][key])[:16]

    def get(self, key):
        if key not in self.assets:
            raise ValueError(f"Unknown asset '{key}'. See assets/Blender/index.html for valid IDs.")
        return self.assets[key]

    def prop(self, key):
        item = self.get(key)
        if item["category"] == "Furniture":
            raise ValueError(f"{key} is furniture. Use a surface under Place instead.")
        return item

    def candidates(self, name, description, count=4):
        ranked = [(match_score(item, name, description), key) for key, item in self.assets.items()
                  if item["category"] != "Furniture"]
        ranked.sort(key=lambda pair: -pair[0])
        return [key for score, key in ranked if score >= 4][:count]

    def model(self, key, size=None):
        """The same scale applies to the mesh, grip, surface offsets and clearances."""
        item = self.get(key)
        scale = [a/b for a, b in zip(size, item["size_cm"], strict=True)] if size else [1., 1., 1.]

        def scaled(values):
            return [round(x * factor * .01, 7) for x, factor in zip(values, scale + scale[:2])]

        return dict(asset=key, revision=item["revision"], scale=scale, size=scaled(item["size_cm"]),
                    anchors={k: scaled(v) for k, v in item["anchors_cm"].items()},
                    surfaces={k: scaled(v) for k, v in item["surfaces_cm"].items()},
                    clearance={k: v * scale[2] * .01 for k, v in item["clearance_cm"].items()})


@lru_cache(maxsize=1)
def catalog():
    return Catalog()


def placement(value):
    match = re.fullmatch(r"@?([\w-]+)\.([\w-]+)(?:\s+(\w+))?", value)
    if not match or (match[3] or "center") not in SIDES:
        raise ValueError(f"Use support.surface and optionally {'/'.join(SIDES)}, e.g. reception.ledge left")
    return dict(support=match[1], surface=match[2], side=match[3] or "center")


def note(kind, value):
    """Check a writer instruction even when the ID isn't used until a later scene."""
    if kind in ("asset", "state"):
        catalog().prop(value)
    return placement(value) if kind == "place" else value
