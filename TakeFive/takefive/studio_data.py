"""The local editor reads the same manifests the launcher uses. It doesn't maintain another film."""
from pathlib import Path
import re
from types import SimpleNamespace

from . import casting, projects, stage_edits, story_audio, voices
from .casting import read_json
from .script import ROOT, digest

LIBRARY = ROOT/"output"/"actors"


def optional(folder,name,default):
    path = folder/(name+".json")
    return read_json(path) if path.is_file() else default


def project_key(folder):
    return folder.relative_to(projects.PROJECTS).as_posix()


def lookup(key):
    if not isinstance(key,str) or not re.fullmatch(r"[a-z0-9_-]+/e\d{2,4}/[a-z0-9_-]+",key):
        raise ValueError("Choose a production in the library")
    folder = projects.check_folder(projects.PROJECTS/key)
    return folder,projects.open_project(folder)


def revision(folder,info,version="latest"):
    rev=projects.revision(folder,info,version)
    if not rev.is_relative_to((ROOT/"output"/"series").resolve()):
        raise ValueError("This source is external. Open it with the command line launcher.")
    return rev


def token(folder,info):
    return digest(info,projects.working_copy(folder))


def fresh(key,expected):
    folder,info=lookup(key)
    if token(folder,info)!=expected:
        raise ValueError("This project has changed on disk. Reopen it before saving.")
    return folder,info


def library(media):
    projects_list=[]
    actors=[]
    for item in projects.PROJECTS.glob("*/e*/cut-*/TakeFive.json"):
        try:
            folder=item.parent
            info=projects.open_project(folder)
            projects_list.append(dict(key=project_key(folder),title=info["title"],phase=info["phase"],
                                      published=bool(info.get("published")),id=info["id"],changed=item.stat().st_mtime))
        except (ValueError,KeyError,OSError,TypeError):
            continue
    for item in LIBRARY.glob("*/current.json"):
        try:
            version,info,picture=casting.load_actor(LIBRARY,item.parent.name)
            actors.append(dict(id=version,voice=info["voice"],appearance=info["appearance"],portrait=media(picture)))
        except (ValueError,KeyError,OSError,TypeError):
            continue
    return dict(projects=sorted(projects_list,key=lambda q:q["changed"],reverse=True),
                cast=sorted(actors,key=lambda q:q["id"]),voices=sorted(story_audio.VOICES),
                cues=story_audio.CUES,gestures=stage_edits.GESTURES,views=stage_edits.VIEWS,moves=stage_edits.MOVES)


def costs(rev):
    from .review import recorded_stages, selected_concerns
    run=optional(rev,"run",{})
    prod=optional(rev,"production",{})
    evidence=prod.get("evidence",{})
    allowance=optional(rev,"allowance",{})
    fees={}
    for entry in evidence.get("decisions",[]):
        rec=entry.get("receipt",{})
        fees[rec.get("id") or entry.get("request")]=rec.get("usage",{}).get("cost")
    usd=sum(fees.values()) if fees and all(isinstance(v,(int,float)) for v in fees.values()) else None
    return dict(provider=evidence.get("provider"),receipt_usd=usd,seconds=run.get("seconds_to_render"),
                recorded_stages=recorded_stages(rev),
                board_wh=run.get("gpu_board_wh"),peak_mib=run.get("peak_board_mib"),
                local_seconds=allowance.get("seconds"),limit=allowance.get("seconds_limit"),
                corrections=allowance.get("corrections",[]),sync=run.get("lip_sync"),
                selected_concerns=selected_concerns(optional(rev,"take-selection",{})) if run else [],
                flags=run.get("review_flags",[]) if run else optional(rev,"review-flags",[]))


def history(folder,info,media):
    from .handles import published_timing
    rows={}
    for row in (info.get("origin"),*info.get("history",[]),info.get("published")):
        if row is None:
            continue
        try:
            rev=revision(folder,{"latest":row})
            if (rev/"run.json").is_file() and (rev/"film.mp4").is_file():
                rows[rev.name]=dict(id=rev.name,movie=media(rev/"film.mp4"),
                                    timing=published_timing(rev))
        except (OSError,KeyError,ValueError):
            continue
    return list(rows.values())


def read(key,media):
    folder,info=lookup(key)
    rev=revision(folder,info)
    origin=revision(folder,info,"origin")
    plan=read_json(rev/"director.json")
    production=plan.get("production",{})
    timing=read_json(rev/"render.json")["timing"]
    stage=optional(rev,"blocking",{})
    blocking={s["id"]:s for s in stage.get("shots",[])}
    photos=optional(rev,"opening-frames",{}).get("shots",{})
    motion=optional(rev,"motion",{}).get("shots",{})
    selection=optional(rev,"take-selection",{})
    handles=optional(rev,"handles",{})
    dialogue=optional(rev,"dialogue",[])
    effects=optional(rev,"effects",[])
    contacts={c["shot"]:c for c in optional(rev,"contacts",[])}
    review=optional(rev,"performance-review",{})
    cards=[]
    def photo(name):
        if re.fullmatch(r"[a-z0-9_-]+",name):
            return media(rev/"looks"/(name+".png"))
    for i,s in enumerate(plan["shots"]):
        name=s["id"]
        staged=blocking.get(name,{})
        words=[]
        for line in s["lines"]:
            event=next((q for q in dialogue if q["id"]==line["id"]),line)
            words.append(dict(event,audio=media(rev/"voices"/(line["id"]+".wav"))))
        take=motion.get(name,{})
        opening=photos.get(name,{})
        ending=photos.get("end_"+name,{})
        attempts=selection.get("attempts",{}).get(name,[])
        index=selection.get("selected",{}).get(name,0)
        selected=attempts[index] if attempts else {}
        inspection=review.get("shots",{}).get(name,{})
        cards.append(dict(id=name,beat=s["beat_id"],action=s["action"],place=s["place"],
                          start=timing["starts"][i],frames=timing["lengths"][i],lines=words,
                          visible=s.get("visible",[]),wardrobe=s.get("costumes",s.get("wardrobe",{})),
                          partner=s.get("partner"),props=s.get("props",{}),camera=staged.get("camera",s.get("direction",{})),
                          effects=[c for c in effects if c["shot"]==name],cue=s.get("cue"),contact=contacts.get(name),
                          physical=staged.get("physical",{}),still=photo(name),end=photo("end_"+name),
                          guide=photo("blocking_"+name),guideEnd=photo("blocking_end_"+name),
                          guideMovie=media(rev/"blocking"/"guides"/(name+".mp4")),
                          comparison=inspection.get("observed"),evidence=media(rev/"visual"/(name+".jpg")),
                          opening=opening,ending=ending,motion=take,seed=selected.get("seed"),
                          take=selected.get("sha256"),handles=handles.get(name,{}),attempts=len(attempts)))
    people={n:dict(p,picture=photo(p.get("portrait",""))) for n,p in plan["state"]["people"].items()}
    fixtures={name:dict(xy=f["xy"],form=f["form"],label=f.get("label"),size=f["size"])
              for name,f in production.get("room",{}).get("fixtures",{}).items()}
    props={name:dict(appearance=p["appearance"],anchors=p["model"]["anchors"],size=p["model"]["size"],
                     asset=p.get("asset"),owner=plan["state"]["props"][name].get("owner"),
                     picture=photo("prop_"+projects.tag(name))) for name,p in production.get("set",{}).get("objects",{}).items()}
    latest=info.get("published",{}).get("path")
    published=revision(folder,info,"published") if latest else None
    return dict(key=key,id=info["id"],title=info["title"],series=info["series"],episode=info["episode"],
                phase=info["phase"],settings=info["settings"],token=token(folder,info),edits=info["edits"],
                prior=Path(info["previous"]["path"]).name if info.get("previous") else None,
                origin=origin.name,latest=rev.name,previous_cuts=history(folder,info,media),
                pending=projects.edit_key(folder,info)!=info["saved_key"],manual=projects.changed_stage(folder,info),
                published=published.name if published else None,layout=media(folder/"layout.html"),
                floor=media(folder/"layout.json"),stage=(folder/"stage.blend").is_file(),
                movie=media(folder/"film.mp4") if published else None,rehearsal=media(folder/"rehearsal.mp4"),
                audio=media(folder/"mix.wav"),source=(folder/"source.txt").read_text(encoding="utf-8-sig"),
                original=(origin/"input.txt").read_text(encoding="utf-8-sig"),timing=timing,shots=cards,
                costs=costs(rev),movie_costs=costs(published) if published and published!=rev else None,
                checked=review.get("status","not run"),people=people,fixtures=fixtures,objects=props,
                canSaveActor=(rev/"continuity.json").is_file())


def save(data,uploads):
    from generation import project_edits as controls
    folder,info=fresh(data["key"],data["token"])
    args=SimpleNamespace(library=LIBRARY,forget_edit=[])
    for change in data["changes"]:
        field,target=change["field"],change["target"]
        if field not in controls.FIELDS or not isinstance(target,str) or "=" in target:
            raise ValueError("Choose a control and one of its targets")
        if change.get("remove"):
            args.forget_edit.append(field+"="+target)
            continue
        value=change["value"]
        if field in controls.FILES:
            if value not in uploads:
                raise ValueError("Choose the file again to import it")
            value=str(uploads[value])
        if not isinstance(value,str):
            raise ValueError("Write a value for this change")
        item=target+("@" if field=="keep" else "=")+value
        setattr(args,field,[*getattr(args,field,[]),item])
    return controls.edit(folder,info,args)


def audition(data,cache):
    text,voice=data["text"].strip(),data["voice"]
    if voice not in story_audio.VOICES or not 0<len(text)<=460:
        raise ValueError("Choose a voice and up to 460 characters")
    cache.mkdir(exist_ok=True,parents=True)
    heard=voices.kokoro_text(text) if voice in voices.ENGLISH else text
    sample=cache/(digest(heard,voice,voices.signature())+".wav")
    if not sample.is_file():
        with voices.studio() as speak:
            wav=story_audio.performance(dict(id="test",voice=voice,text=text),cache,None,speak)
        story_audio.save_wav(sample,wav)
    return sample
