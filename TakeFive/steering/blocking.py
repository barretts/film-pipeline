"""Validate saved Blender stage data and read explicit timed poses."""
import math
import re


PALETTE = {"orange": "B85931", "teal": "318780", "blue": "426582", "navy": "35455D", "olive": "626E47",
           "gray": "76838A", "brown": "76513C", "black": "303238", "red": "AD4941", "yellow": "C69D42",
           "cream": "DBCCAB", "white": "DEE2DE", "purple": "755E80"}
ROLES = ["absent","stand","sit","talk","talk_seated","listen","listen_seated","enter","exit","walk","walk_away","open","lean"]
MARKS = ["carry","door","outside","visitor","staff","staff_back","work","center","left","right","far"]
POSES = ["none","nod","look","lean","point","raise_hand","talk"]
VIEWS = ["wide","medium","close","insert"]


def directed_poses(text, length):
    signals = [(r"rais\w* (?:\w+ )?hand","raise_hand"),(r"\bpoints?\b","point"),
               (r"\bnods?\b","nod"),(r"looks? (?:over|back)","look"),(r"looks? up","look_up"),(r"\bleans? in","lean")]
    cues = []
    for clause in re.split(r"(?<!\d)\.|\.(?!\d)|;|\band then\b|\band\s+(?=at\b)",text.lower()):
        for pattern,kind in signals:
            if not re.search(pattern,clause):
                continue
            at_frame = re.search(r"\b(?:at )?frame\s+(\d+)\b",clause)
            at_time = re.search(r"\bat\s+(\d+(?:\.\d+)?)\s*(?:seconds?|s)\b",clause)
            f = int(at_frame[1]) if at_frame else round(24*float(at_time[1])) if at_time else length//2
            if not 0<=f<length:
                raise ValueError(f"A directed pose at frame {f} falls outside a {length}-frame shot")
            cues.append({"frame":f,"pose":kind,"weight":1.})
    return cues





def validate(plan):
    if plan["version"]!=1 or not plan["shots"] or not plan["sets"] or plan["fps"]!=24:
        raise ValueError("Expected a version 1 steering film with sets and shots at 24 fps")
    if any(type(plan[k]) is not int or not 64 <= plan[k] <= 4096 or plan[k]%2 for k in ("width","height")):
        raise ValueError("Use even dimensions from 64 to 4096 pixels")
    ids = set()
    for shot in plan["shots"]:
        ident, n, cam = shot["id"], shot["frames"], shot["camera"]
        if ident in ids or not re.fullmatch(r"[A-Za-z0-9_-]+",ident) or type(n) is not int or not 2 <= n <= 480:
            raise ValueError(f"Invalid or duplicate shot ID or frame count: {ident}")
        ids.add(ident)
        if (shot["set"] not in plan["sets"] or cam["view"] not in VIEWS
                or cam["focus"] not in ["room","door","work",*shot["actors"]]):
            raise ValueError(f"{ident}: invalid set, camera or focus")
        if (cam.get("move","still") not in ("still","track","push","pull","left","right")
                or (cam.get("move")=="track" and cam["focus"] not in shot["actors"])):
            raise ValueError(f"{ident}: invalid camera move or missing tracking subject")
        for name,b in shot["actors"].items():
            if (name not in plan["cast"] or b["action"] not in ROLES[1:] or b["from"] not in MARKS
                    or b["to"] not in MARKS or b["face"] not in ["carry","front","door","work","left","right",*plan["cast"]]):
                raise ValueError(f"{ident}: invalid actor or blocking for {name}")
            if not (type(b["start_frame"]) is int and type(b["end_frame"]) is int and 0<=b["start_frame"]<b["end_frame"]<n):
                raise ValueError(f"{ident}: {name}'s action needs increasing frame indices inside the shot")
            for p in b["poses"]:
                if (type(p["frame"]) is not int or not 0<=p["frame"]<n or p["pose"] not in [*POSES[1:],"look_up","collar"]
                        or not math.isfinite(p["weight"]) or not 0<=p["weight"]<=1
                        or type(p.get("hold_frames",0)) is not int or not 0<=p.get("hold_frames",0)<n-p["frame"]):
                    raise ValueError(f"{ident}: invalid timed pose for {name}")
