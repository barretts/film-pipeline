from pathlib import Path

BUILD = Path("/tmp/wave1_build")

# 8. TakeFive/takefive/screenplay.py
(BUILD / "TakeFive/takefive/screenplay.py").write_text('''"""Compile a line-oriented screenplay into cast, continuity and camera beats.

A blank line ends a beat. A change of on-camera speaker starts a reverse
automatically. Author directions are retained, never sent through a paraphraser.
"""
from copy import deepcopy
import re

from .script import digest
from .story_audio import VOICES
from .voice_providers import is_valid_voice_spec

PROP_ID = re.compile(r"(?<!\\w)@([a-zA-Z0-9][a-zA-Z0-9_-]*)")
BEAT_TAG_RE = re.compile(r"^\\[beat:([a-zA-Z0-9][a-zA-Z0-9_-]{0,47})\\]$", re.I)


def prop_ids(text, inventory):
    by_id = {name.casefold(): name for name in inventory}
    marked = []
    for token in PROP_ID.findall(text):
        if token.casefold() not in by_id:
            raise ValueError(f"Unknown prop @{token}. Check its spelling or add 'Prop {token}: description' above the scene.")
        name = by_id[token.casefold()]
        if name not in marked:
            marked.append(name)
    return marked


def without_ids(text):
    return PROP_ID.sub(lambda m: re.sub("[-_]", " ", m[1]), text)


def prose_input(text, prior):
    """Share a Prop declaration between free prose and the full screenplay format."""
    header = re.compile(r"^[ \\t]*Prop[ \\t]+@?([\\w-]+)[ \\t]*:([^\\n]*)$", re.I | re.M)
    body = header.sub("", text).strip() if header.search(text) else text
    if not body or is_screenplay(body, prior):
        return None
    if header.search(text):
        prior = deepcopy(prior) if prior else initial_state()
        for name, description in header.findall(text):
            _declare(prior, "props", name, description.strip())
    prop_ids(body, (prior or {}).get("props", {}))
    return body, prior


def is_screenplay(text, prior=None):
    """A continuation may begin with just a line from a returning character."""
    markers = (r"^\\s*(?:(?:INT|EXT)\\.\\s+|(?:Title|Camera|Hold|Cue|Beat)\\s*:|"
               r"(?:Cast|Wardrobe|Location|Prop|Holder|Voice|View|Pronounce)\\s+[^:\\n]+:)")
    if re.search(markers, text, re.I | re.M):
        return True
    return any(re.search(r"^\\s*" + re.escape(role) + r"\\s*(?:\\([^()\\n]+\\))?\\s*:", text, re.M)
               for role in (prior or {}).get("people", {}))


def tag(name):
    key = re.sub("[^a-z0-9]+", "-", name.casefold()).strip("-")
    if not key or len(key) > 55:
        raise ValueError(f"Use a short, distinct name with letters or numbers: {name!r}")
    return key


def initial_state():
    return {"people": {}, "places": {}, "props": {}, "place": "", "history": []}


def names_in(text, options):
    def match(name):
        return re.search(r"(?<!\\w)" + re.escape(name) + r"(?!\\w)", text, re.I)
    positions = [(m.start(), name) for name in options if (m := match(name))]
    return [name for _, name in sorted(positions)]


def _declare(state, kind, name, value, voice=None):
    if any(tag(name) == tag(other) and name != other for other in state[kind]):
        raise ValueError(f"Ambiguous {kind} name {name}")
    if not value.strip():
        raise ValueError(f"Missing description for {name}")
    old = state[kind].get(name)
    if old and old["appearance"] != value:
        raise ValueError(f"{name} is already defined. Use a new name, a wardrobe change or an explicit recast.")
    if not old:
        state[kind][name] = {"appearance": value}
        if kind == "people":
            state[kind][name].update(voice=voice, wardrobe="")
        if kind == "props":
            state[kind][name]["owner"] = ""


def assign_beat_ids(shots):
    """Assign each shot a content-stable beat_id independent of positional shot index."""
    seen_explicit = set()
    counts = {}
    for shot in shots:
        explicit = shot.get("beat_id")
        if explicit:
            norm = tag(explicit)
            if norm in seen_explicit:
                raise ValueError(f"Duplicate explicit Beat ID: {explicit}")
            seen_explicit.add(norm)
            shot["beat_id"] = norm
            shot["beat_explicit"] = True
            continue
        place_slug = tag(shot["place"])[:16] if shot.get("place") else "scene"
        primary = (
            shot["lines"][0]["speaker"]
            if shot.get("lines")
            else (shot["visible"][0] if shot.get("visible") else shot.get("camera", "cut"))
        )
        who_slug = tag(primary)[:12]
        basis = {
            "place": shot.get("place", ""),
            "visible": shot.get("visible", []),
            "camera": shot.get("camera", ""),
            "lens": shot.get("lens", ""),
            "action": shot.get("action", ""),
            "props": sorted(shot.get("props", {}).items()),
            "lines": [(l["speaker"], l["text"], l["mode"]) for l in shot.get("lines", [])],
        }
        h = digest("beat-id-v1", basis)[:8]
        stem = f"{place_slug}-{who_slug}-{h}"
        occ = counts.get(stem, 0) + 1
        counts[stem] = occ
        candidate = stem if occ == 1 else f"{stem}-{occ}"
        while candidate in seen_explicit:
            occ += 1
            candidate = f"{stem}-{occ}"
        shot["beat_id"] = candidate


def _beat(state, directions, lines, previous, index, seconds=None, camera_note="", cue="none"):
    place = state["place"]
    if place not in state["places"]:
        raise ValueError("Start the scene with INT. or EXT. and a location")
    action = " ".join(directions)
    people = state["people"]
    speakers = [l["speaker"] for l in lines if l["mode"] == "onscreen"]
    hidden = {l["speaker"] for l in lines if l["mode"] != "onscreen"}
    visible = [who for who in names_in(action, people) if who not in hidden]
    requested, _, lens = camera_note.partition(",")
    requested = requested.strip().lower()
    if requested and requested not in ("medium", "close", "wide", "insert"):
        raise ValueError("Camera needs close, medium, wide or insert, followed by optional direction")
    if speakers and requested == "insert":
        raise ValueError("Mark dialogue over a detail insert with (off)")
    keep_shared = requested in ("wide", "medium") and bool(re.search(r"\\b(two[- ]shot|shared|both)\\b", lens, re.I))
    if speakers:
        if keep_shared and speakers[0] in visible and len(visible) >= 2:
            pass
        elif keep_shared and len(visible) >= 1 and speakers[0] not in visible:
            visible = [speakers[0], *visible]
        else:
            visible = [speakers[0]]
    elif requested == "insert":
        visible = []
    elif lines and not visible and not requested:
        candidates = [who for who in people if who not in hidden]
        visible = candidates[:1]
    referenced = prop_ids(action, state["props"]) or names_in(action, state["props"])
    action = without_ids(action)
    if speakers:
        camera = "close" if index % 3 != 1 else "medium"
    elif not visible:
        camera = "insert" if referenced else "wide"
    else:
        camera = "medium" if len(visible) > 1 or referenced else "close"
    if previous and previous["visible"] == visible and previous["camera"] == camera and camera == "close":
        camera = "medium"
    if requested:
        camera = requested
    view = state["places"][place].get("views", {}).get(visible[0]) if len(visible) == 1 else None
    action = action or ("Listens without speaking." if not speakers else "Maintains eye contact with the person opposite.")
    return {"place": place, "action": action, "opening": action, "visible": visible, "camera": camera,
            "wardrobe": {p: people[p]["wardrobe"] for p in visible},
            "props": {p: state["props"][p]["owner"] for p in referenced},
            "lines": lines, "seconds": seconds, "cue": cue, "lens": lens.strip(), "view": view}


def screenplay(text, prior=None, *, offset=0):
    state = deepcopy(prior) if prior else initial_state()
    scenes = []
    title = ""
    directions, lines = [], []
    seconds = None
    ending = ""
    beat_anchor = ""
    camera, cue = "", "none"

    def flush():
        nonlocal directions, lines, seconds, camera, cue, ending, beat_anchor
        if not directions and not lines:
            beat_anchor = ""
            return
        idx = offset + len(scenes)
        shot = _beat(state, directions, lines, scenes[-1] if scenes else None, idx, seconds, camera, cue)
        shot["id"] = f"shot{idx + 1:03}"
        if beat_anchor:
            shot["beat_id"] = beat_anchor
        if camera:
            shot["camera_lock"] = True
        if ending:
            shot["end_frame_note"] = ending
            ending = ""
        scenes.append(shot)
        directions, lines, seconds = [], [], None
        camera, cue, beat_anchor = "", "none", ""

    for number, raw in enumerate(text.splitlines(), 1):
        row = raw.strip()
        if not row:
            flush()
            continue
        if row.startswith("#"):
            tag_match = BEAT_TAG_RE.fullmatch(row.lstrip("#").strip())
            if tag_match:
                beat_anchor = tag_match[1]
            continue
        inline_beat = BEAT_TAG_RE.fullmatch(row)
        if inline_beat:
            beat_anchor = inline_beat[1]
            continue
        heading = re.fullmatch(r"(?:INT|EXT)\\.\\s+(.+)", row, re.I)
        if heading:
            flush()
            place = heading[1].strip()
            if place not in state["places"]:
                _declare(state, "places", place, place)
            state["place"] = place
            continue
        label, sep, value = row.partition(":")
        if not sep:
            directions.append(row)
            continue
        label, value = label.strip(), value.strip()
        if not value:
            raise ValueError(f"Line {number} is empty after {label}")
        if label.casefold() == "title":
            title = value
            continue
        if label.casefold() == "beat":
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", value):
                raise ValueError(f"Line {number} needs an alphanumeric Beat ID, got {value!r}")
            beat_anchor = value
            continue
        if label.casefold() == "hold":
            seconds = float(value)
            if not .75 <= seconds <= 12:
                raise ValueError(f"Line {number} needs a hold between 0.75 and 12 seconds")
            continue
        if label.casefold() == "end frame":
            ending = value
            continue
        if label.casefold() == "camera":
            camera = value
            continue
        if label.casefold() == "cue":
            cue = value.casefold()
            if cue not in ("none", "knock", "door", "footsteps", "rain", "wind", "static", "bell", "click", "typing"):
                raise ValueError(f"Line {number} has unknown sound cue {value}")
            continue
        declaration = re.fullmatch(r"(Cast|Wardrobe|Location|Prop|Holder|Voice|View|Pronounce)\\s+(.+)", label, re.I)
        if declaration:
            flush()
            kind, name = declaration[1].lower(), declaration[2].strip()
            if kind in ("prop", "holder"):
                name = name.removeprefix("@")
            if kind == "cast":
                person = re.fullmatch(r"(.+?)\\s*\\(([^()]+)\\)", name)
                if not person or not is_valid_voice_spec(person[2]):
                    raise ValueError(f"Line {number} needs Cast Name ({' or '.join(VOICES)} or provider:voice)")
                _declare(state, "people", person[1].strip(), value, person[2].strip())
            elif kind == "pronounce":
                state.setdefault("pronunciations", {})[name] = value
            elif kind == "view":
                if not state["place"] or name not in state["people"]:
                    raise ValueError(f"Line {number} needs a scene and an existing role for this view")
                state["places"][state["place"]].setdefault("views", {})[name] = value
            elif kind in ("wardrobe", "voice"):
                if name not in state["people"] or (kind == "voice" and not is_valid_voice_spec(value)):
                    raise ValueError(f"Unknown actor or voice at line {number}")
                state["people"][name][kind] = value
            elif kind == "holder":
                if name not in state["props"] or value not in {*state["people"], *state["places"]}:
                    raise ValueError(f"Unknown prop or holder at line {number}")
                state["props"][name]["owner"] = value
            else:
                _declare(state, "places" if kind == "location" else "props", name, value)
            continue
        speech = re.fullmatch(r"([^()]+?)(?:\\s*\\(([^()]+)\\))?", label)
        if not speech or speech[1] not in state["people"]:
            raise ValueError(f"Line {number} has an unknown speaker or field {label!r}")
        role = speech[1]
        if PROP_ID.search(value):
            raise ValueError(f"Line {number}: put @prop IDs in the action and write the spoken words in dialogue.")
        notes = [part.strip() for part in (speech[2] or "").split(",") if part.strip()]
        cut_before = None
        if "[cut]" in value:
            left, _, right = value.partition("[cut]")
            if ("[cut]" in right or not left.strip() or not right.strip()
                    or not left[-1].isspace() or not right[0].isspace()):
                raise ValueError(f"Line {number} needs one [cut] between spoken words")
            cut_before = right.strip()
            value = left.strip() + " " + cut_before
            notes.append("bridge")
        flags = {part.casefold() for part in notes}
        if {"slow", "quick"} <= flags or ("tight" in flags and flags & {"beat", "bridge"}):
            raise ValueError(f"Conflicting delivery directions at line {number}")
        mode = "radio" if "radio" in flags else "offscreen" if flags & {"off", "o.s.", "offscreen"} else "onscreen"
        if mode == "onscreen" and any(s["mode"] == "onscreen" and s["speaker"] != role for s in lines):
            flush()
        tone = ", ".join(part for part in notes if part.casefold() not in
                         {"off", "offscreen", "o.s.", "radio", "bridge", "beat", "tight"})
        lines.append({"speaker": role, "text": value, "mode": mode, "tone": tone,
                      "delivery": "tight" if "tight" in flags else "across_cut" if "bridge" in flags else "after_beat" if "beat" in flags else "early",
                      "voice": state["people"][role]["voice"]})
        if cut_before:
            lines[-1]["cut_before"] = cut_before
    flush()
    if not scenes:
        raise ValueError("The screenplay needs dialogue or action")
    for shot in scenes:
        for i, line in enumerate(shot["lines"], 1):
            line["id"] = f"{shot['id']}-l{i}"
    for i, shot in enumerate(scenes):
        for line in shot["lines"]:
            if line.get("cut_before") and (line is not shot["lines"][-1] or i + 1 == len(scenes)
                    or line["mode"] != "onscreen" or line["speaker"] in scenes[i + 1]["visible"]):
                raise ValueError(f"{line['id']} needs a following listener or insert for [cut]")
    return finalize(title or "Untitled", state, scenes)


def finalize(title, state, shots):
    assign_beat_ids(shots)
    aliases = state.get("pronunciations", {})
    words = "|".join(re.escape(w) for w in sorted(aliases, key=len, reverse=True))
    for shot in shots:
        for line in shot["lines"]:
            if aliases:
                spoken = re.sub(r"(?<!\\w)(?:" + words + r")(?!\\w)", lambda m: aliases[m.group()], line["text"])
                if spoken != line["text"]:
                    line["spoken_text"] = spoken
        if len(shot["visible"]) + len(shot["props"]) > 9:
            raise ValueError(f"{shot['id']} exceeds the nine image references available to H3")
    state["history"].append({"title": title, "end": shots[-1]["action"], "place": shots[-1]["place"],
                             "dialogue": [[s["speaker"], s["text"]] for shot in shots for s in shot["lines"]],
                             "last_words": next((line["text"] for shot in reversed(shots)
                                                 for line in reversed(shot["lines"])), "")})
    return {"title": title, "state": state, "shots": shots}


def held_objects(state, src, recent, marked=False):
    """Follow an unambiguous on-camera handoff without using spoken words as stage directions."""
    words = src.get("stage_direction") or src["opening"] + " " + src["action"]
    props = state["props"]
    named = prop_ids(words, props) if marked else names_in(words, props)
    handling = r"\\b(?:takes?|holds?|lifts?|grabs?|carries|clutches|offers?|slides?|picks? up|grips?|hands|gives|passes)\\b"
    pronoun = re.search(handling + r"\\s+(?:(?:up|out) )?it\\b", words, re.I)
    if not marked and not named and pronoun and recent:
        named = [recent]
    for prop in named:
        owner = src.get("props", {}).get(prop)
        target = r"it\\b" if pronoun and prop == recent and not marked else r"@?" + re.escape(prop) + r"(?!\\w)"
        for actor in src["visible"]:
            if re.search(r"(?<!\\w)" + re.escape(actor) + r"\\s+" + handling + r"(?:\\s+[\\w-]+){0,5}?\\s+" + target, words, re.I):
                owner = actor
                break
        if owner:
            props[prop]["owner"] = owner
    return {p: props[p]["owner"] for p in named}


def from_draft(plan, prior=None, *, offset=0):
    """Give ordinary prose from the local director the same production path."""
    state = deepcopy(prior) if prior else initial_state()
    for person in plan["people"]:
        name = person["name"]
        if name not in state["people"]:
            _declare(state, "people", name, person["appearance"], person["voice"])
            state["people"][name]["wardrobe"] = person.get("wardrobe", "")
    for place in plan["places"]:
        if place["name"] not in state["places"]:
            _declare(state, "places", place["name"], place["appearance"])
    recent = next(iter(state["props"])) if len(state["props"]) == 1 else None
    for prop in plan.get("props", []):
        _declare(state, "props", prop["name"], prop["appearance"])
    marked = any(PROP_ID.search(s.get("stage_direction", "")) for s in plan["shots"])
    shots = []
    for i, src in enumerate(plan["shots"], 1):
        key = f"shot{offset + i:03}"
        lines = []
        if src["line"]:
            lines.append({"id": key + "-l1", "speaker": src["speaker"], "mode": src["mode"], "text": src["line"],
                          "delivery": src["delivery"], "tone": "", "voice": state["people"][src["speaker"]]["voice"]})
        state["place"] = src["place"]
        shot = _beat(state, [without_ids(src["action"])], lines, None, i, src["seconds"])
        shot.update({k: src[k] for k in ("opening", "visible", "camera", "cue")})
        shot["opening"] = without_ids(shot["opening"])
        if src.get("stage_direction"):
            shot["stage_direction"] = without_ids(src["stage_direction"])
        shot["props"] = held_objects(state, src, recent, marked)
        if shot["props"]:
            recent = next(iter(shot["props"])) if len(shot["props"]) == 1 else None
            if marked:
                action = shot["stage_direction"]
                if lines:
                    speech = r"(?:says|asks|whispers|replies|answers)"
                    speaker = re.escape(src["speaker"])
                    action = re.sub(rf"\\s+(?:and\\s+)?(?:{speaker}\\s+)?{speech}\\s*[:,.]?$", "", action, flags=re.I)
                shot["opening"] = shot["action"] = action.rstrip(" ,")
        views = state["places"][src["place"]].get("views", {})
        shot["view"] = views.get(src["visible"][0]) if len(src["visible"]) == 1 else None
        shot.update(id=key, wardrobe={p: state["people"][p]["wardrobe"] for p in src["visible"]})
        shots.append(shot)
    return finalize(plan["title"], state, shots)
''', encoding="utf-8")

# 9. TakeFive/takefive/director.py
(BUILD / "TakeFive/takefive/director.py").write_text('''"""Turn a story into cast, locations, and a shot list with the bundled CPU/GPU language model."""
import json
import os
from pathlib import Path
import re
import subprocess
from itertools import combinations

from .script import ROOT, binary, digest, dump, file_stamp
from .production import staging
from .screenplay import PROP_ID, prop_ids


def record(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def items(item, minimum=0, maximum=8):
    return {"type": "array", "items": item, "minItems": minimum, "maxItems": maximum}


def choice(values):
    return {"type": "string", "enum": list(values)}


TEXT = {"type": "string"}
CAST_SCHEMA = record(title=TEXT, people=items(record(name=TEXT, appearance=TEXT, voice=choice(["Kristin", "Ryan"]))),
                     places=items(record(name=TEXT, appearance=TEXT), 1))
CAST_INSTRUCTION = (
    "You are casting and locating a live-action short film from the user's story. Return JSON. "
    "Use the names from the story. List each distinct person once in people. For each give one "
    "short concrete visual identity: age, face, hair and a specific outfit. Cast a consistent voice "
    "for each performance from the two available recordings: Kristin, a woman's voice, and Ryan, "
    "a man's voice. Follow the character description and any stated voice preference. In places list the physical filming locations. "
    "Give each a short name and a visual description with its layout, light and recurring props. "
    "Describe empty sets without people. Keep the story's actual setting, period and characters."
)
SHOTS_INSTRUCTION = (
    "Direct a live-action short from the supplied story, identities and sets. Make a chronological "
    "edit that tells the given ending. Each shot has one primary action. opening describes the "
    "physical state and composition at frame one; action describes the observable change during "
    "the take. Subjects entering or leaving move in a consistent screen direction. Track which "
    "people and props are still present after a cut. Keep every action in the story. Use inserts "
    "and wide views for physical actions and isolation on the actual speaker for a talking close-up. "
    "visible lists only the named people the camera can see. If the speaker is heard through a "
    "device choose radio; if heard out of frame choose offscreen. For a silent picture choose "
    "mode silent, speaker none, and no line. Pick a practical sound cue only when the story calls "
    "for it. Short replies or quick reactions use 3 seconds; most shots are 5 seconds; use 8 or "
    "rarely 10 for longer action. delivery early is normal, after_beat allows a reaction, "
    "across_cut lets a line finish over the next shot. Use separate camera setups for successive "
    "perspectives. Never add subtitles or titles."
)


def clean(value):
    return " ".join(value.split()).strip()


def ask(system, user, schema, seed, directory, tokens, check, *, ngl=None):
    model = Path(os.environ.get("TAKEFIVE_MODEL", ROOT / "runtime" / "planner.gguf"))
    exe = binary("llama-completion")
    gpu_layers = str(os.environ.get("TAKEFIVE_PLANNER_NGL", "0" if ngl is None else ngl))
    key = digest("director-v1", system, user, schema, seed, file_stamp(model), file_stamp(exe))
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / (key + ".json")
    if target.exists():
        answer = json.loads(target.read_text(encoding="utf-8"))
        check(answer)
        return answer
    message = user
    with staging(directory) as scratch:
        dump(scratch / "schema.json", schema)
        for attempt in range(3):
            prompt = f"<|im_start|>system\\n{system}<|im_end|>\\n<|im_start|>user\\n{message}<|im_end|>\\n<|im_start|>assistant\\n"
            (scratch / "prompt.txt").write_text(prompt, encoding="utf-8")
            result = subprocess.run([exe, "-m", str(model), "-ngl", gpu_layers, "-t", "6", "-c", "8192", "-n", str(tokens),
                                     "--temp", "0", "--seed", str(seed), "-no-cnv", "--no-display-prompt", "--no-warmup",
                                     "-jf", str(scratch / "schema.json"), "-f", str(scratch / "prompt.txt")],
                                    capture_output=True, timeout=900)
            if result.returncode:
                raise RuntimeError("Local director failed: " + result.stderr.decode(errors="replace")[-1200:])
            raw = result.stdout.decode("utf-8", errors="replace")
            try:
                answer, _ = json.JSONDecoder().raw_decode(raw[raw.index("{"):])
                check(answer)
            except (ValueError, KeyError, TypeError) as error:
                if attempt == 2:
                    raise ValueError(f"Local director could not compile the story after three attempts: {error}") from error
                print(f"Local director retry {attempt + 2}: {error}", flush=True)
                message = f"{user}\\n\\nCorrect this issue in the previous draft: {error}. Return a complete new JSON object."
                continue
            staged = scratch / "answer.json"
            dump(staged, answer)
            os.replace(staged, target)
            return answer


def check_cast(plan):
    if not clean(plan["title"]) or not plan["places"]:
        raise ValueError("The film needs a title and a location")
    for group in ("people", "places"):
        names = [clean(a["name"]).casefold() for a in plan[group]]
        if len(names) != len(set(names)) or "none" in names or any(not n for n in names):
            raise ValueError(f"Use distinct names in {group}")
        if any(not clean(a["appearance"]) for a in plan[group]):
            raise ValueError(f"A visual description is missing in {group}")


def dialogue_slots(story, matches, count):
    """Keep dialogue verbatim, in reading order, near its relative position in the brief."""
    positions = [(m.start() + m.end()) / (2 * len(story)) for m in matches]
    placements = min(combinations(range(count), len(matches)),
                     key=lambda slots: sum(((slot + .5) / count - pos) ** 2 for slot, pos in zip(slots, positions)))
    return dict(zip(placements, matches))


def delivery_modes(context):
    """Reserve receiver audio and offscreen voices for speech with those cues in the brief."""
    clauses = re.split(r"(?<=[.!?])\\s+", context.strip())
    current = clauses[-1].lower()
    if re.search(r"\\b(it|the voice|the recording|the message)\\s+(says|repeats|continues|warns|plays)", current):
        current = " ".join(clauses[-2:]).lower()
    if re.search(r"\\b(into|to)\\s+(?:a |the |her |his |their )?(?:microphone|mic|radio|transmitter|handset)\\b", current):
        return ["onscreen"]
    device = r"(?:radio|recording|intercom|loudspeaker|earpiece|speakerphone|voicemail|receiver|telephone|phone|public address)"
    if re.search(r"\\b(?:from|over|through|on) (?:an? |the |her |his |their )?" + device + r"\\b", current):
        return ["radio"]
    if re.search(r"\\b" + device + r"\\b", current):
        return ["radio", "onscreen"]
    if re.search(r"off.?screen|out of (?:frame|view|sight)|voice.?over|unseen|from (?:outside|behind|another room)|narrat", current):
        return ["offscreen", "onscreen"]
    return ["onscreen"]


def camera_choices(context):
    cues = re.findall(r"\\b(close[- ]?up|medium(?: tracking)? shot|wide(?: tracking)? shot|insert shot)\\b", context.lower())
    if not cues:
        return ["wide", "medium", "close", "insert"]
    name = cues[-1]
    return ["close" if name.startswith("close") else name.split()[0]]


def hand_props(story, shots, continuity, seed, cache):
    """Ask about hand props only when the page calls for handling something."""
    action = re.sub(r'["“][^"“”]+["”]', "", story)
    if not re.search(r"\\b(?:holds?|holding|carries|carrying|grips?|picks? up|hands|gives|passes|"
                     r"reaches for|lifts|offers|reveals|slides|clutches|takes|shows|drops)\\b", action, re.I):
        return []
    known = (continuity or {}).get("props", {})
    beats = {f"shot{i:02}": dict(place=s["place"], visible=s["visible"],
             action=s.get("stage_direction") or s["opening"] + " " + s["action"]) for i, s in enumerate(shots, 1)}
    owners = sorted({name for s in shots for name in [s["place"], *s["visible"]]})
    schema = record(props=items(record(name=TEXT, appearance=TEXT,
                     appearances=items(record(shot=choice(beats), holder=choice(owners)), 1, len(beats))), maximum=4))
    brief = json.dumps(dict(script=action, shots=beats, existing=known), ensure_ascii=False)
    instruction = ("Track physical hand props across film cuts. List only portable objects visibly handled by a "
                   "character. Exclude clothing, body parts, gestures, furniture and scenery. If none, return an "
                   "empty props list. Use the bare noun in name. A red ticket is named ticket. "
                   "Use only the object's visible details from the script for appearance. "
                   "Use one entry per object. List every shot where it is named in the action. For holder use the "
                   "person holding it in that shot, or the location when set down. Return JSON.")
    def check(answer):
        for item in answer["props"]:
            if not clean(item["name"]) or not clean(item["appearance"]):
                raise ValueError("Give each object a name and a visual description")
    answer = ask(instruction, brief, schema, seed, cache, 1050, check)
    props = {}
    proposed = [clean(p["name"]).casefold() for p in answer["props"]]
    for entry in answer["props"]:
        noun = clean(entry["name"]).casefold()
        if not re.fullmatch(r"[a-z][a-z0-9 -]{0,54}", noun):
            continue
        pattern = r"(?<!\\w)" + re.escape(noun) + r"(?!\\w)"
        if not re.search(pattern, action, re.I) or noun in {v.casefold() for v in owners}:
            continue
        head = noun.split()[-1]
        same_kind = [p for p in known if p.casefold().split()[-1] == head]
        compatible = not same_kind or (len(same_kind) == 1 and (noun == head or same_kind[0].casefold() in (head, noun)))
        if compatible and sum(n.split()[-1] == head for n in proposed) == 1:
            name = same_kind[0] if same_kind else head
            pattern = r"(?<!\\w)" + re.escape(head) + r"(?!\\w)"
        else:
            name = next((p for p in known if p.casefold() == noun), noun)
        appearance = clean(entry["appearance"])
        if not re.search(pattern, appearance, re.I):
            appearance = noun + " " + appearance
        if name in known:
            appearance = known[name]["appearance"]
        for item in entry["appearances"]:
            key = item["shot"]
            if not re.search(pattern, beats[key]["action"], re.I):
                continue
            props[name] = {"name": name, "appearance": appearance}
            shots[int(key[4:]) - 1].setdefault("props", {})[name] = item["holder"]
    return list(props.values())


def reverse_views(plan, seed, cache, *, use_planner):
    """Give partners in a dialogue distinct, persistent lines of sight."""
    groups = {}
    for shot in plan["shots"]:
        if len(shot["visible"]) == 1 and shot["camera"] in ("close", "medium"):
            groups.setdefault(shot["place"], {}).setdefault(shot["visible"][0], []).append(shot)
    for place, roles in groups.items():
        room = plan["state"]["places"][place]
        views = room.get("views", {})
        saved = room.get("countershots", {})
        base = next((role for role in roles if role not in views and role not in saved), None)
        for role, shots in roles.items():
            if role == base or role in views or any(shot.get("view") for shot in shots):
                continue
            if role in saved:
                for shot in shots:
                    shot.update(view=saved[role]["view"], countershot=saved[role]["designed"])
                continue
            first = roles[base][0]
            outside = re.search(r"\\b(street|exterior|outdoor|garden|beach|park|forest|field|road)\\b", place, re.I)
            angle = ("From the other side of the path, the near landscape in soft focus." if outside else
                     "Eye-level close view of the opposite wall, practical lighting and architectural details in soft focus.")
            if use_planner and not outside:
                instruction = ("You are a production designer for a TV drama. Design a close, eye-level reverse angle "
                               "for a conversation in this location. The camera points directly at the wall BEHIND "
                               "the second actor. For wall give a specific wall material and color. For landmark "
                               "invent one practical fixture, decoration or piece of furniture on that wall that "
                               "fits this actor's work or the setting. It must be absent from the first view. "
                               "For lighting match the light sources in the original scene. Keep each field under "
                               "twelve words. Do not describe people, windows onto the original view, floors, "
                               "ceilings or distances.")
                brief = json.dumps(dict(place=place, establishing=room["appearance"],
                                   first=first["opening"].split(". ")[0].rstrip(".") + ".",
                                   reverse=shots[0]["opening"]), ensure_ascii=False)
                def check(answer):
                    if not all(clean(answer[k]) for k in ("wall", "landmark", "lighting")):
                        raise ValueError("Give the reverse angle a wall, landmark and light.")
                details = ask(instruction, brief, record(wall=TEXT, landmark=TEXT, lighting=TEXT), seed, cache, 190, check)
                angle = (f"Eye-level close view of the opposite wall. {details['wall'].rstrip('.')}. "
                         f"{details['landmark'].rstrip('.')}. {details['lighting'].rstrip('.')}.")
            view = "Reverse angle. " + angle
            designed = use_planner and not outside
            room.setdefault("countershots", {})[role] = {"view": view, "designed": designed}
            for shot in shots:
                shot.update(view=view, countershot=designed)


def draft(story, count, seed, cache, *, continuity=None, performers=None):
    if not story.strip():
        raise ValueError("The story is empty.")
    matches = list(re.finditer(r'["“]([^"“”]+)["”]', story))
    paragraphs = re.split(r"\\n[ \\t]*\\n", story.strip())
    beats = []
    marked = continuity is not None and PROP_ID.search(story)
    if marked:
        prop_ids(story, continuity.get("props", {}))
        if any(PROP_ID.search(m[1]) for m in matches):
            raise ValueError("Put @prop IDs in actions and write spoken words inside the quotes.")
        if len(paragraphs) > 1 and not re.search(r'["“@]', paragraphs[0]):
            paragraphs = paragraphs[1:]
        turns = [len(re.findall(r'["“][^"“”]+["”]', p)) for p in paragraphs]
        if max(turns) > 1 or sum(turns) != len(matches):
            raise ValueError("With @prop IDs, separate speaking turns with a blank line.")
        if count not in (None, len(paragraphs)):
            raise ValueError("With @prop IDs, use one paragraph per shot or omit --shots.")
        beats = [clean(re.sub(r'["“][^"“”]+["”]', "", p)) for p in paragraphs]
        count = len(beats)
    elif (continuity is not None and len(matches) > 1 and count in (None, len(matches))
            and len(paragraphs) in (len(matches), len(matches) + 1)
            and all(len(re.findall(r'["“][^"“”]+["”]', p)) == 1 for p in paragraphs[-len(matches):])):
        beats = [clean(re.sub(r'["“][^"“”]+["”]', "", p)) for p in paragraphs[-len(matches):]]
        count = len(beats)
    count = count if count is not None else min(16, max(5, len(matches) + 1))
    if not beats and max(len(matches), count) > 16:
        raise ValueError("For more than 16 shots use a vertical episode with one quoted turn per paragraph or a screenplay.")
    if count < 1 or len(matches) > count:
        raise ValueError("Choose at least one shot per quoted speaking turn.")
    def check_people(answer):
        check_cast(answer)
        missing = set(performers or {}) - {p["name"] for p in answer["people"]}
        if missing:
            raise ValueError("Use the requested cast names: " + ", ".join(sorted(missing)))
        if matches and not answer["people"]:
            raise ValueError("The quoted dialogue requires at least one speaking character or narrator")
    instruction, brief, schema = CAST_INSTRUCTION, story, CAST_SCHEMA
    if continuity is not None:
        schema = {**CAST_SCHEMA, "properties": {**CAST_SCHEMA["properties"],
                  "people": items(record(name=TEXT, appearance=TEXT, wardrobe=TEXT, voice=choice(["Kristin", "Ryan"])))}}
        instruction = instruction.replace("hair and a specific outfit.", "and hair. Put clothing only in wardrobe.")
        instruction += " Use exact existing cast and location names for returning characters and sets."
        if marked:
            instruction += " Words beginning with @ identify objects in continuity.props. Never cast them as people."
        brief = json.dumps({"continuity": continuity, "new_story": story}, ensure_ascii=False)
    cast = ask(instruction, brief, schema, seed, cache, 1400, check_people)
    if continuity:
        for group in ("people", "places"):
            for item in cast[group]:
                known = continuity[group].get(item["name"])
                if known:
                    item.update({k: known[k] for k in ("appearance", "voice", "wardrobe") if k in known})
    for person in cast["people"]:
        person.update((performers or {}).get(person["name"], {}))
    names = [p["name"] for p in cast["people"]]
    places = [p["name"] for p in cast["places"]]
    slots = (dict(zip([i for i, n in enumerate(turns) if n], matches, strict=True)) if marked
             else dialogue_slots(story, matches, count))
    fixed_lines = bool(matches or marked)
    keys = [f"shot{i:02}" for i in range(1, count + 1)]
    fields, assigned = {}, {}
    quote_context = {m.start(): story[matches[j - 1].end() if j else 0:m.start()] for j, m in enumerate(matches)}
    for i, key in enumerate(keys):
        if fixed_lines:
            speaking = i in slots
            modes = delivery_modes(quote_context[slots[i].start()]) if speaking else ["silent"]
            speakers = names if speaking else ["none"]
            assigned[key] = clean(slots[i].group(1)) if speaking else ""
        else:
            modes = ["silent", "onscreen", "offscreen", "radio"] if names else ["silent"]
            speakers = ["none", *names]
        context = quote_context[slots[i].start()] if i in slots else story if count == 1 else ""
        if beats:
            context = beats[i]
            named = [who for who in names if re.search(r"\\b" + re.escape(who) + r"\\s+(?:says|asks|whispers|replies|answers)\\b", context, re.I)]
            if len(named) == 1 and i in slots:
                speakers = named
        fields[key] = record(place=choice(places), visible=items(choice(names), maximum=len(names)) if names else
                             {"type": "array", "items": TEXT, "maxItems": 0}, camera=choice(camera_choices(context)),
                             opening=TEXT, action=TEXT, speaker=choice(speakers), mode=choice(modes),
                             **({} if fixed_lines else {"line": TEXT}),
                             delivery=choice(["early", "after_beat", "across_cut"]),
                             cue=choice(["bell"] if beats and re.search(r"\\bbell\\b", context, re.I) else
                                        ["none", "knock", "footsteps", "door", "wind", "rain", "bell", "click", "static"]),
                             seconds={"type": "integer", "enum": [3, 5, 8, 10]})
    instruction = SHOTS_INSTRUCTION + (" timed_lines fixes the dialogue for each shot. Locate each line "
                  "in the story to identify its speaker, action and source. Empty slots show intervening action."
                  if fixed_lines else " Supply a line only if the brief calls for speech. Respect silent action.")
    request = {"story": story, "cast_and_locations": cast, "shot_order": keys, "timed_lines": assigned}
    if continuity is not None:
        instruction += (" Use the assigned cast exactly. In opening and action refer to performers by name. "
                        "Describe framing and physical movement only. The cast supplies their features and clothing. "
                        "Keep the words of dialogue out of action and opening.")
    if beats:
        instruction += (" Each numbered beat is a single shot. Its action happens during its own dialogue. "
                        "Start on the named speaker in that beat. Keep the speaker visible from the first frame.")
        request["beats"] = dict(zip(keys, beats, strict=True))
        if marked:
            instruction += (" Object IDs beginning with @ belong to the named beat. Stage the referenced prop "
                            "as described in props. A beat without words is silent. For an insert keep faces out.")
    if continuity:
        request = {"previous": continuity["history"][-2:], "props": continuity["props"], **request}
    def check(answer, batch):
        for key in batch:
            s = answer[key]
            if not clean(s["opening"]) or not clean(s["action"]):
                raise ValueError(f"{key} needs a visible opening and action")
            if s.get("line") and (s["speaker"] not in names or s["mode"] == "silent"):
                raise ValueError(f"{key} has a line. Assign its speaker and an audible mode")
    shots = {}
    size = count if count <= 16 else 10
    if size < count:
        paragraphs = re.split(r"\\n[ \\t]*\\n", story.strip())
        intro, action = paragraphs[:-count], paragraphs[-count:]
    for start in range(0, count, size):
        batch = keys[start:start + size]
        payload = request
        if size < count:
            payload = dict(request, shot_order=batch,
                           story="\\n\\n".join(intro + action[start:start + size]),
                           beats={k: request["beats"][k] for k in batch},
                           timed_lines={k: assigned[k] for k in batch})
            if start:
                payload["preceding_shot"] = {**shots[keys[start - 1]], "line": assigned[keys[start - 1]]}
            print(f"Directing shots {start + 1} to {start + len(batch)} of {count}.", flush=True)
        schema = record(**{key: fields[key] for key in batch})
        shots.update(ask(instruction, json.dumps(payload, ensure_ascii=False), schema, seed, cache,
                         min(6250, 350 * len(batch) + 280), lambda answer, keys=batch: check(answer, keys)))
    result = []
    for index, key in enumerate(keys):
        s = dict(shots[key])
        s["line"] = assigned[key] if fixed_lines else clean(s["line"])
        if not s["line"]:
            s.update(mode="silent", speaker="none")
        else:
            if not matches and s["mode"] == "radio" and "radio" not in delivery_modes(s["opening"] + " " + s["action"]):
                s["mode"] = "onscreen" if s["speaker"] in s["visible"] else "offscreen"
            if s["mode"] == "onscreen":
                s["visible"] = [s["speaker"]]
                if any(name != s["speaker"] and re.search(r"\\b" + re.escape(name) + r"\\b", s["opening"], re.I) for name in names):
                    s["opening"] = f"{s['speaker']} faces the unseen listener in {s['place']}."
        if beats:
            s["stage_direction"] = beats[index].rstrip(", ")
            if marked and s["camera"] == "insert" and not s["line"]:
                s["visible"] = []
            for field in (("opening", "action") if s["line"] else ()):
                stripped = re.sub(r"""[‘'"“]?\\s*""" + re.escape(s["line"]) + r"""\\s*['’"”]?""", "", s[field], flags=re.I)
                s[field] = stripped.rstrip(" ,:") or f"{s['speaker']} speaks."
            if s["cue"] == "bell" and not re.search(r"\\bbell\\b", beats[index], re.I):
                s["cue"] = "none"
        s["visible"] = list(dict.fromkeys(s["visible"]))
        result.append(s)
    if continuity is not None and not marked:
        cast["props"] = hand_props(story, result, continuity, seed, cache)
    return {**cast, "shots": result}
''', encoding="utf-8")

# 10. TakeFive/takefive/scene_director.py
(BUILD / "TakeFive/takefive/scene_director.py").write_text('''"""Compile constrained scene decisions into existing screenplay shots."""
from pathlib import Path
import json
import re
from .director import record, choice, TEXT
from .script import digest, WORK

SKILL = Path(__file__).with_name("scene-direction.md")
PERFORM = {
    "still": "Hold eye contact and breathe quietly.",
    "listen": "Listen, tilt the head slightly, then settle.",
    "lean": "Shift weight toward the other person, shoulders following.",
    "release": "Lower the hand from the collar and let the shoulders fall.",
    "down": "Drop the gaze briefly, then meet the other person's eyes.",
}
VIEWS = {"angled": "medium", "shoulder": "medium", "tight": "close", "pair": "medium"}
LENS = {"wide": "35", "insert": "41", "medium": "42", "close": "52"}
PACING = {"natural": "early", "brisk": "tight", "bridge": "across_cut", "hold": "after_beat"}


def active_scene_casts(plan):
    """Scope active cast to each contiguous scene block rather than global series history.

    When a series accumulates 3+ roles across episodes in state['people'], a two-person
    conversation in a room still gets len(active_cast) == 2 so shoulder and pair coverage
    work properly. For 2-role scripts, returns the exact global cast list.
    """
    all_people = list(plan["state"]["people"])
    shots = plan["shots"]
    if len(all_people) <= 2 or not shots:
        return [all_people for _ in shots]
    blocks = []
    start = 0
    for i in range(1, len(shots) + 1):
        if i == len(shots) or shots[i]["place"] != shots[start]["place"]:
            participants = set()
            for s in shots[start:i]:
                participants.update(s["visible"])
                for line in s["lines"]:
                    if line["mode"] in ("onscreen", "offscreen") and line["speaker"] in all_people:
                        participants.add(line["speaker"])
            ordered = [p for p in all_people if p in participants]
            if not ordered:
                ordered = all_people[:2]
            blocks.extend([ordered] * (i - start))
            start = i
    return blocks


def specification(plan):
    shots = plan["shots"]
    all_cast = list(plan["state"]["people"])
    per_shot_cast = active_scene_casts(plan)
    distinct_blocks = sum(1 for i in range(len(shots)) if i == 0 or shots[i]["place"] != shots[i - 1]["place"])
    fields, beats, local = {}, [], {}
    for i, s in enumerate(shots):
        key = s["id"]
        scene_cast = per_shot_cast[i]
        lines = s["lines"]
        solo = len(s["visible"]) == 1
        pair = len(scene_cast) == 2
        spoken = any(l["mode"] == "onscreen" for l in lines)
        fixed = s.get("camera_lock") or s["camera"] == "insert" or s.get("lens")
        coverage = ["written"]
        if solo and not fixed:
            coverage = ["angled", "tight"]
            if pair and not s["props"] and spoken:
                coverage += ["shoulder"]
        if not fixed and len(s["visible"]) == 2 and pair and not spoken:
            coverage = ["pair"]
        responses = ["still"]
        if solo and not s["props"] and s["cue"] != "typing":
            responses += ["listen", "lean", "down"]
            if re.search(r"bow tie|collar", s["action"], re.I):
                responses.append("release")
        pacing = ["written"]
        if spoken and lines[-1]["delivery"] == "early":
            pacing = ["natural", "brisk", "hold"]
            # Scope existing across_cut check to current contiguous location block
            block_shots = [b for b in shots if b["place"] == s["place"]] if distinct_blocks > 1 else shots
            if (not any(l["delivery"] == "across_cut" for b in block_shots for l in b["lines"])
                    and i + 1 < len(shots) and shots[i + 1]["place"] == s["place"]
                    and shots[i + 1]["visible"] and lines[-1]["speaker"] not in shots[i + 1]["visible"]):
                pacing.append("bridge")
        endings = ["written"] if s.get("end_frame_note") else ["free", "pose"]
        if "release" in responses and not fixed:
            coverage = [v for v in coverage if v != "tight"]
            responses = ["release"]
        fields[key] = record(coverage=choice(coverage), response=choice(responses),
                             cue=choice(["before", "speech", "after"]), pacing=choice(pacing),
                             end=choice(endings), ending=TEXT, reason=TEXT)
        beat = {k: s.get(k) for k in ("id", "place", "visible", "action", "props", "camera", "lens", "cue", "end_frame_note")}
        beat["wardrobe"] = s["wardrobe"]
        beat["duration"] = s.get("seconds")
        beat["lines"] = [{k: l[k] for k in ("id", "speaker", "text", "mode", "delivery", "tone")} for l in lines]
        beats.append(beat)
        returning = any(b["visible"] == s["visible"] and b["place"] == s["place"] for b in beats[:-1])
        automatic = ("tight" if returning and "tight" in coverage else
                     "shoulder" if "shoulder" in coverage and i % 2 else coverage[0])
        local[key] = dict(coverage=automatic,
                          response="release" if "release" in responses else "still", cue="speech",
                          pacing=pacing[0], end=endings[0], ending=s["action"][:300],
                          reason="Hold the written action and preserve screen direction.")
    if not any(r["coverage"] == "shoulder" for r in local.values()):
        for k, spec in fields.items():
            if "shoulder" in spec["properties"]["coverage"]["enum"]:
                local[k]["coverage"] = "shoulder"
                break
    # Keep top-level cast list intact for v1 signature compatibility on 2-actor scripts
    active_union = list(dict.fromkeys(p for group in per_shot_cast for p in group))
    cast_field = all_cast if len(all_cast) <= 2 else active_union
    scene = dict(cast=cast_field, places=plan["state"]["places"], beats=beats)
    return scene, record(**fields), local


def review(answer, schema, *, max_bridges=1):
    from steering.openrouter_client import check_shape
    check_shape(answer, schema)
    ordered_keys = list(schema["properties"])
    for idx, name in enumerate(ordered_keys):
        r = answer[name]
        if len(r["reason"].split()) < 3 or (r["end"] == "pose" and len(r["ending"].split()) < 3) or any(len(r[k]) > 420 for k in ("reason", "ending")):
            raise ValueError(f"{name} needs concise motivation and end pose")
        if idx > 0 and r["pacing"] == "bridge" and answer[ordered_keys[idx - 1]]["pacing"] == "bridge":
            raise ValueError("Cannot bridge two consecutive shots back-to-back")
    available = sum("shoulder" in spec["properties"]["coverage"]["enum"] for spec in schema["properties"].values())
    if available >= 3 and not any(r["coverage"] == "shoulder" for r in answer.values()):
        raise ValueError("Include an over-the-shoulder angle for one exchange")
    if sum(r["pacing"] == "bridge" for r in answer.values()) > max_bridges:
        raise ValueError(f"Use at most {max_bridges} dialogue bridge(s)")


def beat_dependencies(plan, scene, schema):
    """Return positional v1 dependencies (exact match with saved 01-direction.json)."""
    state = plan["state"]
    per_shot_cast = active_scene_casts(plan)
    keys, marks = {}, {}
    for i, (beat, shot) in enumerate(zip(scene["beats"], plan["shots"], strict=True)):
        key = beat["id"]
        roles = list(beat["visible"])
        if "shoulder" in schema["properties"][key]["properties"]["coverage"]["enum"]:
            roles = scene["cast"] if len(state["people"]) <= 2 else per_shot_cast[i]
        cast = {n: state["people"][n]["appearance"] for n in roles}
        carried = {n: marks.get((beat["place"], n)) for n in roles}
        props = {n: state["props"][n]["appearance"] for n in beat["props"]}
        adjacent = [b for b in scene["beats"][max(0, i - 1):i + 2] if b["place"] == beat["place"]]
        keys[key] = digest(beat, schema["properties"][key], scene["places"][beat["place"]],
                           adjacent, cast, carried, props, shot["lines"])
        for n in beat["visible"]:
            marks[beat["place"], n] = digest(beat["action"], beat["wardrobe"], beat["props"],
                                             beat["end_frame_note"], beat["lens"])
    return keys


def stable_beat_dependencies(plan, scene, schema):
    """Position-independent dependencies keyed by beat_id so inserted beats preserve downstream choices."""
    state = plan["state"]
    per_shot_cast = active_scene_casts(plan)
    stripped_beats = []
    for beat, shot in zip(scene["beats"], plan["shots"], strict=True):
        clean_lines = [{k: v for k, v in l.items() if k != "id"} for l in beat["lines"]]
        stripped_beats.append({**{k: v for k, v in beat.items() if k != "id"}, "lines": clean_lines, "beat_id": shot.get("beat_id", beat["id"])})
    keys, marks = {}, {}
    for i, (clean_beat, shot) in enumerate(zip(stripped_beats, plan["shots"], strict=True)):
        pos_key = shot["id"]
        b_id = shot.get("beat_id", pos_key)
        roles = list(clean_beat["visible"])
        if "shoulder" in schema["properties"][pos_key]["properties"]["coverage"]["enum"]:
            roles = per_shot_cast[i]
        cast = {n: state["people"][n]["appearance"] for n in roles}
        carried = {n: marks.get((clean_beat["place"], n)) for n in roles}
        props = {n: state["props"][n]["appearance"] for n in clean_beat["props"]}
        adjacent = [b for b in stripped_beats[max(0, i - 1):i + 2] if b["place"] == clean_beat["place"]]
        clean_shot_lines = [{k: v for k, v in l.items() if k != "id"} for l in shot["lines"]]
        keys[b_id] = digest("beat-dep-v2", clean_beat, schema["properties"][pos_key], scene["places"][clean_beat["place"]],
                            adjacent, cast, carried, props, clean_shot_lines)
        for n in clean_beat["visible"]:
            marks[clean_beat["place"], n] = digest(clean_beat["action"], clean_beat["wardrobe"], clean_beat["props"],
                                                   clean_beat["end_frame_note"], clean_beat["lens"])
    return keys


def revise_saved(saved, keys, schema, local, *, shots=None, beat_keys=None):
    prior = saved.get("dependencies")
    prior_beats = saved.get("beat_dependencies", {})
    prior_beat_decisions = saved.get("beat_decisions", {})
    if not prior and not prior_beats:
        raise ValueError("Replay the original script once to save per-shot dependencies")
    answer = {}
    kept = set()
    shot_by_id = {s["id"]: s for s in (shots or [])}
    for k in keys:
        b_id = shot_by_id.get(k, {}).get("beat_id")
        if b_id and beat_keys and prior_beats.get(b_id) == beat_keys.get(b_id) and b_id in prior_beat_decisions:
            answer[k] = prior_beat_decisions[b_id]
            kept.add(k)
        elif prior and prior.get(k) == keys[k] and k in saved["decisions"]:
            answer[k] = saved["decisions"][k]
            kept.add(k)
        else:
            answer[k] = local[k]
    eligible = [k for k in keys if "shoulder" in schema["properties"][k]["properties"]["coverage"]["enum"]]
    if len(eligible) >= 3 and not any(r["coverage"] == "shoulder" for r in answer.values()):
        target = next((k for k in eligible if k not in kept), None)
        if target:
            answer[target]["coverage"] = "shoulder"
    return answer, [k for k in keys if k not in kept]


def direct(plan, args):
    scene, schema, local = specification(plan)
    per_shot_cast = active_scene_casts(plan)
    max_bridges = max(1, sum(1 for i in range(len(plan["shots"])) if i == 0 or plan["shots"][i]["place"] != plan["shots"][i - 1]["place"]))
    skill = SKILL.read_text(encoding="utf8")
    signature = digest(scene, schema)
    keys = beat_dependencies(plan, scene, schema)
    b_keys = stable_beat_dependencies(plan, scene, schema)
    revised = []
    model, receipt = "local", None
    if getattr(args, "reuse_unchanged", False) and not args.reuse_direction:
        raise ValueError("--reuse-unchanged requires --reuse-direction")
    if args.reuse_direction:
        saved = json.loads(args.reuse_direction.read_text(encoding="utf8"))["scene_direction"]
        if getattr(args, "reuse_unchanged", False):
            answer, revised = revise_saved(saved, keys, schema, local, shots=plan["shots"], beat_keys=b_keys)
            print("Local revision of", ", ".join(revised) or "no shots", flush=True)
        else:
            if saved["input"] != signature or saved.get("dependencies", keys) != keys:
                raise ValueError("Scene changed. Use --reuse-unchanged or replan.")
            answer = saved["decisions"]
        model = "saved"
    elif args.director_model:
        from steering.openrouter_client import CloudPlanner, OpenRouter
        model = args.director_model
        director = CloudPlanner(OpenRouter(args.director_key_file), model)
        text = json.dumps(scene, ensure_ascii=False)
        for attempt in range(2):
            try:
                answer = director.ask(skill, text, schema, args.seed, WORK / "camera-notes", max(2048, len(scene["beats"]) * 240),
                                      lambda data: review(data, schema, max_bridges=max_bridges), budget=args.director_budget)
                break
            except ValueError as exc:
                if attempt or "incomplete or invalid plan" not in str(exc):
                    raise
                text += "\\nCorrect this validation failure: " + str(exc)[:250]
        receipt = director.receipts[-1]
        print("Direction receipt", receipt["id"], receipt["usage"].get("cost"), flush=True)
    else:
        answer = local
    review(answer, schema, max_bridges=max_bridges)
    beat_decisions = {s.get("beat_id", s["id"]): answer[s["id"]] for s in plan["shots"]}
    plan["scene_direction"] = dict(
        version=1,
        skill=digest(skill),
        input=signature,
        model=model,
        decisions=answer,
        beat_decisions=beat_decisions,
        receipt=receipt,
        dependencies=keys,
        beat_dependencies=b_keys,
        revised=revised,
    )
    notes = {}
    for idx, s in enumerate(plan["shots"]):
        key = s["id"]
        row = answer[key]
        view = row["coverage"]
        focus = next(iter(s["visible"]), None)
        scene_cast = per_shot_cast[idx]
        if view != "written":
            s["camera"] = VIEWS[view]
            s["coverage"] = view
            if len(scene_cast) == 2 and focus in scene_cast:
                s["partner"] = next(n for n in scene_cast if n != focus)
            elif len(scene["cast"]) == 2 and focus in scene["cast"]:
                s["partner"] = next(n for n in scene["cast"] if n != focus)
            if view == "pair":
                s["view"] = None
            s["countershot"] = False
        if row["pacing"] != "written":
            for line in s["lines"]:
                if line["delivery"] == "early":
                    line["delivery"] = PACING[row["pacing"]] if line is s["lines"][-1] else "tight"
        if view == "shoulder" and s.get("partner"):
            person = plan["state"]["people"][s["partner"]]
            s["foreground"] = person["wardrobe"] or person["appearance"]
        if (row["end"] == "free" or (row["end"] == "pose" and
                any(line["delivery"] == "across_cut" for line in s["lines"]))):
            s["end_frame_note"] = "free"
        if focus and len(s["visible"]) == 1 and row["response"] != "still":
            s["performance"] = dict(response=row["response"], cue=row["cue"])
            if row["response"] == "release":
                s["opening"] = f"{focus} has one hand at the collar."
        notes[key] = dict(lens=LENS[s["camera"]], ending=row["ending"])
    return notes


def shot_list(plan):
    lines = ["# Scene direction", ""]
    if revised := plan["scene_direction"].get("revised"):
        lines.extend(["Replanned locally after script changes — " + ", ".join(revised), ""])
    for s in plan["shots"]:
        r = plan["scene_direction"]["decisions"][s["id"]]
        ids = ", ".join(l["id"] for l in s["lines"]) or "silent"
        end = "free" if s.get("end_frame_note", "").lower() == "free" else r["end"]
        b_label = f" [{s['beat_id']}]" if s.get("beat_explicit") else ""
        lines.append(f"- {s['id']}{b_label} ({ids}) / {s.get('coverage', r['coverage'])} / {r['response']} {r['cue']} / {r['pacing']} / {end} — {r['reason']}")
    return "\\n".join(lines) + "\\n"
''', encoding="utf-8")

# 11. TakeFive/takefive/reuse.py
(BUILD / "TakeFive/takefive/reuse.py").write_text('''"""Explain likely edits before the GPU starts and record the actual selected takes."""
from pathlib import Path
from .casting import read_json
from .finishing import checksum
from .script import digest, dump


def dependencies(project):
    plan = read_json(project / "director.json")
    camera = read_json(project / "motion.json")
    recipe = read_json(project / "opening-frames.json")
    timing = read_json(project / "render.json")["timing"]
    scene = read_json(project / "scene.json")
    lengths = {s["id"]: f for s, f in zip(scene["shots"], timing["lengths"], strict=True)}
    references = dict(plan["state"]["references"])
    for layout in (project / "looks").glob("blocking_*.png"):
        references[layout.stem] = checksum(layout)
    for key, record in recipe["shots"].items():
        clean_rec = {k: v for k, v in record.items() if k != "cache_id"}
        references[key] = digest(clean_rec, [references[name] for name in record["references"]])
    settings = {k: v for k, v in camera.items() if k not in ("cast_crops", "shots")}
    result = {}
    for shot in plan["shots"]:
        name = shot["id"]
        direction = camera["shots"][name]
        result[name] = {
            "beat_id": shot.get("beat_id"),
            "wardrobe": shot["wardrobe"],
            "location": shot["place"],
            "prop": shot["props"],
            "framing": [shot["camera"], shot.get("view"), shot.get("lens") or ""],
            "cast and prop references": {k: references[k] for k in direction["cast"]},
            "ending picture": references.get("end_" + name),
            "opening picture": references[name],
            "motion seed": direction["seed"],
            "motion guide": direction.get("guide"),
            "photo frames": direction.get("photo_frames", [0]),
            "performance direction": direction["prompt"],
            "H3 model": direction.get("model", "ref2va"),
            "visible speech": checksum(project / (name + "-camera.wav")),
            "duration": lengths[name],
            "camera settings": settings,
            "soundtrack": [checksum(project / "voices" / (line["id"] + ".wav")) for line in shot["lines"]],
        }
    return result


def changes(before, after):
    """Compare shot dependencies, matching by stable beat_id when shots shift position."""
    prior_by_beat = {}
    for old_name, old_shot in before.items():
        b_id = old_shot.get("beat_id") if isinstance(old_shot, dict) else None
        if b_id and b_id not in prior_by_beat:
            prior_by_beat[b_id] = (old_name, old_shot)

    matched_old = set()
    result = {}
    for name, shot in after.items():
        b_id = shot.get("beat_id") if isinstance(shot, dict) else None
        if b_id and b_id in prior_by_beat:
            old_name, prior_shot = prior_by_beat[b_id]
        elif name in before and (not b_id or not before[name].get("beat_id")):
            old_name, prior_shot = name, before[name]
        else:
            result[name] = {"action": "new shot", "why": ["new shot"]}
            continue
        matched_old.add(old_name)
        changed = [field for field, value in shot.items() if field != "beat_id" and value != prior_shot.get(field)]
        picture = set(changed) - {"soundtrack", "location", "wardrobe", "framing", "prop"}
        action = "check render cache" if picture else "edit only" if changed else "reuse"
        entry = {"action": action, "why": changed}
        if old_name != name:
            entry["moved_from"] = old_name
        result[name] = entry

    for name in before.keys() - matched_old:
        result[name] = {"action": "omit", "why": ["removed from script"]}
    return result


def compare(project, previous, base=None):
    previous = previous if previous and (previous / "director.json").exists() else None
    retained = []
    if base:
        retained = [shot["id"] for shot in base[2]["shots"]]
        if previous and (not (previous / "extension.json").is_file() or
                         read_json(previous / "extension.json")["film_sha256"] != base[0]["sha256"]):
            previous = None
    rows = changes(dependencies(previous) if previous else {}, dependencies(project))
    dump(project / "changes.json", {"compared_to": previous.name if previous else None,
                                    "retained_shots": retained, "shots": rows})
    if previous:
        for name, row in rows.items():
            if row["action"] != "reuse":
                print(name, row["action"], ", ".join(row["why"]), flush=True)
    return rows


def check_openings(project, previous):
    """A preflight alternate can change the accepted picture after planning."""
    if previous is None or not (previous / "opening-takes.json").is_file():
        return
    report = read_json(project / "changes.json")
    if report["compared_to"] != previous.name:
        return
    before = read_json(previous / "opening-takes.json")
    after = read_json(project / "opening-takes.json")
    for name, row in report["shots"].items():
        prior_name = row.get("moved_from", name)
        if prior_name not in before or name not in after or "opening picture" in row["why"]:
            continue
        if before[prior_name]["sha256"] != after[name]["sha256"]:
            row["action"] = "check render cache"
            row["why"].append("selected opening")
            print(name, "selected opening changed in preflight", flush=True)
    dump(project / "changes.json", report)


def selected(project):
    decisions = read_json(project / "take-selection.json")
    photos = read_json(project / "opening-takes.json")
    path = project / "performances.json"
    speech = read_json(path) if path.is_file() else {}
    rows = {}
    for name, index in decisions["selected"].items():
        take = decisions["attempts"][name][index]
        rows[name] = {"picture": "generated" if photos[name]["seconds"] else "reused",
                      "motion": take["source"], "take": index + 1, "video_sha256": take["sha256"],
                      "speech": speech.get(name, {}).get("action", "native")}
    dump(project / "reuse.json", rows)
    print(f"Selected {len(rows)} clips, {sum(r['motion'] != 'generated' for r in rows.values())} existing.", flush=True)
    return rows


def same_guide(first, second, frames):
    """Ignore subpixel encoding noise after an earlier cut changes duration."""
    import subprocess
    import numpy as np
    from .script import binary
    def decode(path):
        data = subprocess.check_output([binary("ffmpeg"), "-v", "error", "-i", str(path),
            "-vf", "scale=108:192", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
        return np.frombuffer(data, dtype=np.uint8).reshape(-1, 192, 108, 3)
    a, b = decode(first), decode(second)
    if len(a) != frames or a.shape != b.shape:
        return False
    delta = np.abs(a.astype(np.int16) - b)
    return delta.mean((1, 2, 3)).max() < .5 and (delta > 15).mean((1, 2, 3)).max() < .001


def _strip_positional_ids(shot_dict):
    """Normalize a stage shot dict so shifted beat positions still compare equal when blocking matches."""
    cleaned = {k: v for k, v in shot_dict.items() if k not in ("id", "dialogue")}
    cleaned["dialogue"] = [{k: v for k, v in d.items() if k != "id"} for d in shot_dict.get("dialogue", [])]
    return cleaned


def stable_guides(previous, stage, generated, project):
    """Reuse verified guides per-shot on unchanged beats, even if other shots add cast/sets/props."""
    if not previous or previous == project or not (previous / "blocking.json").exists():
        return {}
    prior = read_json(previous / "blocking.json")
    if any(prior.get(k) != stage.get(k) for k in ("width", "height", "fps")):
        return {}
    old_by_id = {s["id"]: s for s in prior["shots"]}
    old_by_beat = {s["beat_id"]: s for s in prior["shots"] if s.get("beat_id")}
    manifest = read_json(previous / "blocking" / "guides.json")["shots"]
    earlier = previous / "equivalent-guides.json"
    inherited = read_json(earlier) if earlier.exists() else {}
    chosen = {}
    for shot in stage["shots"]:
        name = shot["id"]
        if name not in generated:
            continue
        b_id = shot.get("beat_id")
        old_shot = old_by_beat.get(b_id) if (b_id and b_id in old_by_beat) else old_by_id.get(name)
        if not old_shot:
            continue
        old_name = old_shot["id"]
        if old_name not in manifest:
            continue
        # Per-shot entity check: new props/cast/sets in LATER shots must not invalidate this shot's guide
        set_name = shot["set"]
        if prior.get("sets", {}).get(set_name) != stage.get("sets", {}).get(set_name):
            continue
        if any(prior.get("cast", {}).get(a) != stage.get("cast", {}).get(a) for a in shot.get("actors", {})):
            continue
        if any(prior.get("props", {}).get(p) != stage.get("props", {}).get(p) for p in shot.get("props", {})):
            continue
        if _strip_positional_ids(shot) != _strip_positional_ids(old_shot):
            continue
        ref = manifest[old_name]
        path = previous / "blocking" / ref["picture"]
        expected = ref["picture_sha256"]
        if old_name in inherited:
            prior_path = Path(inherited[old_name]["path"]).resolve()
            if prior_path.is_relative_to(previous.parent.resolve()) and prior_path.is_file():
                path, expected = prior_path, inherited[old_name]["sha256"]
        old_voice = old_name + "-camera.wav"
        new_voice = name + "-camera.wav"
        if (path.exists() and expected == checksum(path)
                and (previous / old_voice).is_file() and (project / new_voice).is_file()
                and checksum(previous / old_voice) == checksum(project / new_voice)
                and expected != checksum(generated[name])
                and same_guide(path, generated[name], shot["frames"])):
            chosen[name] = path
    if chosen:
        print("Reusing equivalent guides", ", ".join(chosen), flush=True)
        dump(project / "equivalent-guides.json", {n: {"path": str(v), "sha256": checksum(v)} for n, v in chosen.items()})
    return chosen
''', encoding="utf-8")

print("Step 2 modules written.")