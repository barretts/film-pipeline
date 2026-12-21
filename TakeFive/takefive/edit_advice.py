"""Turn a note on one selected shot into a preview of ordinary, explicit Studio controls."""
import math
from . import stage_edits
from .production_director import Producer,record,choice,items,TEXT


def note(shot,following,current):
    name=shot["id"]
    fields=["motion_prompt","photo_prompt","extend_seconds","lens"]
    if shot.get("physical"):
        fields+=["gesture","camera_view"]
    if len(shot["lines"])==1:
        fields+=["line","pause"]
    views=["close","medium","shoulder"] if shot["lines"] else list(stage_edits.VIEWS)
    line=shot["lines"][0] if len(shot["lines"])==1 else {}
    if not shot.get("props"):
        views=[v for v in views if v not in ("high-angle","detail")]
    context=dict(selected=name,action=shot["action"],visible=shot.get("visible",[]),
                 duration_seconds=round(shot["frames"]/24,3),next_action=following["action"] if following else None,
                 speaker=line.get("speaker"),words=line.get("text"),options=fields,views=views,
                 gestures=stage_edits.GESTURES,
                 current={f:current[f][name] for f in fields if name in current.get(f,{})})
    return context,fields,line


def proposal(row,following,current,result):
    """The proposal contains no paths, executable instructions, paid tools, run actions or project selectors."""
    from generation import project_edits
    context,fields,line=note(row,following,current)
    changes=[]
    warnings=[]
    name=row["id"]
    if result["intent"]!="edit":
        return dict(reason=result["reason"],intent=result["intent"],changes=[],warnings=[])
    for action in result["edits"]:
        field,value=action["control"],action["value"].strip()
        if field not in fields:
            raise ValueError("Use only the listed edit controls")
        target=line["id"] if field in ("line","pause") else name
        if field=="extend_seconds":
            extra=float(value)
            if not math.isfinite(extra) or abs(extra)>10 or abs(extra)<1/48:
                raise ValueError("Specify a nonzero change in seconds up to ten seconds")
            frames=round(extra*24)
            existing=current.get("cut_shift",{}).get(name,0)
            first=following.get("handles",{}).get("head",0) if following else 0
            last=row.get("handles",{}).get("tail",0)
            if following and -first<=existing+frames<=last:
                field,value="cut_shift",str(existing+frames)
                warnings.append("The cut fits the retained frames. Sound stays on its original clock.")
            else:
                field="hold"
                seconds=current.get("hold",{}).get(name,row["frames"]/24)
                value=str(round(seconds+frames/24,3))
                warnings.append("This changes shot duration. Expect a new take. Speech and movement can set a longer minimum.")
        elif field=="camera_view" and value not in context["views"]:
            raise ValueError("Choose a view appropriate for this shot")
        if any(c["field"]==field for c in changes):
            raise ValueError("Use each control once")
        if field in ("motion_prompt","photo_prompt") and name in current.get(field,{}):
            value=current[field][name].strip()+" "+value
        project_edits._value(field,value,None,None)
        changes.append(dict(field=field,target=target,value=value))
    if not changes:
        raise ValueError("Return a change or say why another shot is needed")
    if any(c["field"]!="cut_shift" for c in changes):
        warnings.append("Use Forecast before rendering. A performance or camera change can require a new full shot.")
    return dict(reason=result["reason"],intent="edit",changes=changes,warnings=warnings)


def suggest(film,target,request,*,producer=None):
    if not isinstance(request,str) or not 1<=len(request.strip())<=1000:
        raise ValueError("Describe one change in up to 1000 characters")
    shots=film["shots"]
    index=next((i for i,s in enumerate(shots) if s["id"]==target),None)
    if index is None:
        raise ValueError("Select an existing shot")
    selected=shots[index]
    following=shots[index+1] if index+1<len(shots) else None
    current=film["edits"]
    context,fields,_=note(selected,following,current)
    context["request"]=request.strip()
    prompt=("You advise an editor about ONE existing shot. Make the smallest changes that satisfy the request. "
            "Use edit for a supported change. Use new shot when the requested action or reaction has no suitable "
            "existing angle, direct for a new interpretation of the story, or clarify if unclear or unsupported. "
            "For these three return no edits and say what is missing. Never change dialogue unless explicitly requested. "
            "motion_prompt is a short concrete description of a visible performance, photo_prompt of the opening image. "
            "Keep movement natural. For a warmer reaction, use motion_prompt. extend_seconds is a signed decimal number "
            "of EXTRA seconds to hold the shot, never the final duration. Half a second is 0.5. lens is integer mm "
            "from 18 to 100. pause is seconds from 0 to 8. camera_view and gesture must use listed choices. "
            "line is the complete replacement spoken line. Supply values as strings. Keep reason short. "
            "Never supply paths, commands, settings for another shot or a new screenplay.")
    schema=record(intent=choice(["edit","new shot","direct","clarify"]),reason=TEXT,
                  edits=items(record(control=choice(fields),value=TEXT),0,4))
    def ask(model):
        def check(raw):
            proposal(selected,following,current,raw)
        result=model.ask("edit-note",prompt,context,schema,check,420)
        return proposal(selected,following,current,result)
    if producer:
        return ask(producer)
    with Producer("local") as local:
        if local.local:
            local.local.cpu=True
        return ask(local)
