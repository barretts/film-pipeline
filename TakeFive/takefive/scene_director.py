"""Compile constrained scene decisions into existing screenplay shots."""
from pathlib import Path
import json
import re
from .director import record, choice, TEXT
from .script import digest, WORK
from .screenplay import active_cast

SKILL = Path(__file__).with_name("scene-direction.md")
PERFORM = {
    "still":"Hold eye contact and breathe quietly.",
    "listen":"Listen, tilt the head slightly, then settle.",
    "lean":"Shift weight toward the other person, shoulders following.",
    "release":"Lower the hand from the collar and let the shoulders fall.",
    "down":"Drop the gaze briefly, then meet the other person's eyes.",
}
VIEWS = {"angled":"medium","shoulder":"medium","tight":"close","pair":"medium"}
LENS = {"wide":"35","insert":"41","medium":"42","close":"52"}
PACING = {"natural":"early","brisk":"tight","bridge":"across_cut","hold":"after_beat"}

def specification(plan):
    shots = plan["shots"]
    cast = list(plan["state"]["people"])
    groups = active_cast(shots)
    fields,beats,local = {},[],{}
    for i,s in enumerate(shots):
        key = s["id"]
        lines = s["lines"]
        solo = len(s["visible"])==1
        pair = len(groups[i])==2
        spoken = any(l["mode"]=="onscreen" for l in lines)
        fixed = s.get("camera_lock") or s["camera"]=="insert" or s.get("lens")
        coverage = ["written"]
        if solo and not fixed:
            coverage = ["angled","tight"]
            if pair and not s["props"] and spoken:
                coverage += ["shoulder"]
        if not fixed and len(s["visible"])==2 and pair and not spoken:
            coverage = ["pair"]
        responses = ["still"]
        if solo and not s["props"] and s["cue"]!="typing":
            responses += ["listen","lean","down"]
            if re.search(r"bow tie|collar",s["action"],re.I):
                responses.append("release")
        pacing = ["written"]
        if spoken and lines[-1]["delivery"]=="early":
            pacing = ["natural","brisk","hold"]
            if (not any(l["delivery"]=="across_cut" for b in shots for l in b["lines"])
                    and i+1<len(shots) and groups[i+1] is groups[i] and shots[i+1]["visible"] and lines[-1]["speaker"] not in shots[i+1]["visible"]):
                pacing.append("bridge")
        endings = ["written"] if s.get("end_frame_note") else ["free","pose"]
        if "release" in responses and not fixed:
            coverage = [v for v in coverage if v!="tight"]
            responses = ["release"]
        fields[key] = record(coverage=choice(coverage),response=choice(responses),
                             cue=choice(["before","speech","after"]),pacing=choice(pacing),
                             end=choice(endings),ending=TEXT,reason=TEXT)
        beat = {k:s.get(k) for k in ("id","place","visible","action","props","camera","lens","cue","end_frame_note")}
        beat["wardrobe"] = s["wardrobe"]
        if s.get("over"):
            beat.update(over=s["over"],foreground=s["foreground"])
        beat["duration"] = s.get("seconds")
        beat["lines"] = [{k:l[k] for k in ("id","speaker","text","mode","delivery","tone")} for l in lines]
        beats.append(beat)
        returning = any(b["visible"]==s["visible"] and groups[j] is groups[i] for j,b in enumerate(beats[:-1]))
        automatic = ("tight" if returning and "tight" in coverage else
                     "shoulder" if "shoulder" in coverage and not returning else coverage[0])
        local[key] = dict(coverage=automatic,
                          response="release" if "release" in responses else "still",cue="speech",
                          pacing=pacing[0],end=endings[0],ending=s["action"][:300],
                          reason="Hold the written action and preserve screen direction.")
    if not any(r["coverage"]=="shoulder" for r in local.values()):
        for k,spec in fields.items():
            if "shoulder" in spec["properties"]["coverage"]["enum"]:
                local[k]["coverage"] = "shoulder"
                break
    scene = dict(cast=cast,places=plan["state"]["places"],beats=beats)
    return scene,record(**fields),local

def review(answer,schema):
    from steering.openrouter_client import check_shape
    check_shape(answer,schema)
    for name,r in answer.items():
        if len(r["reason"].split())<3 or (r["end"]=="pose" and len(r["ending"].split())<3) or any(len(r[k])>420 for k in ("reason","ending")):
            raise ValueError(f"{name} needs concise motivation and end pose")
    available = sum("shoulder" in spec["properties"]["coverage"]["enum"] for spec in schema["properties"].values())
    if available>=3 and not any(r["coverage"]=="shoulder" for r in answer.values()):
        raise ValueError("Include an over-the-shoulder angle for one exchange")
    if sum(r["pacing"]=="bridge" for r in answer.values())>1:
        raise ValueError("Use at most one dialogue bridge")

def beat_dependencies(plan,scene,schema,*,legacy=False):
    """Include neighboring staging and the latest physical state for returning actors."""
    state = plan["state"]
    keys,marks = {},{}
    groups = active_cast(plan["shots"])
    def stable(row):
        return {k:v for k,v in row.items() if k!="id"}
    def content(b):
        return {**stable(b),"lines":[stable(l) for l in b["lines"]]}
    def neighbor(b):
        value = content(b)
        # Repeating the opening photo of an actor-free insert only changes
        # that render. Keep the existing neighbor key for a free endpoint.
        # The shot itself still records its exact ending in content(beat).
        if (b["camera"]=="insert" and not b["visible"] and
                (b.get("end_frame_note") or "").casefold()=="same"):
            value["end_frame_note"] = "free"
        return value
    for i,(beat,shot) in enumerate(zip(scene["beats"],plan["shots"],strict=True)):
        key = beat["id"]
        roles = list(beat["visible"])
        if shot.get("over"):
            roles.append(shot["over"])
        if "shoulder" in schema["properties"][key]["properties"]["coverage"]["enum"]:
            roles = scene["cast"] if legacy else groups[i]
        cast = {n:state["people"][n]["appearance"] for n in roles}
        carried = {n:marks.get((beat["place"],n)) for n in roles}
        props = {n:state["props"][n]["appearance"] for n in beat["props"]}
        adjacent = [b for b in scene["beats"][max(0,i-1):i+2] if b["place"]==beat["place"]]
        if legacy:
            keys[key] = digest(beat,schema["properties"][key],scene["places"][beat["place"]],
                               adjacent,cast,carried,props,shot["lines"])
        else:
            near = [neighbor(scene["beats"][j]) for j in range(max(0,i-1),min(i+2,len(groups))) if groups[i] is groups[j]]
            wardrobes = {n:shot.get("costumes",{}).get(n,state["people"][n]["wardrobe"]) for n in roles}
            keys[key] = digest(content(beat),schema["properties"][key],scene["places"][beat["place"]],
                               near,cast,carried,props,wardrobes,[stable(l) for l in shot["lines"]])
        for n in beat["visible"]:
            marks[beat["place"],n] = digest(beat["action"],beat["wardrobe"],beat["props"],
                                             beat["end_frame_note"],beat["lens"])
    return keys


def revise_saved(saved,keys,schema,local,identities=None,locked=()):
    prior = saved.get("dependencies")
    if not prior:
        raise ValueError("Replay the original script once to save per-shot dependencies")
    old = {beat:k for k,beat in saved.get("beats",{}).items()}
    match = {k:old.get(identities[k]) if old and identities else k for k in keys}
    # An explicit performance lock keeps the original direction when only
    # the context changes. Schema validation, keep_from and stage_kept still
    # check the shot, cast, recording and duration before any media is used.
    kept = {k for k in keys if (prior.get(match[k])==keys[k] or k in locked)
            and match[k] in saved["decisions"]}
    answer = {k:saved["decisions"][match[k]] if k in kept else local[k] for k in keys}
    # A changed beat may have supplied the only shoulder angle in the old cut.
    eligible = [k for k in keys if "shoulder" in schema["properties"][k]["properties"]["coverage"]["enum"]]
    if len(eligible)>=3 and not any(r["coverage"]=="shoulder" for r in answer.values()):
        target = next((k for k in eligible if k not in kept),None)
        if target:
            answer[target]["coverage"] = "shoulder"
    return answer,[k for k in keys if k not in kept]


def local_direction(scene,schema,answer,targets,skill,seed):
    """Direct finite windows. Each call can replace only the selected beats."""
    from copy import deepcopy
    from .director import ask
    result = dict(answer)
    index = {s["id"]:i for i,s in enumerate(scene["beats"])}
    for start in range(0,len(targets),8):
        calls = targets[start:start+8]
        request = record(**{name:deepcopy(schema["properties"][name]) for name in calls})
        # Reserve the one necessary reverse before generation. Do not rely on
        # a small model counting options across the whole scene in its head.
        choices = {name:spec["properties"] for name,spec in request["properties"].items()}
        eligible = [name for name,spec in schema["properties"].items()
                    if "shoulder" in spec["properties"]["coverage"]["enum"]]
        outside = [r for k,r in result.items() if k not in calls]
        if len(eligible)>=3 and not any(r["coverage"]=="shoulder" for r in outside):
            reverse = next((k for k in eligible if k in calls and result[k]["coverage"]=="shoulder"),
                           next((k for k in eligible if k in calls),None))
            if reverse:
                choices[reverse]["coverage"] = choice(["shoulder"])
        # Keep a single eligible bridge, preferring a silent reaction.
        bridges = [k for k,opt in choices.items() if "bridge" in opt["pacing"]["enum"]]
        if bridges and not any(r["pacing"]=="bridge" for r in outside):
            bridges.remove(next((k for k in bridges if not scene["beats"][index[k]+1]["lines"]),bridges[0]))
        for key in bridges:
            choices[key]["pacing"]["enum"].remove("bridge")
        # Show each changed shot and one neighbor on either side, even for disjoint edits.
        context = sorted({i for name in calls for i in (index[name]-1,index[name],index[name]+1)
                          if 0<=i<len(index)})
        neighbors = []
        for i in context:
            beat = scene["beats"][i]
            key = beat["id"]
            if key in calls:
                options = {field:r["enum"] for field,r in request["properties"][key]["properties"].items() if "enum" in r}
                neighbors.append({**beat,"choices":options})
            else:
                neighbors.append(dict(id=key,action=beat["action"],place=beat["place"],fixed=result[key]))
        places = {b["place"]:scene["places"][b["place"]]["appearance"] for b in neighbors}
        payload = dict(direct_only=calls,places=places,beats=neighbors)
        prompt = (skill+"\nReturn only the requested IDs, in order. Fixed neighbors are context only. "
                  "Every reason needs at least five words, even for a locked camera. "
                  "Choose free for speaking roles whenever available. Describe every pose ending in at least five words.")
        def validate(fragment):
            from steering.openrouter_client import check_shape
            check_shape(fragment,request)
            for name,row in fragment.items():
                beat = scene["beats"][index[name]]
                if row["end"]=="pose" and any(line["mode"]=="onscreen" for line in beat["lines"]):
                    # Small models can invent a reach across the set in a tight speaking single.
                    # Keep the scripted gesture and native audio. Written endpoints still win.
                    row["end"] = "free"
                    row["ending"] = PERFORM[row["response"]]
                if row["end"]=="pose":
                    # The last Blender frame is authoritative for a silent gesture. Ground its
                    # description in this beat, without introducing another character or prop.
                    row["ending"] = (beat["action"][:270]+" "+PERFORM[row["response"]]).strip()
                if len(row["reason"].split())<3:
                    row["reason"] = "Local coverage choice. "+PERFORM[row["response"]]
            review({**result,**fragment},schema)
        fragment = ask(prompt,json.dumps(payload,ensure_ascii=False,separators=(",",":")),request,seed+start,
                       WORK/"local-scene-notes",max(550,len(calls)*190),validate)
        result.update(fragment)
    return result


def short_insert(shot):
    """Recognize a silent detail at rest in the prose planner's shortest slot."""
    if (not shot.get("planned_duration") or shot["seconds"]!=5 or shot["camera"]!="insert"
            or shot.get("lens") or shot.get("end_frame_note")
            or shot["visible"] or shot["lines"] or len(shot["props"])!=1 or shot["cue"]!="none"):
        return False
    action = shot.get("stage_direction") or shot["action"]
    if re.search(r"\b(?:hands?|fingers?|holds?|lingers?|slow\w*|seconds?|then|until|slides?|moves?|"
                 r"pans?|dolly|push(?:es)?|pulls?|tilts?|tracks?|zooms?|handheld)\b",action,re.I):
        return False
    return bool(re.search(r"\b(?:lies?|lying|sits?|rests?|stationary|motionless|at rest)\b",action,re.I))


def direct(plan,args):
    scene,schema,local = specification(plan)
    skill = SKILL.read_text(encoding="utf8")
    signature = digest(scene,schema)
    keys = beat_dependencies(plan,scene,schema)
    identities = {s["id"]:s.get("beat_id",s["id"]) for s in plan["shots"]}
    groups = active_cast(plan["shots"])
    revised = []
    model,receipt = "local",None
    if getattr(args,"reuse_unchanged",False) and not args.reuse_direction:
        raise ValueError("--reuse-unchanged requires --reuse-direction")
    if args.reuse_direction:
        saved = json.loads(args.reuse_direction.read_text(encoding="utf8"))["scene_direction"]
        old = saved.get("version",1)==1
        expected = beat_dependencies(plan,scene,schema,legacy=True) if old else keys
        if getattr(args,"reuse_unchanged",False):
            answer,revised = revise_saved(saved,expected,schema,local,identities,getattr(args,"keep",()))
            print("Local revision of",", ".join(revised) or "no shots",flush=True)
        else:
            if saved["input"]!=signature or saved.get("dependencies",expected)!=expected:
                raise ValueError("Scene changed. Use --reuse-unchanged or replan.")
            answer = saved["decisions"]
        model = "saved"
        if old or saved.get("legacy_seeds"):
            plan["legacy_seeds"] = True
    elif args.director_model and args.director_model!="local":
        from steering.openrouter_client import CloudPlanner,OpenRouter
        model = args.director_model
        director = CloudPlanner(OpenRouter(args.director_key_file),model)
        text = json.dumps(scene,ensure_ascii=False)
        for attempt in range(2):
            try:
                answer = director.ask(skill,text,schema,args.seed,WORK/"camera-notes",max(2048,len(scene["beats"])*240),
                                      lambda data:review(data,schema),budget=args.director_budget)
                break
            except ValueError as exc:
                if attempt or "incomplete or invalid plan" not in str(exc):
                    raise
                text += "\nCorrect this validation failure: "+str(exc)[:250]
        receipt = director.receipts[-1]
        print("Direction receipt",receipt["id"],receipt["usage"].get("cost"),flush=True)
    else:
        answer = local
    if args.director_model=="local":
        from .director import local_model, LAYERS
        if args.reuse_direction and not getattr(args,"reuse_unchanged",False):
            raise ValueError("Choose saved direction alone or add --reuse-unchanged for local revisions")
        targets = revised if args.reuse_direction else list(keys)
        if targets:
            try:
                answer = local_direction(scene,schema,answer,targets,skill,args.seed)
                model = "local/"+local_model().name
                receipt = dict(provider="local",layers=LAYERS.get(),beats=targets,usage={"cost":0})
            except ValueError as exc:
                if "could not compile the story after three attempts" not in str(exc):
                    raise
                print("Local model did not return valid direction. Keeping verified coverage rules.",flush=True)
                model = "rules after local validation failure"
    review(answer,schema)
    plan["scene_direction"] = dict(version=2,beats=identities,legacy_seeds=plan.get("legacy_seeds",False),
                                   skill=digest(skill),input=signature,model=model,
                                   decisions=answer,receipt=receipt,dependencies=keys,revised=revised)
    notes = {}
    for s,group in zip(plan["shots"],groups,strict=True):
        key = s["id"]
        row = answer[key]
        view = row["coverage"]
        focus = next(iter(s["visible"]),None)
        if view!="written":
            s["camera"] = VIEWS[view]
            s["coverage"] = view
            if len(group)==2:
                s["partner"] = next(n for n in group if n!=focus)
            if view=="pair":
                s["view"] = None
                s["countershot"] = False
            else:
                # A draft wide may have become a single after reverse_views
                # chose a wall for a later close-up of this same actor.
                room = plan["state"]["places"][s["place"]]
                saved_view = room.get("countershots",{}).get(focus)
                if not s.get("view") and saved_view and focus not in room.get("views",{}):
                    s.update(view=saved_view["view"],countershot=saved_view["designed"])
                s.setdefault("countershot",False)
        if row["pacing"]!="written":
            for line in s["lines"]:
                if line["delivery"]=="early":
                    line["delivery"] = PACING[row["pacing"]] if line is s["lines"][-1] else "tight"
        if view=="shoulder":
            person = plan["state"]["people"][s["partner"]]
            s["foreground"] = s.get("costumes",{}).get(s["partner"],person["wardrobe"]) or person["appearance"]
        ending = row["ending"]
        if not getattr(args,"classic_timing",False) and short_insert(s):
            # Keep the object in the shot. Use the same physical endpoint
            # as a writer's locked insert, with a top view for a flat lay.
            flat = re.search(r"\b(?:lying|lies?|rests?) flat\b",s.get("stage_direction") or s["action"],re.I)
            s.update(seconds=2,lens="locked overhead" if flat else "locked tripod",end_frame_note="same")
            ending = "Keep the object and camera fixed on the opening photograph."
        elif (row["end"]=="free" or (row["end"]=="pose" and
                any(line["delivery"]=="across_cut" for line in s["lines"]))):
            # Forcing a resting pose on a mid-line cut can suppress the last word.
            s["end_frame_note"] = "free"
        if focus and len(s["visible"])==1 and row["response"]!="still":
            s["performance"] = dict(response=row["response"],cue=row["cue"])
            if row["response"]=="release":
                s["opening"] = f"{focus} has one hand at the collar."
        notes[key] = dict(lens=LENS[s["camera"]],ending=ending)
    return notes

def shot_list(plan):
    lines = ["# Scene direction",""]
    if revised := plan["scene_direction"].get("revised"):
        lines.extend(["Replanned locally after script changes — "+", ".join(revised),""])
    for s in plan["shots"]:
        r = plan["scene_direction"]["decisions"][s["id"]]
        ids = ", ".join(l["id"] for l in s["lines"]) or "silent"
        override = s.get("end_frame_note","").lower()
        end = override if override in ("free","same") else r["end"]
        lines.append(f"- {s['id']} ({ids}) / {s.get('coverage',r['coverage'])} / {r['response']} {r['cue']} / {r['pacing']} / {end} — {r['reason']}")
    return "\n".join(lines)+"\n"
