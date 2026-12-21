"""Compile a line-oriented screenplay into cast, continuity and camera beats.

A blank line ends a beat. A change of on-camera speaker starts a reverse
automatically. Author directions are retained, never sent through a paraphraser.
"""
from copy import deepcopy
import re

from .story_audio import VOICES
from .script import digest
from .prop_library import note

PROP_ID = re.compile(r"(?<!\w)@([a-zA-Z0-9][a-zA-Z0-9_-]*)")


def prop_ids(text, inventory):
    by_id = {name.casefold():name for name in inventory}
    marked = []
    for token in PROP_ID.findall(text):
        if token.casefold() not in by_id:
            raise ValueError(f"Unknown prop @{token}. Check its spelling or add 'Prop {token}: description' above the scene.")
        name = by_id[token.casefold()]
        if name not in marked:
            marked.append(name)
    return marked


def without_ids(text):
    return PROP_ID.sub(lambda m:re.sub("[-_]"," ",m[1]),text)


def casting_notes(text):
    """Extract production choices before the prose planner sees the story."""
    assigned,views = {},[]
    body = text.splitlines(keepends=True)
    started = False
    for i,line in enumerate(body):
        row = line.strip()
        match = re.fullmatch(r"(?:Actor[ \t]+([^:]+)|Portraits)[ \t]*:(.*)",row,re.I)
        if not match:
            if row and not row.startswith("#") and not re.match(
                    r"^(?:(?:Title|Follow Blender)\s*:|(?:Cast|Wardrobe|Location|Kit|Prop|Asset|Place|State|Size|Holder|Voice|Pronounce)\s+[^:]+:)",row,re.I):
                started = True
            continue
        if started:
            raise ValueError(f"Line {i+1} needs to be in the casting header before the scene")
        role,value = (match[1] or "").strip(),match[2].strip()
        if match[1] is not None:
            if not role or role in assigned or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}(?:@[0-9a-f]{16})?",value):
                raise ValueError(f"Line {i+1} needs one Actor Name: saved-id or saved-id@version per role")
            assigned[role] = value
        else:
            names = [n.strip() for n in value.split(",")]
            if views or not all(names) or ("all" in names and len(names)>1):
                raise ValueError(f"Line {i+1} needs one Portraits: all or a comma-separated list of roles")
            views = names
        body[i] = "\n"
    return "".join(body),assigned,views


def prose_input(text, prior):
    """Share a Prop declaration between free prose and the full screenplay format."""
    header = re.compile(r"^[ \t]*(Prop|Asset|Place|State)[ \t]+@?([\w-]+)[ \t]*:([^\n]*)$",re.I|re.M)
    body = header.sub("",text).strip() if header.search(text) else text
    if not body or is_screenplay(body,prior):
        return None
    if header.search(text):
        prior = deepcopy(prior) if prior else initial_state()
        for match in header.finditer(text):
            kind,name,value = match[1].lower(),match[2],match[3].strip()
            if kind=="prop":
                _declare(prior,"props",name,value)
            else:
                if header.sub("",text[:match.start()]).strip():
                    raise ValueError("Put prop instructions before free prose or use INT. headings for changes between shots")
                _instruction(prior,prior.setdefault("prop_notes",{}),kind,name,value)
    prop_ids(body,(prior or {}).get("props",{}))
    return body,prior


def is_screenplay(text, prior=None):
    """A continuation may begin with just a line from a returning character."""
    markers = (r"^\s*(?:(?:INT|EXT)\.\s+|(?:Title|Camera|Hold|Cue|Portraits|Follow Blender)\s*:|"
               r"(?:Cast|Actor|Wardrobe|Location|Kit|Prop|Asset|Place|State|Size|Holder|Voice|View|Pronounce)\s+[^:\n]+:)")
    if re.search(markers, text, re.I | re.M):
        return True
    return any(re.search(r"^\s*" + re.escape(role) + r"\s*(?:\([^()\n]+\))?\s*:", text, re.M)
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
        return re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text, re.I)
    positions = [(m.start(), name) for name in options if (m := match(name))]
    return [name for _, name in sorted(positions)]


def _declare(state, kind, name, value, voice=None):
    if any(tag(name)==tag(other) and name!=other for other in state[kind]):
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


def _beat(state, directions, lines, previous, index, seconds=None, camera_note="", cue="none"):
    place = state["place"]
    if place not in state["places"]:
        raise ValueError("Start the scene with INT. or EXT. and a location")
    action = " ".join(directions)
    people = state["people"]
    speakers = [l["speaker"] for l in lines if l["mode"]=="onscreen"]
    hidden = {l["speaker"] for l in lines if l["mode"]!="onscreen"}
    visible = [who for who in names_in(action,people) if who not in hidden]
    requested,_,lens = camera_note.partition(",")
    requested = requested.strip().lower()
    referenced = prop_ids(action,state["props"]) or names_in(action,state["props"])
    framing = {}
    if over := re.fullmatch(r"shoulder\s+over\s+(.+)",requested):
        listener = next((p for p in people if p.casefold()==over[1].strip().casefold()),None)
        if not listener or not speakers or listener in speakers or listener in hidden:
            raise ValueError("Camera: shoulder over NAME needs a known listener and a different on-camera speaker")
        if referenced:
            raise ValueError("Use a separate insert for a prop in an over-the-shoulder exchange")
        # Only a visible mouth gets the speech guide. The listener contributes
        # a separate body in Blender and a wardrobe reference in the opening.
        person = people[listener]
        requested = "medium"
        framing = dict(over=listener,coverage="shoulder",partner=listener,
                       foreground=person["wardrobe"] or person["appearance"])
    if requested and requested not in ("medium","close","wide","insert"):
        raise ValueError("Camera needs close, medium, wide, insert or shoulder over NAME, then optional direction")
    if speakers and requested=="insert":
        raise ValueError("Mark dialogue over a detail insert with (off)")
    if speakers:
        visible = [speakers[0]]
    elif requested=="insert":
        visible = []
    elif lines and not visible and not requested:
        candidates = [who for who in people if who not in hidden]
        visible = candidates[:1]
    action = without_ids(action)
    if speakers:
        camera = "close" if index%3 != 1 else "medium"
    elif not visible:
        camera = "insert" if referenced else "wide"
    else:
        camera = "medium" if len(visible)>1 or referenced else "close"
    if previous and previous["visible"] == visible and previous["camera"] == camera and camera=="close":
        camera = "medium"
    if requested:
        camera = requested
    view = state["places"][place].get("views",{}).get(visible[0]) if len(visible)==1 else None
    action = action or ("Listens without speaking." if not speakers else "Maintains eye contact with the person opposite.")
    return {"place":place, "action":action, "opening":action, "visible":visible, "camera":camera,
            "wardrobe":{p:people[p]["wardrobe"] for p in visible},
            "props":{p:state["props"][p]["owner"] for p in referenced},
            "lines":lines, "seconds":seconds, "cue":cue,"lens":lens.strip(),"view":view,**framing}


def _instruction(state, pending, kind, name, value):
    if name not in state["props"]:
        raise ValueError(f"Declare Prop {name} before {kind.title()} {name}")
    notes = pending.setdefault(name,{})
    if kind in notes or (kind in ("place","holder") and {"place","holder"} & notes.keys()):
        raise ValueError(f"Conflicting {kind.title()} instructions for {name} before the same beat")
    notes[kind] = note(kind,value)


def screenplay(text, prior=None, *, offset=0, performers=None):
    state = deepcopy(prior) if prior else initial_state()
    for role,info in (performers or {}).items():
        if role not in state["people"]:
            _declare(state,"people",role,info["appearance"],info["voice"])
        else:
            state["people"][role].update(info)
    scenes = []
    title = ""
    follow = False
    directions, lines = [], []
    seconds = None
    ending = ""
    camera, cue = "", "none"
    anchor = None
    production = {}
    pending = {}
    scene = 0
    exterior = False

    def flush():
        nonlocal directions, lines, seconds, camera, cue, ending, anchor
        if not directions and not lines:
            return
        idx = offset+len(scenes)
        shot = _beat(state, directions, lines, scenes[-1] if scenes else None, idx, seconds,camera,cue)
        shot["id"] = f"shot{idx+1:03}"
        shot["scene"] = scene
        shot["exterior"] = exterior
        if anchor:
            shot["beat_id"],anchor = anchor,None
        shot["costumes"] = {n:p["wardrobe"] for n,p in state["people"].items()}
        if camera:
            shot["camera_lock"] = True
        if ending:
            if ending.casefold()=="same" and (shot["camera"]!="insert" or shot["visible"]):
                raise ValueError("End frame: same needs an object insert without visible actors")
            shot["end_frame_note"] = ending
            ending = ""
        if production:
            shot["production"] = production.copy()
            production.clear()
        if pending:
            shot["prop_notes"] = pending.copy()
            pending.clear()
        scenes.append(shot)
        directions, lines, seconds = [], [], None
        camera, cue = "", "none"

    for number,raw in enumerate(text.splitlines(),1):
        row = raw.strip()
        if not row:
            flush()
            continue
        if row.startswith("#"):
            continue
        if row.lower().startswith("[beat:"):
            match = re.fullmatch(r"\[beat:([a-z0-9][a-z0-9_-]{0,47})\]",row,re.I)
            if not match or anchor:
                raise ValueError(f"Line {number} needs one [beat:name] before an action or line")
            flush()
            anchor = match[1].lower()
            if re.fullmatch("shot[0-9]+",anchor):
                raise ValueError("Beat names cannot be numeric shot labels")
            continue
        heading = re.fullmatch(r"(?:INT|EXT)\.\s+(.+)",row,re.I)
        if heading:
            flush()
            scene += 1
            exterior = row[:3].upper()=="EXT"
            place = heading[1].strip()
            if place not in state["places"]:
                _declare(state,"places",place,place)
            state["place"] = place
            continue
        label,sep,value = row.partition(":")
        if not sep:
            directions.append(row)
            continue
        label,value = label.strip(),value.strip()
        if not value:
            raise ValueError(f"Line {number} is empty after {label}")
        if label.casefold()=="title":
            title = value
            continue
        if label.casefold()=="follow blender":
            if follow or scene or scenes or directions or lines or value.casefold()!="yes":
                raise ValueError(f"Line {number} needs one Follow Blender: yes in the header before the scene")
            follow = True
            continue
        if label.casefold()=="hold":
            seconds = float(value)
            if not .75<=seconds<=12:
                raise ValueError(f"Line {number} needs a hold between 0.75 and 12 seconds")
            continue
        if label.casefold()=="end frame":
            ending = value
            continue
        if label.casefold()=="camera":
            camera = value
            continue
        option = {"motion guide":"guide","motion seed":"retake","opening seed":"restage"}.get(label.casefold())
        if option:
            if option in production:
                raise ValueError(f"Line {number} repeats {label} in the same shot")
            if option=="guide":
                if value.casefold() not in ("blender","off"):
                    raise ValueError(f"Line {number} needs Blender or Off for the motion guide. Use --guide for a video file.")
            elif not re.fullmatch("[0-9]{1,15}",value) or int(value)>=2**48:
                raise ValueError(f"Line {number} needs a nonnegative 48-bit seed for {label}")
            production[option] = value.casefold()
            continue
        if label.casefold()=="cue":
            cue = value.casefold()
            if cue not in ("none","knock","door","footsteps","rain","wind","static","bell","click","typing"):
                raise ValueError(f"Line {number} has unknown sound cue {value}")
            continue
        declaration = re.fullmatch(r"(Cast|Wardrobe|Location|Kit|Prop|Asset|Place|State|Size|Holder|Voice|View|Pronounce)\s+(.+)", label, re.I)
        if declaration:
            flush()
            kind, name = declaration[1].lower(), declaration[2].strip()
            if kind in ("prop","holder","size","asset","place","state"):
                name = name.removeprefix("@")
            if kind == "cast":
                person = re.fullmatch(r"(.+?)\s*\((\w+)\)",name)
                if person and person[1] in (performers or {}):
                    raise ValueError(f"Line {number} declares {person[1]} twice. Use either Actor or Cast.")
                if not person or person[2] not in VOICES:
                    raise ValueError(f"Line {number} needs Cast Name ({' or '.join(VOICES)})")
                _declare(state,"people",person[1],value,person[2])
            elif kind=="kit":
                from steering.rooms import SURFACES
                kit = value.lower()
                place = state["places"].get(name)
                if not place or kit not in SURFACES:
                    raise ValueError(f"Line {number} needs an existing location and one of {', '.join(SURFACES)}")
                if place.setdefault("kit",kit)!=kit:
                    raise ValueError(f"Use a new location for a different layout of {name}")
            elif kind in ("asset","place","state"):
                try:
                    _instruction(state,pending,kind,name,value)
                except ValueError as error:
                    raise ValueError(f"Line {number}: {error}") from error
            elif kind=="size":
                match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*cm",value,re.I)
                size = [float(x) for x in match.groups()] if match else []
                if name not in state["props"] or not size or not all(.1<=n<=200 for n in size):
                    raise ValueError(f"Line {number} needs a declared prop and width x depth x height in cm (0.1 to 200)")
                if state["props"][name].setdefault("size_cm",size)!=size:
                    raise ValueError(f"Use a new prop ID for a different size of {name}")
            elif kind == "pronounce":
                state.setdefault("pronunciations",{})[name] = value
            elif kind == "view":
                if not state["place"] or name not in state["people"]:
                    raise ValueError(f"Line {number} needs a scene and an existing role for this view")
                state["places"][state["place"]].setdefault("views",{})[name] = value
            elif kind in ("wardrobe","voice"):
                if name not in state["people"] or (kind=="voice" and value not in VOICES):
                    raise ValueError(f"Unknown actor or voice at line {number}")
                state["people"][name][kind] = value
            elif kind=="holder":
                if name not in state["props"] or value not in {*state["people"],*state["places"]}:
                    raise ValueError(f"Unknown prop or holder at line {number}")
                state["props"][name]["owner"]=value
                _instruction(state,pending,kind,name,value)
            else:
                _declare(state,"places" if kind=="location" else "props", name,value)
            continue
        speech = re.fullmatch(r"([^()]+?)(?:\s*\(([^()]+)\))?",label)
        if not speech or speech[1] not in state["people"]:
            raise ValueError(f"Line {number} has an unknown speaker or field {label!r}")
        role = speech[1]
        if PROP_ID.search(value):
            raise ValueError(f"Line {number}: put @prop IDs in the action and write the spoken words in dialogue.")
        notes = [part.strip() for part in (speech[2] or "").split(",") if part.strip()]
        cut_before = None
        if "[cut]" in value:
            left,_,right = value.partition("[cut]")
            if ("[cut]" in right or not left.strip() or not right.strip()
                    or not left[-1].isspace() or not right[0].isspace()):
                raise ValueError(f"Line {number} needs one [cut] between spoken words")
            cut_before = right.strip()
            value = left.strip()+" "+cut_before
            notes.append("bridge")
        flags = {part.casefold() for part in notes}
        if {"slow","quick"}<=flags or ("tight" in flags and flags & {"beat","bridge"}):
            raise ValueError(f"Conflicting delivery directions at line {number}")
        mode = "radio" if "radio" in flags else "offscreen" if flags & {"off","o.s.","offscreen"} else "onscreen"
        if mode=="onscreen" and any(s["mode"]=="onscreen" and s["speaker"]!=role for s in lines):
            flush()
        tone = ", ".join(part for part in notes if part.casefold() not in
                         {"off","offscreen","o.s.","radio","bridge","beat","tight"})
        lines.append({"speaker":role,"text":value,"mode":mode,"tone":tone,
                      "delivery":"tight" if "tight" in flags else "across_cut" if "bridge" in flags else "after_beat" if "beat" in flags else "early",
                      "voice":state["people"][role]["voice"]})
        if cut_before:
            lines[-1]["cut_before"] = cut_before
    flush()
    if anchor:
        raise ValueError(f"Unused beat {anchor}")
    if production:
        raise ValueError("A motion guide or seed needs a shot")
    if pending:
        if not scenes or any(set(entry)!={"holder"} for entry in pending.values()):
            raise ValueError("A prop instruction needs a following shot")
        # Existing scripts sometimes record a transfer after the final insert.
        scenes[-1]["after_holders"] = {p:entry["holder"] for p,entry in pending.items()}
    if not scenes:
        raise ValueError("The screenplay needs dialogue or action")
    for shot in scenes:
        for i,line in enumerate(shot["lines"],1):
            line["id"] = f"{shot['id']}-l{i}"
    for i,shot in enumerate(scenes):
        for line in shot["lines"]:
            if line.get("cut_before") and (line is not shot["lines"][-1] or i+1==len(scenes)
                    or line["mode"]!="onscreen" or line["speaker"] in scenes[i+1]["visible"]):
                raise ValueError(f"{line['id']} needs a following listener or insert for [cut]")
    plan = finalize(title or "Untitled", state, scenes)
    if follow:
        if any(s.get("production",{}).get("guide")=="off" for s in scenes):
            raise ValueError("Follow Blender: yes conflicts with Motion guide: Off")
        plan["follow_blender"] = True
    return plan


def finalize(title, state, shots):
    assign_beats(shots)
    if state.get("prop_notes"):
        shots[0]["prop_notes"] = state.pop("prop_notes")
    aliases = state.get("pronunciations",{})
    words = "|".join(re.escape(w) for w in sorted(aliases,key=len,reverse=True))
    for shot in shots:
        for line in shot["lines"]:
            if aliases:
                spoken = re.sub(r"(?<!\w)(?:"+words+r")(?!\w)",lambda m:aliases[m.group()],line["text"])
                if spoken!=line["text"]:
                    line["spoken_text"] = spoken
        if len(shot["visible"])+len(shot["props"]) > 9:
            raise ValueError(f"{shot['id']} exceeds the nine image references available to H3")
    # A continuation gets the current facts and a record of the actual ending.
    state["history"].append({"title":title,"end":shots[-1]["action"],"place":shots[-1]["place"],
                             "dialogue":[[s["speaker"],s["text"]] for shot in shots for s in shot["lines"]],
                             "last_words":next((line["text"] for shot in reversed(shots)
                                               for line in reversed(shot["lines"])), "")})
    return {"title":title,"state":state,"shots":shots}


def assign_beats(shots):
    """Keep display numbers out of shot identity. Tag identical repeats explicitly."""
    counts,used = {},set()
    for shot in shots:
        if "beat_id" not in shot:
            lines = [(l["speaker"],l["text"],l["mode"]) for l in shot["lines"]]
            base = digest(shot["place"],shot["visible"],shot["action"],lines)[:16]
            counts[base] = counts.get(base,0)+1
            shot["beat_id"] = f"auto.{base}.{counts[base]}"
        key = shot["beat_id"]
        if key in used:
            raise ValueError(f"Duplicate beat {key}")
        used.add(key)


def active_cast(shots):
    """Use the speaking and visible partners in this scene, in order of appearance."""
    groups = []
    last = None
    for shot in shots:
        key = shot.get("scene"),shot["place"]
        if key!=last:
            group = []
            last = key
        for role in [*shot["visible"],*(l["speaker"] for l in shot["lines"] if l["mode"]=="onscreen")]:
            if role not in group:
                group.append(role)
        if shot.get("over") and shot["over"] not in group:
            group.append(shot["over"])
        groups.append(group)
    return groups


def held_objects(state, src, recent, marked=False):
    """Follow an unambiguous on-camera handoff without using spoken words as stage directions."""
    words = src.get("stage_direction") or src["opening"]+" "+src["action"]
    props = state["props"]
    named = prop_ids(words,props) if marked else names_in(words,props)
    handling = r"\b(?:takes?|holds?|lifts?|grabs?|carries|clutches|offers?|slides?|picks? up|grips?|hands|gives|passes)\b"
    pronoun = re.search(handling+r"\s+(?:(?:up|out) )?it\b",words,re.I)
    if not marked and not named and pronoun and recent:
        named = [recent]
    for prop in named:
        owner = src.get("props",{}).get(prop)
        target = r"it\b" if pronoun and prop==recent and not marked else r"@?"+re.escape(prop)+r"(?!\w)"
        for actor in src["visible"]:
            if re.search(r"(?<!\w)"+re.escape(actor)+r"\s+"+handling+r"(?:\s+[\w-]+){0,5}?\s+"+target,words,re.I):
                owner = actor
                break
        if owner:
            props[prop]["owner"] = owner
    return {p:props[p]["owner"] for p in named}


def from_draft(plan, prior=None, *, offset=0):
    """Give ordinary prose from the local director the same production path."""
    state = deepcopy(prior) if prior else initial_state()
    for person in plan["people"]:
        name = person["name"]
        if name not in state["people"]:
            _declare(state,"people",name,person["appearance"],person["voice"])
            state["people"][name]["wardrobe"] = person.get("wardrobe","")
    for place in plan["places"]:
        if place["name"] not in state["places"]:
            _declare(state,"places",place["name"],place["appearance"])
    recent = next(iter(state["props"])) if len(state["props"])==1 else None
    for prop in plan.get("props",[]):
        _declare(state,"props",prop["name"],prop["appearance"])
    marked = any(PROP_ID.search(s.get("stage_direction","")) for s in plan["shots"])
    shots = []
    for i,src in enumerate(plan["shots"],1):
        key = f"shot{offset+i:03}"
        lines = []
        if src["line"]:
            lines.append({"id":key+"-l1","speaker":src["speaker"],"mode":src["mode"],"text":src["line"],
                          "delivery":src["delivery"],"tone":"","voice":state["people"][src["speaker"]]["voice"]})
        state["place"] = src["place"]
        shot = _beat(state,[without_ids(src["action"])],lines,None,i,src["seconds"])
        shot["planned_duration"] = True
        shot.update({k:src[k] for k in ("opening","visible","camera","cue")})
        if src.get("camera_lock"):
            shot["camera_lock"] = True
        shot["opening"] = without_ids(shot["opening"])
        if src.get("stage_direction"):
            shot["stage_direction"] = without_ids(src["stage_direction"])
        # A prop can appear in a written action or opening even when the
        # director compresses the action down to "she speaks".
        shot["props"] = held_objects(state,src,recent,marked)
        if shot["props"]:
            recent = next(iter(shot["props"])) if len(shot["props"])==1 else None
            if marked:
                # Do not let a planner's paraphrase substitute a similar object
                # in the opening still or the subsequent video prompt.
                action = shot["stage_direction"]
                if lines:
                    speech = r"(?:says|asks|whispers|replies|answers)"
                    speaker = re.escape(src["speaker"])
                    action = re.sub(rf"\s+(?:and\s+)?(?:{speaker}\s+)?{speech}\s*[:,.]?$","",action,flags=re.I)
                shot["opening"] = shot["action"] = action.rstrip(" ,")
        views = state["places"][src["place"]].get("views",{})
        shot["view"] = views.get(src["visible"][0]) if len(src["visible"])==1 else None
        shot.update(id=key,wardrobe={p:state["people"][p]["wardrobe"] for p in src["visible"]})
        shots.append(shot)
    return finalize(plan["title"],state,shots)
