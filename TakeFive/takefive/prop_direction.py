"""Small, constrained prop decisions for the existing rules, Qwen and cloud directors."""

from pathlib import Path
import json
import re
import subprocess

from steering.furniture import preferred_surface
from steering.openrouter_client import check_shape
from .director import choice, record
from .prop_library import catalog, family, SIDES
from .screenplay import names_in, active_cast, without_ids
from .script import WORK, digest

SKILL = Path(__file__).with_name("prop-direction.md")
ACTIONS = {
    "slide": r"slides?|push(?:es)? across|sliding",
    "handoff": r"hands?(?: over)?|handing(?: over)?|gives?|giving|passes|passing|presents?",
    "place": r"puts?(?: down)?|putting|sets?(?: down)?|setting|places?|placing|lays?|returns?|deposits?|leaves?",
    "lift": r"picks? up|picking up|takes?|taking|lifts?|lifting|grabs?|retrieves?|raises?|picks?",
    "carry": r"carries|carrying|walks? with",
    "hold": r"holds?|holding|clutches|grips?",
    "change": r"opens?|opening|unseals?|closes?|closing|shuts?|cuts?|flips?|turns? over",
    "rest": r"lies|rests?|sits?|stands?|remains?",
}
MOVES = {"lift", "carry", "hold", "handoff"}


def physical_words(shot):
    # A cut to a close-up of an open case neither cuts nor closes the case.
    text = without_ids(shot.get("stage_direction") or shot["action"])
    return re.sub(r"\b(?:close[- ]?up|close (?:shot|on|to)|cuts? (?:back )?to|"
                  r"opens? on|opening (?:shot|frame)|setting the scene)\b"," ",text,flags=re.I)


def intent(shot, name, people):
    """Only action text can authorize a transfer. Never infer one from dialogue."""
    text = physical_words(shot)
    label = re.sub("[-_]", " ", name)
    noun = re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", text, re.I)
    prefix = text[:noun.start()] if noun else text
    clause = re.split(r"[.;!?]", prefix)[-1]
    # The closest verb belongs to this object unless it is just a relative landmark.
    verbs = [(m.end(), action, m.start()) for action, pattern in ACTIONS.items()
             for m in re.finditer(r"\b(?:" + pattern + r")\b", clause, re.I)]
    action = max(verbs)[1] if verbs else "keep"
    # "June hands Eli the key" and "June hands the key to Eli" have the same giver.
    actors = names_in(clause[:max(verbs)[2]] if verbs else clause,people)
    giver = actors[-1] if actors else ""
    if not giver and not re.search(r"\b(?:to|towards?|from)\b",text,re.I):
        giver = next(iter(shot["visible"]),"")
    if noun and re.search(r"\b(?:beside|near|behind|under|alongside|on|onto|from|next to) (?:the )?$", clause, re.I):
        return "keep", "", ""
    if noun and action == "keep":
        tail = re.split(r"[.;!?]", text[noun.end():])[0]
        action = next((mode for mode, pattern in ACTIONS.items()
                       if re.match(r"\s+(?:" + pattern + r")\b", tail, re.I)), "keep")
        if re.search(r"\bturns? (?:the |his |her |their )?$",clause,re.I) and re.match(r"\s+over\b",tail,re.I):
            action = "change"
    recipient = next((p for p in names_in(text, people) if p != giver), "")
    if action == "handoff" and not recipient:
        action = "keep"
    return action, giver, recipient


def choices(plan):
    """Each decision sees its own short list, with identity fixed once cast."""
    db = catalog()
    state = plan["state"]
    assigned = {n: p["physical"]["asset"] for n, p in state["props"].items() if p.get("physical")}
    known = set()
    for shot, group in zip(plan["shots"], active_cast(plan["shots"]), strict=True):
        place = state["places"][shot["place"]]
        names = dict.fromkeys([*shot.get("prop_notes", {}), *shot["props"]])
        for name in names:
            prop = state["props"][name]
            notes = shot.get("prop_notes", {}).get(name, {})
            if "asset" in notes:
                assigned[name] = notes["asset"]
            fixed = assigned.get(name)
            if fixed:
                hits = [fixed]
            else:
                hits = db.candidates(name, prop["appearance"])
                if not hits and notes.get("state"):
                    hits = [family(notes["state"])[0]]
            if not hits:
                continue
            actors = list(dict.fromkeys([*group, *names_in(shot["action"], state["people"])]))
            action, giver, receiver = intent(shot, name, state["people"]) if name in shot["props"] else ("keep", "", "")
            target = receiver if action == "handoff" else giver if action in MOVES else ""
            if action in MOVES and not target:
                action = "keep"
            words = shot.get("stage_direction") or shot["action"]
            surface = preferred_surface(place["kit"], hits[0], words)
            if "place" in notes:
                p = notes["place"]
                surface = p["support"] + "." + p["surface"]
            surfaces = [surface]
            named_surface = re.search(r"\b(?:on|onto|at|across|from) (?:the |a )?"+
                                      re.escape(surface.split(".")[0].replace("_"," "))+r"\b",words,re.I)
            if surface=="dining_table.top" and re.search(r"\btable\b",words,re.I):
                named_surface = True
            if "place" not in notes and not named_surface:
                for host, obj in place["furniture"].items():
                    surfaces += [host+"."+s for s in db.get(obj["asset"])["surfaces_cm"]
                                 if host+"."+s != surface and not s.startswith("seat")]
            # A clear verb, an explicit state or a known model is binding.
            actions = [action]
            if action == "keep" and name in shot["props"] and actors and not notes and name not in known and not fixed:
                actions += ["rest", "hold", "carry"]
            after = [target or "unchanged"] if len(actions) == 1 else ["unchanged", *actors]
            sides = [notes["place"]["side"]] if "place" in notes else list(SIDES)
            states = ["same"]
            if notes.get("state"):
                states = [notes["state"]]
            elif action == "change":
                states = list(family(hits[0]))
                movement = physical_words(shot)
                if re.search(r"\b(?:opens?|opening|unseals?|cuts?)\b",movement,re.I):
                    states = states[-1:]
                elif re.search(r"\b(?:shuts?|closes?|closing)\b",movement,re.I):
                    states = states[:1]
                elif re.search(r"\b(?:flips?|turns?\b[^.;!?]*\bover)\b",movement,re.I):
                    # Respect a face-down starting model even on its first mention.
                    states = [states[0] if hits[0]==states[-1] else states[-1]]
                    if not fixed:
                        hits = hits[:1]
            # Batches are built before inference. Carry every unambiguous
            # transition forward, including across the six-decision boundary.
            if len(states)==1 and states[0]!="same":
                assigned[name] = states[0]
            shapes = hits if name not in known or "asset" in notes else ["same"]
            known.add(name)
            schema = record(asset=choice(shapes), surface=choice(surfaces), side=choice(sides),
                            interaction=choice(actions), holder=choice(after), state=choice(states))
            defaults = {k: v["enum"][0] for k, v in schema["properties"].items()}
            context = dict(name=name, description=prop["appearance"], location=shot["place"], action=words,
                           acting=giver, toward=receiver, returning=prop.get("physical",{}).get("holder"),
                           cast=actors, instructions=notes, available_surfaces=surfaces,
                           interactions=actions, possible_states=states,
                           candidates=[dict(id=k, name=db.get(k)["name"], tags=db.get(k)["tags"],
                                            size_cm=db.get(k)["size_cm"], anchors=list(db.get(k)["anchors_cm"]))
                                       for k in hits] if shapes != ["same"] else [],
                           suggested=defaults)
            yield shot, name, context, schema


def validate(answer, schema):
    check_shape(answer, schema)
    for row in answer.values():
        if (row["interaction"] in MOVES) != (row["holder"] != "unchanged"):
            raise ValueError("Name the actor for a held object. Otherwise use unchanged.")
        if row["asset"] != "same" and row["state"] != "same" and row["state"] not in family(row["asset"]):
            raise ValueError("State must belong to the same model family")


def propose(rows, model, args, skill):
    data = {f"p{i}": row[0] for i, row in enumerate(rows)}
    schema = record(**{f"p{i}": row[1] for i, row in enumerate(rows)})
    user = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    def check(answer):
        validate(answer, schema)
    tokens = 160 * len(rows) + 256
    if model == "local":
        from .director import ask
        result = ask(skill,user,schema,args.seed,WORK/"prop-notes",tokens,check,attempts=2)
        check(result)
        return result, dict(provider="local", usage=dict(cost=0))
    from steering.openrouter_client import CloudPlanner, OpenRouter
    client = CloudPlanner(OpenRouter(args.director_key_file), model)
    for attempt in range(2):
        try:
            result = client.ask(skill,user,schema,args.seed,WORK/"camera-notes",tokens,check,
                                budget=args.director_budget)
            check(result)
            return result, client.receipts[-1]
        except ValueError as exc:
            if attempt or "incomplete or invalid plan" not in str(exc):
                raise
            user += "\nCorrect the previous error: " + str(exc)[:200]


def direct_props(plan, args=None):
    model = getattr(args, "director_model", None) if getattr(args, "scene_director", False) else None
    reuse = getattr(args, "reuse_direction", None)
    old = json.loads(reuse.read_text("utf8")).get("prop_direction", {}) if reuse else {}
    skill = SKILL.read_text("utf8")
    report = dict(skill=digest(skill), decisions={}, receipts=[], warnings=[])
    decisions = report["decisions"]
    pending = []
    for shot, name, context, schema in choices(plan):
        key = shot["beat_id"]+"/"+name
        signature = digest(context, schema)
        record = dict(input=signature, source="rules", result=context["suggested"])
        decisions[key] = record
        saved = old.get("decisions", {}).get(key)
        if saved and saved.get("input") == signature:
            validate(dict(p=saved["result"]), {"type":"object","properties":{"p":schema}})
            record.update(source="saved", original=saved.get("original",saved["source"]), result=saved["result"])
        elif model and (not reuse or getattr(args,"reuse_unchanged",False)):
            pending.append((context, schema, record))
    for start in range(0, len(pending), 6):
        batch = pending[start:start+6]
        try:
            answer, receipt = propose(batch, model, args, skill)
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
            # A budget failure must not trigger a different paid request.
            report["warnings"].append(f"Using rule-based staging after {model} failed: {str(exc)[:200]}")
            break
        report["receipts"].append(receipt)
        for i, (_, _, record) in enumerate(batch):
            record.update(source=model,result=answer[f"p{i}"])
    if decisions:
        plan["prop_direction"] = report
    return decisions
