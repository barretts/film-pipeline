"""Bind the continuous room and performance to the measured audio clock for Blender."""
import re
from takefive.script import digest
from steering.blocking import validate


def costume(person):
    """Give the acting double the silhouette and colors in the approved cast card."""
    from steering.episode import color,skin_tone
    desc = person["appearance"]
    hair = next((s for s in re.split(r"[,.;]",desc.lower())
                 if re.search(r"\b(hair|locks|waves|braids|curls|bob|bun|bald|shaved|ponytail)\b",s)),"")
    long = bool(re.search(r"\b(long|shoulder.length|flowing|braids|ponytail)\b",hair))
    return dict(description=desc,coat=color(person["wardrobe"],"777980"),production=True,
                skin=skin_tone(desc),hair=color(hair,"422B24"),cap=None,bare_hands=True,
                bob=long or "bob" in hair,long_hair=long,bun="bun" in hair,
                shaved=bool(re.search(r"\b(bald|shaved)\b",hair)),
                glasses=bool(re.search(r"\b(eyeglasses|glasses|spectacles)\b",desc,re.I)),
                pants="385177",boots="302B2A")


def dress_cast(people,costumes):
    """Use the saved cut only while the corresponding garment is being worn."""
    notes={"short":"short sleeves ending above the elbows","long":"long sleeves down to the wrists",
           "sleeveless":"sleeveless with bare arms"}
    clothes=dict(costumes)
    sleeves={}
    for name,outfit in costumes.items():
        cut=people[name].get("wardrobe_sleeves",{}).get(outfit)
        if cut in notes:
            sleeves[name]=cut
            clothes[name]=f"{outfit}, {notes[cut]}"
    return clothes,sleeves


def stage_plan(plan,timing,events):
    from steering.episode import color
    production = plan["production"]
    spec = production["set"]
    state = plan["state"]
    place = production["cast"]["place"]
    cast = {name:costume(state["people"][name]) for name in spec["initial"]}
    objects = spec["objects"]
    props = {k:dict(appearance=p["appearance"],shade=p["model"]["color"]) for k,p in objects.items()}
    sets = {place:dict(kind="interior",kit="production",description=state["places"][place]["appearance"])}
    clips = {c["id"]:c for c in production["intervals"]}
    shots = []
    for shot,start,count in zip(plan["shots"],timing["starts"],timing["lengths"],strict=True):
        clip = clips[shot["interval"]]
        subject = clip["actor"]
        view = shot["direction"]["framing"]
        if view=="overhead":
            view="high-angle"
        dialogue = [row for row in events if row["shot"]==shot["id"]]
        actors = {}
        for role in cast:
            moving = role==subject and clip["metres"]>0
            acting = ("walk" if moving else "talk" if dialogue and role==subject else "listen")
            actors[role] = dict(action=acting,**{"from":"carry"},to="carry",face="carry",poses=[],
                                start_frame=0,end_frame=count-1)
        camera = dict(view=shot["camera"],lens=int(shot["direction"]["lens"]),framing=view,
                      focus=subject,move="track" if view=="follow" or view=="wide" and clip["metres"]>0 else "still")
        if shot["direction"].get("move"):
            camera["move"]=shot["direction"]["move"]
        if shot.get("coverage"):
            camera["coverage"] = shot["coverage"]
        if shot.get("partner"):
            camera["partner"] = shot["partner"]
        clothes,sleeves=dress_cast(state["people"],shot["costumes"])
        shots.append(dict(id=shot["id"],script=shot["action"],set=place,frames=count,camera=camera,
                          beat_id=shot["beat_id"],seed_id=shot["beat_id"],start=start,
                          source_frames=count,source_actors=digest(actors),actors=actors,dialogue=dialogue,
                          props=shot["props"],placement="world",use_guide=True,physical=clip,
                          costumes={k:color(v,cast[k]["coat"]) for k,v in shot["costumes"].items()},
                          clothes=clothes,**({"sleeves":sleeves,"outfit_names":shot["costumes"]} if sleeves else {}),
                          expected=list(dict.fromkeys([*shot["visible"],*([shot["partner"]] if shot.get("partner") else [])]))))
    stage = dict(version=1,title=plan["title"],width=216,height=384,fps=24,shots=shots,props=props,
                 cast=cast,sets=sets,world=dict(room=production["room"],objects=objects))
    from takefive.acting import prepare_contacts
    from takefive.sightlines import fit
    prepare_contacts(stage["world"],shots)
    for shot,choice in zip(shots,plan["shots"],strict=True):
        fit(stage["world"],shot,locked=bool(choice.get("manual_lens")))
    validate(stage)
    return stage
