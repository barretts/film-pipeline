"""Convert model decisions and a single physical rehearsal into normal portrait episodes."""
from copy import deepcopy
import re
from math import sin,cos
from . import choreography, voices
from .production_director import (Producer, company, narrative, design, source_units, required,
                                  record, choice, TEXT, link_placements, writing)
from .screenplay import tag, initial_state
from .script import WORK, digest
from .story_audio import performance, RATE


def profile(people,clips,cache=WORK/"story-voices"):
    """Use the same dry recording for speech measurement and the edit."""
    cache.mkdir(parents=True,exist_ok=True)
    with voices.studio() as speak:
        for clip in clips:
            if clip["op"]!="say":
                continue
            speaker = clip["actor"]
            line = dict(id=clip["id"],text=clip["line"],speaker=speaker,voice=people[speaker]["voice"],
                        delivery="early",mode="onscreen",tone="")
            wave = performance(line,cache,None,speak)
            clip.update(samples=len(wave),spoken=line)
            clip["minimum"] = max(clip["minimum"],round(len(wave)/RATE+.70,3))


def coverage(producer,clips,cast,room):
    """The director gets a playable action clock and only physically available choices."""
    names = [row["name"] for row in cast["people"]]
    prompt = (
        "Direct a 9:16 film. Cover every numbered interval of ONE continuous performance. "
        "Choose from its allowed views. Wide establishes where people are, follow travels with the walker, "
        "pair frames both people. Detail shows contact from a low three-quarter angle. High-angle looks "
        "diagonally down from one side with the object's height and supporting surface both visible. "
        "Every view is off-axis and tilted slightly up or down with a level horizon. No flat lay, "
        "bird's eye, perfectly frontal or symmetrical shots. "
        "shoulder isolates the actual speaker over the other person's shoulder, close and medium face that "
        "partner off-axis. Keep the dialogue axis. Never look into the camera. Vary reverse coverage. "
        "For each entry write an opening still showing the START state only, a concise physical performance "
        "with a change in weight, attention, expression or grip motivated by that beat, then a final pose. "
        "On speech direct the eyes, posture, breath or a small gesture. Let the recorded words drive the mouth. "
        "Keep the lips relaxed before speech and avoid prescribing lip or jaw movements during a line. "
        "On a take, start with the object on its support, end in the actor's hand. On a placement, end with "
        "the object at rest on its destination. Reveal cause and effect without inventing story, words or visible "
        "text. Avoid repeating the line in the visual direction. Use a single continuous shot per interval. "
        "Choose a lens in mm from 32, 38, 46, 52. Choose the shortest comfortable hold in seconds from "
        "1.8, 2.2, 2.6, 3.2, 4.0. Measured movement and dialogue already set the minimum length."
    )
    decisions = {}
    for first in range(0,len(clips),9):
        group = clips[first:first+9]
        fields,notes = {},[]
        for c in group:
            op = c["op"]
            if op in choreography.HAND_WORK:
                views = ["detail","high-angle"] if c["metres"]<.3 else ["medium","follow"]
            elif op in choreography.PASSAGE or c["metres"]>.5:
                views = ["wide","follow"]
            elif op=="say":
                views = ["shoulder","close","medium"] if len(names)==2 else ["close","medium"]
            else:
                views = ["pair","medium","close"] if len(names)==2 else ["medium","close"]
            notes.append(dict(id=c["id"],actor=c["actor"],action=c["action"],
                              also=[e["action"] for e in c["also"]],op=op,location=c["at"],available=views,
                              speech=c.get("line"),minimum=c["minimum"],release=c.get("release",False),
                              starts=c["before"]["holders"],finishes=c["after"]["holders"]))
            fields[c["id"]] = record(view=choice(views),lens=choice(["32","38","46","52"]),
                hold=choice(["1.8","2.2","2.6","3.2","4.0"]),opening=TEXT,performance=TEXT,ending=TEXT)
        request = dict(room=cast["interior"],actors=cast["people"],staging=room["fixtures"],
                       direction_before=list(decisions.values())[-1:],intervals=notes)
        decisions.update(producer.ask(f"coverage-{first//9+1}",prompt,request,record(**fields),tokens=3000))
    return decisions


def _props(c,spec):
    names = []
    if c["op"] in (*choreography.HAND_WORK,"carry","walk"):
        names.append(c["item"])
        if c["op"] in ("aim","touch","press"):
            names.append(c["target"])
    if c["op"] in ("walk","carry","exit"):
        names.extend(n for n,v in c["before"]["holders"].items()
                     if v==c["actor"] and spec["objects"][n]["use"]!="carried" and
                     spec["objects"][n]["form"] not in ("flat_card","phone","key"))
    return {name:c["before"]["holders"][name] for name in names if name in spec["objects"]}


def shot(index,c,d,cast,state,spec):
    name = f"shot{index:03}"
    members = [p["name"] for p in cast["people"]]
    actor = c["actor"]
    others = [k for k in members if k!=actor]
    view = d["view"]
    insert = view in ("high-angle","detail")
    visible = [] if insert else members if view=="pair" else [actor]
    camera = ("insert" if insert else "wide" if view in ("wide","pair","follow") else
              "close" if view=="close" else "medium")
    wardrobe = {k:state["people"][k]["wardrobe"] for k in members}
    words = [dict(c["spoken"],id=name+"-l1")] if c.get("spoken") else []
    action = " ".join([q["action"] for q in c["also"]]+[c["action"],d["performance"]])
    length = max(c["minimum"],float(d["hold"]))
    if words:
        length = max(1.25,min(float(d["hold"]),c["minimum"]+.15))
    result = dict(id=name,beat_id=c["id"],place=cast["place"],scene=1,exterior=False,
                  action=action,opening=d["opening"],visible=visible,camera=camera,wardrobe={k:wardrobe[k] for k in visible},
                  props=_props(c,spec),lines=words,seconds=length,cue="none",view="",costumes=wardrobe,
                  lens="smooth tracking shot" if view=="follow" else "locked tripod",camera_lock=True,
                  interval=c["id"],stage_direction=action,
                  direction=dict(lens=d["lens"],ending=d["ending"],framing=view))
    if view=="shoulder":
        partner = others[0]
        result.update(coverage="shoulder",partner=partner,over=partner,foreground=wardrobe[partner])
    elif words:
        result["coverage"] = "angled"
    if words or (not insert and c["metres"]<.1):
        result["direction"]["override"] = "free"
    if words:
        result["speech_handles"] = True
    cues = []
    for event in [c,*c["also"]]:
        if event["cue"]!="none":
            cues.append(dict(event=event["id"],cue=event["cue"],at=c["contact"]))
    result["effects"] = cues
    return result


def backdrops(producer,units,room,clips):
    """Locate each scripted backdrop after the actors, furniture and dialogue axis exist."""
    from .acting import standing
    from .production_director import COLORS
    labels=("back","front","left","right")
    anchors={}
    for clip in clips:
        if clip["op"]!="say":
            continue
        name=clip["actor"]
        mark=clip["before"]["people"][name]
        facing=standing(mark,room["fixtures"])
        direction=max(zip(labels,(-sin(facing),sin(facing),cos(facing),-cos(facing))),key=lambda v:v[1])[0]
        anchors.setdefault(name,[])
        if direction not in anchors[name]:
            anchors[name].append(direction)
    types=("plain","glass window","gallery","framed art","shelves","wall panels","pin board")
    material=record(kind=choice(types),color=choice(COLORS),appearance=TEXT)
    doorways=[f["wall"] for f in room["fixtures"].values() if f["form"] in ("window","portal")]
    walls=[k for k in labels if k not in doorways]
    if not walls:
        return
    # Ask for backgrounds by actor first. Carrying over a provisional north/south guess can
    # swap otherwise correct landmarks when a later layout reverses two people.
    slots={}
    for name,directions in anchors.items():
        for panel in directions:
            if panel in walls and panel not in slots.values():
                occupants=[a for a,views in anchors.items() if panel in views]
                key="Behind "+" and ".join(occupants)
                if key in slots:
                    key+=" after moving to "+panel
                slots[key]=panel
    for panel in walls:
        if panel not in slots.values():
            slots["Other wall "+panel]=panel
    task=(
        "You are the set decorator. Work out the specific background directly BEHIND each named person. "
        "The audience sees that background while looking at that person's face. Follow explicit descriptions "
        "of what hangs above them, is behind them, or lights them from behind. The other walls complete one room. "
        "Choose a treatment and color for each entry. Avoid duplicating a window, display or landmark on the "
        "reverse angle. Omitted walls already contain an opening. Use plain for an unadorned surface. "
        "Appearance is a short physical description of just this wall with its colors. No names or actor directions.")
    data=dict(writing=writing(units),backgrounds=list(slots),treatments=types,colors=COLORS)
    result=producer.ask("backdrops",task,data,record(**{k:material for k in slots}),tokens=800)
    values={slots[k]:v for k,v in result.items()}
    room["backdrops"]=values
    room["walls"].update({k:v["appearance"] for k,v in values.items()})


def reaction_cuts(producer,shots,clips,units):
    """Choose the listener's moment. The clock aligns a single uninterrupted recording to the chosen word."""
    if sum(bool(s["lines"]) for s in shots)<4:
        return []
    cuts=[]
    for first in range(0,len(shots),12):
        options={}
        for i in range(first,min(first+12,len(shots)-1)):
            shot,reverse=shots[i:i+2]
            if not shot["lines"] or not reverse["lines"] or shot["visible"]==reverse["visible"]:
                continue
            if cuts and cuts[-1]["to"]==shot["id"]:
                continue
            text=shot["lines"][0]["text"]
            words=list(re.finditer(r"\S+",text))
            duration=clips[i]["samples"]/RATE
            for n in range(1,min(6,len(words)-2)):
                tail=duration*n/len(words)
                if not (.5<=tail<=1.65 and duration-tail>=1.15):
                    continue
                at=words[-n].start()
                options["p"+str(len(options)+1)]=dict(shot=i,speaker=shot["visible"][0],
                    speaker_on_camera=text[:at].rstrip(),listener_hears=text[at:],listener=reverse["visible"][0],
                    reply=reverse["lines"][0]["text"])
        if not options:
            continue
        prompt=("Edit an exchange using a single L-cut. Choose the moment when seeing the listener understand "
                "a revelation would be more expressive than watching the speaker finish. The voice continues "
                "uninterrupted over the listener, who stays silent until their reply. Choose one listed option. "
                "Prefer the dramatic phrase at the end of a sentence. Select hold only if the writing explicitly "
                "asks to stay on the speaker or the conversation has no meaningful reaction. Briefly state why.")
        result=producer.ask("reaction-"+str(first//12+1),prompt,
            dict(source=writing(units),options=options),record(reason=TEXT,pick=choice([*options,"hold"])),tokens=180)
        if result["pick"]=="hold":
            continue
        op=options[result["pick"]]
        i=op["shot"]
        shot=shots[i]
        shot["uncut_seconds"]=shot["seconds"]
        shot["seconds"]=.75
        shot["lines"][0].update(delivery="across_cut",cut_before=op["listener_hears"])
        cuts.append({"from":shot["id"],"to":shots[i+1]["id"],"suffix":op["listener_hears"],
                     "speaker":op["speaker"],"listener":op["listener"]})
    return cuts


def prior_context(prior):
    if not prior:
        return {}
    people={n:{k:p.get(k) for k in ("role","appearance","voice","wardrobe")} for n,p in prior["people"].items()}
    for n,p in prior["people"].items():
        fit=p.get("wardrobe_sleeves",{}).get(p.get("wardrobe"))
        if fit:
            people[n]["sleeves"]=fit
    return dict(people=people,
                places={n:v["appearance"] for n,v in prior["places"].items()},
                objects={n:[v["appearance"],v.get("owner")] for n,v in prior["props"].items()},
                history=prior["history"][-2:])


def reconcile(producer,events,cast,context):
    """Bind new descriptions to known set pieces before allocating new objects."""
    stations,objects=required(events,[p["name"] for p in cast["people"]])
    if stations=={"Room":[]}:
        stations={}
    fields={}
    for kind,keys in (("fixtures",stations),("objects",objects)):
        existing=context.get(kind,{})
        if not existing:
            continue
        missing={name:choice([*existing,"new"]) for name in keys if name not in existing}
        if missing:
            fields[kind]=record(**missing)
    if not fields:
        return {}
    prompt=("Match the new words in this scene to the same physical fixtures and props in the previous episode. "
            "Choose an existing name even when it is described differently, e.g. an envelope and that letter. "
            "Choose new only for a genuinely different thing. Keep distinct objects separate.")
    inputs=dict(previous=context,events=[e for e in events if e["op"]!="say"])
    matches=producer.ask("continuity",prompt,inputs,record(**fields),tokens=720)
    for row in events:
        for key,kind in (("at","fixtures"),("item","objects"),("target","objects")):
            if key=="target" and row["op"]=="give":
                continue
            match=matches.get(kind,{}).get(row[key])
            if match and match!="new":
                row[key]=match
    return matches


def plan_production(story,producer,prior=None,performers=None,overrides=None,*,layout=None):
    """Production direction is complete before a fresh scene enters the existing renderer."""
    units = source_units(story)
    cast = company(producer,units,prior_context(prior),performers)
    state = deepcopy(prior) if prior else initial_state()
    location = cast["place"]
    state["place"] = location
    for role in cast["people"]:
        k = role["name"]
        p = state["people"].setdefault(k,dict(appearance=role["identity"],role=role["role"],
                                                 voice=role["voice"],wardrobe=role["wardrobe"]))
        if performers and k in performers:
            p.update(performers[k])
        if overrides and k in overrides:
            p["voice"] = overrides[k]
        if role.get("sleeves"):
            # Sleeve length belongs to a costume, not to the performer. Keep the first
            # choice across sequels and leave unrelated wardrobe edits independent.
            cuts=p.setdefault("wardrobe_sleeves",{})
            role["sleeves"]=cuts.setdefault(p["wardrobe"],role["sleeves"])
        role.update(identity=p["appearance"],wardrobe=p["wardrobe"],voice=p["voice"])
    place = state["places"].setdefault(location,dict(appearance=cast["interior"],views={}))
    cast["interior"] = place["appearance"]
    previous_set = place.get("floor") if not layout else None
    same_moment = bool(previous_set and cast.get("time")=="continuous" and prior.get("place")==location)
    marks = place.get("marks",{}) if same_moment else {}
    context = {}
    if prior:
        context = dict(continuous=same_moment,marks=marks,
                       fixtures={n:v["appearance"] for n,v in (previous_set or {}).get("fixtures",{}).items()},
                       objects={n:[v["appearance"],v.get("owner")] for n,v in prior["props"].items()})
    events = narrative(producer,units,cast,context)
    matches = reconcile(producer,events,cast,context) if context else {}
    link_placements(events)
    spec = design(producer,units,cast,events,previous_set,marks)
    if previous_set:
        for name in set(spec["fixtures"])&set(previous_set["fixtures"]):
            row = previous_set["fixtures"][name]
            spec["fixtures"][name] = {k:row[k] for k in ("color","form","area","appearance")}
        spec["walls"] = previous_set["walls"]
        previous_set = choreography.design_floor(spec,previous_set)
    if same_moment:
        for name,p in state["props"].items():
            if name in spec["objects"] or not p.get("construction"):
                continue
            if p.get("owner") in spec["initial"] or (
                    p.get("location")==location and p.get("owner") in previous_set["fixtures"]):
                spec["objects"][name]=dict(deepcopy(p["construction"]),start=p["owner"])
    for name,value in spec["objects"].items():
        p = state["props"].setdefault(name,dict(appearance=value["appearance"],owner=value["start"]))
        if p.get("construction"):
            original = p["construction"]
            # A previously static prop may be operated for the first time in this script.
            needs_lid="lid_angle" in value["model"]
            value.update({k:original[k] for k in ("form","model","asset","color","appearance")})
            if needs_lid and "lid_angle" not in value["model"]:
                from .workshop import hinged_model,COLORS
                value["model"]=hinged_model(value["form"],COLORS[value["color"]],value["model"]["size"])
                value["asset"]="build"
            if "lid_angle" in value["model"]:
                value.setdefault("contents",original.get("contents","empty"))
                if "opened" in p:
                    value["opened"]=p["opened"]
            if same_moment and (p["owner"] in spec["initial"] or p["owner"] in previous_set["fixtures"]):
                value["start"] = p["owner"]
        else:
            value["appearance"] = p["appearance"]
        p["construction"] = deepcopy(value)
    if layout:
        from . import floorplan
        if "survey" in layout:
            layout = floorplan.interpret(producer,layout,spec)
        bindings = floorplan.bind(producer,spec,layout)
        previous_set = floorplan.realize(layout,spec,bindings)
    room,clips = choreography.block(spec,events,previous_set)
    if not clips:
        raise ValueError("No playable events were found")
    if not previous_set and any(c["op"]=="say" for c in clips):
        backdrops(producer,units,room,clips)
    place["floor"] = room
    place["marks"] = deepcopy(clips[-1]["after"]["people"])
    profile(state["people"],clips)
    views = coverage(producer,clips,cast,room)
    shots = [shot(i,c,views[c["id"]],cast,state,spec) for i,c in enumerate(clips,1)]
    cuts = reaction_cuts(producer,shots,clips,units)
    for k,owner in clips[-1]["after"]["holders"].items():
        state["props"][k].update(owner=owner,location=location)
        if k in clips[-1]["after"].get("opened",{}):
            state["props"][k]["opened"]=clips[-1]["after"]["opened"][k]
    state["history"].append(dict(title=cast["title"],place=location,end=cast["ending"],
                                 people=list(spec["initial"])))
    production = dict(source=units,cast=cast,set=spec,room=room,actions=events,intervals=clips,
                      coverage=views,evidence=producer.evidence(),source_hash=digest(story))
    if context:
        production["continuation"]=dict(same_moment=same_moment,matches=matches,marks=marks)
    if cuts:
        production["reaction_cuts"]=cuts
    if room.get("sketch"):
        production["layout"] = layout or room["sketch"]
    return dict(title=cast["title"],state=state,shots=shots,production=production,follow_blender=True)


def direct(story,args,prior,performers,voices):
    from .floorplan import read_sketch
    layout = None
    if getattr(args,"floor_plan",None):
        layout = read_sketch(args.floor_plan,args.floor_note,args.room_width)
        args.layout = layout
    with Producer(args.director_model,args.director_budget,args.director_key_file,args.seed) as producer:
        return plan_production(story,producer,prior,performers,voices,layout=layout)
