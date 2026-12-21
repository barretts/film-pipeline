"""Turn a story into cast, locations, and a shot list with a local language model."""
from contextlib import contextmanager
from contextvars import ContextVar
import json
import os
from pathlib import Path
import re
import subprocess
from itertools import combinations

from .script import ROOT, binary, digest, dump, file_stamp
from .production import staging
from .screenplay import PROP_ID, prop_ids


LAYERS = ContextVar("takefive_gpu_layers",default=0)


@contextmanager
def acceleration(layers):
    if not 0<=layers<=999:
        raise ValueError("Choose 0 to 999 layers for the local planner")
    token = LAYERS.set(layers)
    try:
        yield
    finally:
        LAYERS.reset(token)


def local_model():
    return Path(os.environ.get("TAKEFIVE_MODEL", ROOT/"runtime"/"planner.gguf"))


def record(**fields):
    return {"type":"object","properties":fields,"required":list(fields),"additionalProperties":False}


def items(item, minimum=0, maximum=8):
    return {"type":"array","items":item,"minItems":minimum,"maxItems":maximum}


def choice(values):
    return {"type":"string","enum":list(values)}


TEXT = {"type":"string"}
CAST_SCHEMA = record(title=TEXT, people=items(record(name=TEXT, appearance=TEXT, voice=choice(["Kristin","Ryan"]))),
                     places=items(record(name=TEXT, appearance=TEXT),1))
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
    "for it. Most shots are 5 seconds; use 8 or rarely 10 for longer action. delivery early is "
    "normal, after_beat allows a reaction, across_cut lets a line finish over the next shot. "
    "Use separate camera setups for successive perspectives. Never add subtitles or titles."
)


def clean(value):
    return " ".join(value.split()).strip()


def ask(system, user, schema, seed, directory, tokens, check, *, attempts=3):
    model = local_model()
    exe = binary("llama-completion")
    layers = LAYERS.get()
    stop_thinking = "qwen3" in model.name.casefold()
    config = [layers,stop_thinking] if layers or stop_thinking else []
    key = digest("director-v1",system,user,schema,seed,file_stamp(model),file_stamp(exe),*config)
    directory.mkdir(parents=True,exist_ok=True)
    target = directory/(key+".json")
    if target.exists():
        answer=json.loads(target.read_text(encoding="utf-8"))
        check(answer)
        return answer
    message = user
    with staging(directory) as scratch:
        dump(scratch/"schema.json",schema)
        for attempt in range(attempts):
            prompt = f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{message}<|im_end|>\n<|im_start|>assistant\n"
            if stop_thinking:
                prompt += "<think>\n\n</think>\n\n"
            (scratch/"prompt.txt").write_text(prompt,encoding="utf-8")
            result = subprocess.run([exe,"-m",str(model),"-ngl",str(layers),"-t","6","-c","8192","-n",str(tokens),
                                     "--temp","0","--seed",str(seed),"-no-cnv","--no-display-prompt","--no-warmup",
                                     "-jf",str(scratch/"schema.json"),"-f",str(scratch/"prompt.txt")],
                                    capture_output=True,timeout=900)
            if result.returncode:
                raise RuntimeError("Local director failed: "+result.stderr.decode(errors="replace")[-1200:])
            raw = result.stdout.decode("utf-8",errors="replace")
            try:
                answer,_ = json.JSONDecoder().raw_decode(raw[raw.index("{"):])
                check(answer)
            except (ValueError,KeyError,TypeError) as error:
                if attempt + 1 == attempts:
                    count = "three" if attempts == 3 else str(attempts)
                    raise ValueError(f"Local director could not compile the story after {count} attempts: {error}") from error
                print(f"Local director retry {attempt+2}: {error}",flush=True)
                message = f"{user}\n\nCorrect this issue in the previous draft: {error}. Return a complete new JSON object."
                continue
            staged=scratch/"answer.json"
            dump(staged,answer)
            os.replace(staged,target)
            return answer


def check_cast(plan):
    if not clean(plan["title"]) or not plan["places"]:
        raise ValueError("The film needs a title and a location")
    for group in ("people","places"):
        names=[clean(a["name"]).casefold() for a in plan[group]]
        if len(names)!=len(set(names)) or "none" in names or any(not n for n in names):
            raise ValueError(f"Use distinct names in {group}")
        if any(not clean(a["appearance"]) for a in plan[group]):
            raise ValueError(f"A visual description is missing in {group}")


def dialogue_slots(story, matches, count):
    """Keep dialogue verbatim, in reading order, near its relative position in the brief."""
    positions = [(m.start()+m.end())/(2*len(story)) for m in matches]
    placements = min(combinations(range(count),len(matches)),
                     key=lambda slots:sum(((slot+.5)/count-pos)**2 for slot,pos in zip(slots,positions)))
    return dict(zip(placements,matches))


def delivery_modes(context):
    """Reserve receiver audio and offscreen voices for speech with those cues in the brief."""
    clauses = re.split(r"(?<=[.!?])\s+",context.strip())
    current = clauses[-1].lower()
    if re.search(r"\b(it|the voice|the recording|the message)\s+(says|repeats|continues|warns|plays)",current):
        current = " ".join(clauses[-2:]).lower()
    if re.search(r"\b(into|to)\s+(?:a |the |her |his |their )?(?:microphone|mic|radio|transmitter|handset)\b",current):
        return ["onscreen"]
    device = r"(?:radio|recording|intercom|loudspeaker|earpiece|speakerphone|voicemail|receiver|telephone|phone|public address)"
    if re.search(r"\b(?:from|over|through|on) (?:an? |the |her |his |their )?"+device+r"\b",current):
        return ["radio"]
    if re.search(r"\b"+device+r"\b",current):
        return ["radio","onscreen"]
    if re.search(r"off.?screen|out of (?:frame|view|sight)|voice.?over|unseen|from (?:outside|behind|another room)|narrat",current):
        return ["offscreen","onscreen"]
    return ["onscreen"]


def camera_choices(context):
    # "An insert of the key" specifies a cut. "Insert the key" is an action.
    cues = re.findall(r"\b(close[- ]?up|medium(?: tracking)? shot|wide(?: tracking)? shot|"
                      r"insert shot|insert(?=\s+(?:of|shows?|on)\b|[:,])|"
                      r"(?:an|the|a tight|a detail|an overhead) insert)\b",context.lower())
    if not cues:
        return ["wide","medium","close","insert"]
    name = cues[-1]
    if "insert" in name:
        return ["insert"]
    return ["close" if name.startswith("close") else name.split()[0]]


def hand_props(story, shots, continuity, seed, cache):
    """Ask about hand props only when the page calls for handling something."""
    action = re.sub(r'["“][^"“”]+["”]',"",story)
    if not re.search(r"\b(?:holds?|holding|carries|carrying|grips?|picks? up|hands|gives|passes|"
                     r"reaches for|lifts|offers|reveals|slides|clutches|takes|shows|drops)\b",action,re.I):
        return []
    known = (continuity or {}).get("props",{})
    beats = {f"shot{i:02}":dict(place=s["place"],visible=s["visible"],
             action=s.get("stage_direction") or s["opening"]+" "+s["action"]) for i,s in enumerate(shots,1)}
    owners = sorted({name for s in shots for name in [s["place"],*s["visible"]]})
    schema = record(props=items(record(name=TEXT,appearance=TEXT,
                     appearances=items(record(shot=choice(beats),holder=choice(owners)),1,len(beats))),maximum=4))
    brief = json.dumps(dict(script=action,shots=beats,existing=known),ensure_ascii=False)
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
    answer = ask(instruction,brief,schema,seed,cache,1050,check)
    props = {}
    proposed = [clean(p["name"]).casefold() for p in answer["props"]]
    for entry in answer["props"]:
        noun = clean(entry["name"]).casefold()
        if not re.fullmatch(r"[a-z][a-z0-9 -]{0,54}",noun):
            continue
        pattern = r"(?<!\w)"+re.escape(noun)+r"(?!\w)"
        if not re.search(pattern,action,re.I) or noun in {v.casefold() for v in owners}:
            continue
        # An ivory envelope can become "the sealed envelope" in the next
        # action. Keep qualifiers when two distinct objects share a noun.
        head = noun.split()[-1]
        same_kind = [p for p in known if p.casefold().split()[-1]==head]
        compatible = not same_kind or (len(same_kind)==1 and (noun==head or same_kind[0].casefold() in (head,noun)))
        if compatible and sum(n.split()[-1]==head for n in proposed)==1:
            name = same_kind[0] if same_kind else head
            pattern = r"(?<!\w)"+re.escape(head)+r"(?!\w)"
        else:
            name = next((p for p in known if p.casefold()==noun),noun)
        appearance = clean(entry["appearance"])
        if not re.search(pattern,appearance,re.I):
            # Some small models put the color and noun in the name field
            # and give only a modifier as the product photograph prompt.
            appearance = noun+" "+appearance
        if name in known:
            appearance = known[name]["appearance"]
        for item in entry["appearances"]:
            key = item["shot"]
            if not re.search(pattern,beats[key]["action"],re.I):
                continue
            props[name] = {"name":name,"appearance":appearance}
            shots[int(key[4:])-1].setdefault("props",{})[name] = item["holder"]
    return list(props.values())


def reverse_views(plan, seed, cache, *, use_planner):
    """Give partners in a dialogue distinct, persistent lines of sight."""
    groups = {}
    for shot in plan["shots"]:
        if len(shot["visible"])==1 and shot["camera"] in ("close","medium"):
            groups.setdefault(shot["place"],{}).setdefault(shot["visible"][0],[]).append(shot)
    for place,roles in groups.items():
        room = plan["state"]["places"][place]
        views = room.get("views",{})
        saved = room.get("countershots",{})
        # Reuse the first actor's plate on cuts back to them, even when a
        # sequel starts on their partner. An authored View takes priority.
        base = next((role for role in roles if role not in views and role not in saved),None)
        for role,shots in roles.items():
            if role==base or role in views or any(shot.get("view") for shot in shots):
                continue
            if role in saved:
                for shot in shots:
                    shot.update(view=saved[role]["view"],countershot=saved[role]["designed"])
                continue
            first = roles[base][0]
            outside = re.search(r"\b(street|exterior|outdoor|garden|beach|park|forest|field|road)\b",place,re.I)
            camera = "Oblique view from one side, camera tilted slightly down with a level horizon. "
            angle = camera+("From across the path, the near landscape in soft focus." if outside else
                            "Close view of the opposite wall, practical lighting and architectural details in soft focus.")
            if use_planner and not outside:
                instruction = ("You are a production designer for a TV drama. Design a close reverse angle "
                               f"for a conversation in this location. {camera}Show the wall BEHIND "
                               "the second actor. For wall give a specific wall material and color. For landmark "
                               "invent one practical fixture, decoration or piece of furniture on that wall that "
                               "fits this actor's work or the setting. It must be absent from the first view. "
                               "For lighting match the light sources in the original scene. Keep each field under "
                               "twelve words. Do not describe people, windows onto the original view, floors, "
                               "ceilings or distances.")
                brief = json.dumps(dict(place=place,establishing=room["appearance"],
                                   first=first["opening"].split(". ")[0].rstrip(".")+".",
                                   reverse=shots[0]["opening"]),ensure_ascii=False)
                def check(answer):
                    if not all(clean(answer[k]) for k in ("wall","landmark","lighting")):
                        raise ValueError("Give the reverse angle a wall, landmark and light.")
                details = ask(instruction,brief,record(wall=TEXT,landmark=TEXT,lighting=TEXT),seed,cache,190,check)
                angle = (f"{camera}Close view of the opposite wall. {details['wall'].rstrip('.')}. "
                         f"{details['landmark'].rstrip('.')}. {details['lighting'].rstrip('.')}.")
            view = "Reverse angle. "+angle
            designed = use_planner and not outside
            room.setdefault("countershots",{})[role] = {"view":view,"designed":designed}
            for shot in shots:
                shot.update(view=view,countershot=designed)


def draft(story, count, seed, cache, *, continuity=None, performers=None):
    if not story.strip():
        raise ValueError("The story is empty.")
    matches = list(re.finditer(r'["“]([^"“”]+)["”]',story))
    paragraphs = re.split(r"\n[ \t]*\n",story.strip())
    beats = []
    marked = continuity is not None and PROP_ID.search(story)
    if marked:
        prop_ids(story,continuity.get("props",{}))
        if any(PROP_ID.search(m[1]) for m in matches):
            raise ValueError("Put @prop IDs in actions and write spoken words inside the quotes.")
        if len(paragraphs)>1 and not re.search(r'["“@]',paragraphs[0]):
            paragraphs = paragraphs[1:]
        turns = [len(re.findall(r'["“][^"“”]+["”]',p)) for p in paragraphs]
        if max(turns)>1 or sum(turns)!=len(matches):
            raise ValueError("With @prop IDs, separate speaking turns with a blank line.")
        if count not in (None,len(paragraphs)):
            raise ValueError("With @prop IDs, use one paragraph per shot or omit --shots.")
        beats = [clean(re.sub(r'["“][^"“”]+["”]',"",p)) for p in paragraphs]
        count = len(beats)
    elif (continuity is not None and len(matches)>1 and count in (None,len(matches))
            and len(paragraphs) in (len(matches),len(matches)+1)
            and all(len(re.findall(r'["“][^"“”]+["”]',p))==1 for p in paragraphs[-len(matches):])):
        # An opening description and one spoken beat per paragraph give
        # stronger cut boundaries than a quotation's position in the whole file.
        beats = [clean(re.sub(r'["“][^"“”]+["”]',"",p)) for p in paragraphs[-len(matches):]]
        count = len(beats)
    count = count if count is not None else min(16,max(5,len(matches)+1))
    if not beats and max(len(matches),count)>16:
        raise ValueError("For more than 16 shots use a vertical episode with one quoted turn per paragraph or a screenplay.")
    if count<1 or len(matches)>count:
        raise ValueError("Choose at least one shot per quoted speaking turn.")
    def check_people(answer):
        check_cast(answer)
        missing = set(performers or {})-{p["name"] for p in answer["people"]}
        if missing:
            raise ValueError("Use the requested cast names: "+", ".join(sorted(missing)))
        if matches and not answer["people"]:
            raise ValueError("The quoted dialogue requires at least one speaking character or narrator")
    instruction, brief, schema = CAST_INSTRUCTION, story, CAST_SCHEMA
    if continuity is not None:
        schema = {**CAST_SCHEMA, "properties":{**CAST_SCHEMA["properties"],
                  "people":items(record(name=TEXT, appearance=TEXT, wardrobe=TEXT, voice=choice(["Kristin","Ryan"])))}}
        instruction = instruction.replace("hair and a specific outfit.", "and hair. Put clothing only in wardrobe.")
        instruction += " Use exact existing cast and location names for returning characters and sets."
        if marked:
            instruction += " Words beginning with @ identify objects in continuity.props. Never cast them as people."
        brief = json.dumps({"continuity": continuity, "new_story": story},ensure_ascii=False)
    cast = ask(instruction,brief,schema,seed,cache,1400,check_people)
    if continuity:
        for group in ("people","places"):
            for item in cast[group]:
                known = continuity[group].get(item["name"])
                if known:
                    item.update({k: known[k] for k in ("appearance","voice","wardrobe") if k in known})
    # Resolve the performer before asking for blocking. Otherwise a generated
    # description from casting can contradict the selected portrait in a shot.
    for person in cast["people"]:
        person.update((performers or {}).get(person["name"],{}))
    names = [p["name"] for p in cast["people"]]
    places = [p["name"] for p in cast["places"]]
    slots = (dict(zip([i for i,n in enumerate(turns) if n],matches,strict=True)) if marked
             else dialogue_slots(story,matches,count))
    fixed_lines = bool(matches or marked)
    keys = [f"shot{i:02}" for i in range(1,count+1)]
    fields, assigned, written = {}, {}, {}
    quote_context = {m.start():story[matches[j-1].end() if j else 0:m.start()] for j,m in enumerate(matches)}
    for i,key in enumerate(keys):
        if fixed_lines:
            speaking = i in slots
            modes = delivery_modes(quote_context[slots[i].start()]) if speaking else ["silent"]
            speakers = names if speaking else ["none"]
            assigned[key] = clean(slots[i].group(1)) if speaking else ""
        else:
            modes = ["silent","onscreen","offscreen","radio"] if names else ["silent"]
            speakers = ["none",*names]
        context = quote_context[slots[i].start()] if i in slots else story if count==1 else ""
        if beats:
            context = beats[i]
            named = [who for who in names if re.search(r"\b"+re.escape(who)+r"\s+(?:says|asks|whispers|replies|answers)\b",context,re.I)]
            if len(named)==1 and i in slots:
                speakers = named
        cameras = camera_choices(context)
        if continuity is not None and len(cameras)==1:
            written[key] = cameras[0]
        insert = written.get(key)=="insert"
        if insert and i in slots:
            modes = ["radio"] if modes==["radio"] else ["offscreen"]
        fields[key] = record(place=choice(places),visible=items(choice(names),maximum=len(names)) if names and not insert else
                             {"type":"array","items":TEXT,"maxItems":0},camera=choice(cameras),
                             opening=TEXT,action=TEXT,speaker=choice(speakers),mode=choice(modes),
                             **({} if fixed_lines else {"line":TEXT}),
                             delivery=choice(["early","after_beat","across_cut"]),
                             cue=choice(["bell"] if beats and re.search(r"\bbell\b",context,re.I) else
                                        ["none","knock","footsteps","door","wind","rain","bell","click","static"]),
                             seconds={"type":"integer","enum":[5,8,10]})
    instruction = SHOTS_INSTRUCTION + (" timed_lines fixes the dialogue for each shot. Locate each line "
                  "in the story to identify its speaker, action and source. Empty slots show intervening action."
                  if fixed_lines else " Supply a line only if the brief calls for speech. Respect silent action.")
    request = {"story":story,"cast_and_locations":cast,"shot_order":keys,"timed_lines":assigned}
    if continuity is not None:
        instruction += (" Use the assigned cast exactly. In opening and action refer to performers by name. "
                        "Describe framing and physical movement only. The cast supplies their features and clothing. "
                        "Keep the words of dialogue out of action and opening.")
    if beats:
        instruction += (" Each numbered beat is a single shot. Its action happens during its own dialogue. "
                        "Start on the named speaker in that beat. Keep the speaker visible from the first frame.")
        request["beats"] = dict(zip(keys,beats,strict=True))
        if marked:
            instruction += (" Object IDs beginning with @ belong to the named beat. Stage the referenced prop "
                            "as described in props. A beat without words is silent. For an insert keep faces out.")
    if continuity:
        request = {"previous":continuity["history"][-2:], "props":continuity["props"],**request}
    def check(answer, batch):
        for key in batch:
            s = answer[key]
            if not clean(s["opening"]) or not clean(s["action"]):
                raise ValueError(f"{key} needs a visible opening and action")
            if s.get("line") and (s["speaker"] not in names or s["mode"]=="silent"):
                raise ValueError(f"{key} has a line. Assign its speaker and an audible mode")
    # Keep one cast and one edit clock. Only the local model's direction
    # request is split to fit its context on longer paragraph scripts.
    shots = {}
    size = count if count<=16 else 10
    if size<count:
        paragraphs = re.split(r"\n[ \t]*\n",story.strip())
        intro,action = paragraphs[:-count],paragraphs[-count:]
    for start in range(0,count,size):
        batch = keys[start:start+size]
        payload = request
        if size<count:
            payload = dict(request,shot_order=batch,
                           story="\n\n".join(intro+action[start:start+size]),
                           beats={k:request["beats"][k] for k in batch},
                           timed_lines={k:assigned[k] for k in batch})
            if start:
                payload["preceding_shot"] = {**shots[keys[start-1]],"line":assigned[keys[start-1]]}
            print(f"Directing shots {start+1} to {start+len(batch)} of {count}.",flush=True)
        schema = record(**{key:fields[key] for key in batch})
        shots.update(ask(instruction,json.dumps(payload,ensure_ascii=False),schema,seed,cache,
                         min(6250,350*len(batch)+280),lambda answer, keys=batch: check(answer,keys)))
    result=[]
    for index,key in enumerate(keys):
        s=dict(shots[key])
        s["line"]=assigned[key] if fixed_lines else clean(s["line"])
        if key in written:
            s.update(camera=written[key],camera_lock=True)
            if written[key]=="insert":
                s["visible"]=[]
                if s["line"] and s["mode"]!="radio":
                    s["mode"]="offscreen"
        if not s["line"]:
            s.update(mode="silent",speaker="none")
        else:
            if not matches and s["mode"]=="radio" and "radio" not in delivery_modes(s["opening"]+" "+s["action"]):
                s["mode"]="onscreen" if s["speaker"] in s["visible"] else "offscreen"
            if s["mode"]=="onscreen":
                s["visible"]=[s["speaker"]]
                if any(name!=s["speaker"] and re.search(r"\b"+re.escape(name)+r"\b",s["opening"],re.I) for name in names):
                    s["opening"]=f"{s['speaker']} faces the unseen listener in {s['place']}."
        if beats:
            s["stage_direction"] = beats[index].rstrip(", ")
            if marked and s["camera"]=="insert" and not s["line"]:
                s["visible"] = []
            # Some local planners echo the dialogue inside the description.
            # Only the authoritative line belongs in the H3 speech tokens.
            for field in (("opening","action") if s["line"] else ()):
                stripped = re.sub(r"""[‘'"“]?\s*"""+re.escape(s["line"])+r"""\s*['’"”]?""","",s[field],flags=re.I)
                s[field] = stripped.rstrip(" ,:") or f"{s['speaker']} speaks."
            if s["cue"]=="bell" and not re.search(r"\bbell\b",beats[index],re.I):
                s["cue"]="none"
        s["visible"]=list(dict.fromkeys(s["visible"]))
        result.append(s)
    if continuity is not None and not marked:
        cast["props"] = hand_props(story,result,continuity,seed,cache)
    return {**cast,"shots":result}
