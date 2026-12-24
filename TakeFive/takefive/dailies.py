"""Render a local review page from the same receipts used by production."""
from html import escape
import os
from pathlib import Path
import re
from string import Template
from urllib.parse import quote

from .casting import read_json
from .production import staging
from .script import digest


def h(value):
    return escape(str(value),quote=True)


def url(project, path):
    return quote(Path(os.path.relpath(path,project)).as_posix(),safe="/.-_")


def review_path(project, movie):
    """A rehearsal and its finished preview can share the same revision."""
    return project/("rehearsal.html" if movie==project/"blocking/preview.mp4" else "review.html")


def watch_link(project, movie, video):
    """Keep a relative link to this revision beside the verified viewing copy."""
    from .finishing import checksum
    target = review_path(project,movie)
    if (video.suffix.lower()!=".mp4" or not target.is_file() or
            not video.is_file() or checksum(video)!=checksum(movie)):
        raise ValueError("Choose the matching Watch movie for this review")
    link = video.with_suffix(".html")
    stamp = '<!doctype html><html lang="en"><meta charset="utf-8"><title>TakeFive review</title>'
    if link.exists() and not link.read_bytes().startswith(stamp.encode("utf8")):
        raise ValueError(f"Another file already uses the review link path {link}")
    href = h(url(video.parent,target))
    page = (f'{stamp}<meta http-equiv="refresh" content="0;url={href}">'
            f'<a href="{href}">Review {h(video.stem)} in TakeFive</a></html>')
    with staging(link.parent) as temp:
        (temp/link.name).write_text(page,encoding="utf8")
        os.replace(temp/link.name,link)
    return link


def raw_take(selection, index, name, expected, project=None):
    """Do not link a stale or unrelated clip from an old receipt."""
    from .reuse import checked_take
    return checked_take(selection,index,name,expected,project or Path.cwd())


def evidence(inspection, shot):
    speech = inspection.get("dialogue",{})
    cam = inspection.get("camera",speech.get("camera",{}))
    warnings = list(inspection.get("review",[]))
    for kind in ("black","frozen","possible_cuts"):
        if inspection.get(kind):
            warnings.append(kind.replace("_"," "))
    if speech.get("speech_warning"):
        warnings.append(speech["speech_warning"])
    if cam.get("inspect"):
        warnings.append(cam["inspect"])
    if speech.get("multiple_faces",0)>=4 and len(shot["visible"])==1:
        warnings.append("check extra face")
    if len(shot["visible"])==2 and "multiple_faces" in speech and not speech["multiple_faces"]:
        warnings.append("check two-shot")
    facts = []
    if any(l["mode"]=="onscreen" for l in shot["lines"]):
        if "speech_span" in speech:
            facts.append(f'Mouth range {speech["speech_span"]:.2f}')
        else:
            facts.append("Mouth range unavailable")
        if "mouth_lag_frames" in speech:
            lag = speech["mouth_lag_frames"]
            facts.append(f'Lag estimate {lag:+d}f · peak {speech["peak"]:.2f}')
            if abs(lag)>3:
                warnings.append("watch sync")
    if "end" in cam:
        facts.append(f'Scale {cam["end"]-1:+.1%} · corners {cam["corner_delta_p90"]:.1f}')
    elif cam.get("warning"):
        facts.append(cam["warning"])
    if "changed_area_p90" in cam:
        facts.append(f'Area changed from still, 90th percentile {cam["changed_area_p90"]:.1%}')
    return facts,list(dict.fromkeys(warnings))


def prop_details(project, state, shot, samples, warnings):
    """Report what was staged, with direct links to both kinds of reference."""
    from .prop_photos import reference, photo
    inventory = shot.get("objects",{})
    rows = []
    for key, obj in inventory.items():
        end = obj["end"]
        prop = state["props"][key]
        pictures = []
        seen = set()
        for pose in (obj["start"],end):
            if pose["asset"] in seen:
                continue
            seen.add(pose["asset"])
            for kind,ref in (("Blender",reference(prop,pose)),("Photo",photo(key,prop,pose))):
                if (project/"looks"/(ref+".png")).is_file():
                    pictures.append(f'<a href="looks/{ref}.png" target="_blank"><img width="70" height="70" '
                                    f'loading="lazy" src="looks/{ref}.png" alt="{h(pose["asset"])}"> {kind}</a>')
        def position(pose):
            if pose["holder"]:
                return pose["holder"]+" ("+pose["hand"]+")"
            return pose["support"]+"."+pose["surface"]+" "+pose["side"]
        start = obj["start"]
        place = position(end)
        if start!=end:
            place = position(start)+" → "+place
        framed = []
        for sample in samples or []:
            point = sample.get("objects",{}).get(key)
            framed.append(bool(point and 0<point[0]<1 and 0<point[1]<1 and point[2]>0))
        if framed and not all(framed):
            if key in shot["props"]:
                warnings.append(f"Check @{key} framing")
            else:
                place += " · off camera" if not any(framed) else " · partial view"
        label = end["asset"] if end["asset"]==start["asset"] else start["asset"]+" → "+end["asset"]
        origin = "writer" if end["source"]=="writer" else "auto · "+end["source"]
        # Copying the end model into an Asset line would start an opening
        # action with the lid already up. Show the two instructions separately.
        controls = [f"Asset {key}: {start['asset']}"]
        notes = shot.get("prop_notes",{}).get(key,{})
        if target := notes.get("place"):
            controls.append(f"Place {key}: {target['support']}.{target['surface']} {target['side']}")
        if notes.get("holder"):
            controls.append(f"Holder {key}: {notes['holder']}")
        if start["asset"]!=end["asset"] or "state" in notes:
            controls.append(f"State {key}: {end['asset']}")
        cues = "<br>".join(f"<code>{h(c)}</code>" for c in controls)
        rows.append(f'<p><b>@{h(key)}</b> · {h(label)} · {h(origin)} · {h(obj["interaction"])}<br>'
                    f'{h(place)}<br>{" ".join(pictures)}<br>{cues}</p>')
    if not rows:
        return ""
    return f'<details><summary>Props and continuity ({len(rows)})</summary>{"".join(rows)}</details>'


def write(project, movie=None, *, selectors=None):
    project = Path(project).resolve()
    def optional(name):
        path = project/name
        return read_json(path) if path.is_file() else {}
    run = optional("run.json")
    plan = read_json(project/"director.json")
    shots = read_json(project/"scene.json")["shots"]
    clock = read_json(project/"render.json")["timing"]
    selection = optional("take-selection.json")
    changes = optional("changes.json").get("shots",{})
    timeline = optional("blocking/timeline.json")
    guides = optional("blocking/guides.json").get("shots",{})
    rooms = optional("blocking.json").get("sets",{})
    decisions = plan.get("scene_direction",{}).get("decisions",{})
    motion = optional("motion.json").get("shots",{})
    openings = optional("visible-faces.json")
    retained = set(optional("extension.json").get("retained_shots",[]))
    state = optional("continuity.json") or plan["state"]
    events = {r["id"]:r for r in optional("dialogue.json")}
    draft = project/"blocking/preview.mp4"
    movie = Path(movie).resolve() if movie else project/"film.mp4"
    target = review_path(project,movie)
    if not movie.is_relative_to(project) or not movie.is_file():
        movie = draft
    if movie!=draft and (project/"cut-timing.json").exists():
        clock=read_json(project/"cut-timing.json")
    if not movie.is_file():
        raise ValueError("Build the Blender rehearsal before reviewing the cuts")
    sections,nav = [],[]
    attention = 0
    for shot,start,length in zip(shots,clock["starts"],clock["lengths"],strict=True):
        name = shot["id"]
        if not re.fullmatch(r"shot\d+",name):
            raise ValueError("Invalid shot in the episode review")
        beat = shot.get("beat_id","")
        label = name if not beat or beat.startswith("auto.") else beat
        chosen = selection.get("selected",{}).get(name)
        rows = selection.get("attempts",{}).get(name,[])
        take = rows[chosen] if chosen is not None else {}
        planned_model = motion.get(name,{}).get("model","ref2va")
        model = take.get("model",planned_model)
        details = [shot["place"],rooms.get(shot["place"],{}).get("kit",""),
                   shot.get("coverage") or shot["camera"],
                   "previous edit" if name in retained else model]
        links = []
        covers = timeline.get(name,{}).get("projection")
        people = covers[1]["people"] if covers else {}
        details += [f'{n} {b["yaw_deg"]:+.0f}°' for n,b in people.items() if "yaw_deg" in b and n in shot["visible"]]
        if motion.get(name,{}).get("refmod"):
            details.append("RefMod")
        for ref in motion.get(name,{}).get("cast",[]):
            if re.fullmatch(r"(?:angle|look)_[a-z0-9_-]+",ref) and (project/"looks"/(ref+".png")).is_file():
                links.append(f'<a href="looks/{ref}.png" target="_blank">Wardrobe</a>')
        details += [f'@{key} → {holder or "unassigned"}' for key,holder in shot.get("props",{}).items()]
        lines = []
        for line in shot["lines"]:
            row = events.get(line["id"],{})
            suffix = ""
            if "cut_sample" in row:
                at = (row["at_sample"]+row["cut_sample"])/48000
                suffix = f' · cut at {at:.2f}s · {row.get("cut_method","estimated")}'
            voice = "voices/"+line["id"]+".wav"
            lines.append(f'<p><a href="{quote(voice)}" target="_blank">{h(line["speaker"])}</a> '
                         f'<small>{h(line["voice"])} · {h(line["mode"]+suffix)}</small><br>{h(line["text"])}</p>')
        warnings,figures = [],[]
        props_html = prop_details(project,state,shot,covers,warnings)
        for message in plan.get("prop_direction",{}).get("warnings",[]):
            if name==shots[0]["id"] or any(key in message for key in shot["props"]):
                warnings.append(message)
        for tag,caption in ((name,"Opening"),("end_"+name,"End")):
            if (project/"looks"/(tag+".png")).is_file():
                figures.append(f'<a href="looks/{tag}.png" target="_blank"><img loading="lazy" src="looks/{tag}.png" alt="{caption} frame">{caption}</a>')
        guide = guides.get(name,{}).get("picture")
        if guide:
            path = (project/"blocking"/guide).resolve()
            if path.is_relative_to(project) and path.is_file():
                links.append(f'<a target="_blank" href="{url(project,path)}">Blender</a>')
        facts,flags = evidence(take.get("inspection",{}),shot)
        if chosen==1 and model=="fl2va" and planned_model=="ref2va":
            facts.append("H3 retried from the photo and voice after a bright patch in the mouth")
        warnings.extend(flags)
        if warning := openings.get(name,{}).get("warning"):
            warnings.append(warning)
        if take:
            facts.insert(0,f'{take["source"]} · {take["seconds"]:.1f}s')
        for i,row in enumerate(rows):
            path = raw_take(selection,i,name,row["sha256"],project)
            if path:
                links.append(f'<a target="_blank" href="{url(project,path)}">Take {i+1}{" ✓" if i==chosen else ""}</a>')
        warning = " · ".join(warnings)
        attention += bool(warning)
        cls = ' class="flag"' if warning else ""
        nav.append(f'<a href="#{name}"{cls}>{name[4:]}</a>')
        seed = int(digest("review",name,take.get("seed"))[:8],16)
        notes = decisions.get(name,{})
        why = ", ".join(changes.get(name,{}).get("why",[]))
        controls = ""
        if not shot.get("planned_duration"):
            controls = (f'<p>In your original script, add or replace one line in this shot. '
                        f'Change the motion to keep the photo, or change the opening to restage.</p>'
                        f'<code>Motion seed: {seed}</code><code>Opening seed: {seed}</code>')
        controls += (f'<p>Append one option to the episode command to try new movement or a new opening.</p>'
                     f'<code>--retake {h(label)}={seed}</code><code>--restage {h(label)}={seed}</code>')
        if model=="fl2va" and planned_model=="ref2va":
            controls += (f'<p>This option starts the shot with the photo and voice.</p>'
                         f'<code>--guide {h(label)}=off</code>')
        if name in retained:
            controls = '<p>This shot comes from the preceding edit. Revise it in the original scene.</p>'
        elif run and take.get("sha256"):
            controls += (f'<p>Keep this performance from this revision when changing other beats.</p>'
                         f'<code>--keep {h(label)}@{h(project.name)}</code>'
                         f'<p>Selected take SHA-256 for framing</p><code>{h(take["sha256"])}</code>')
        sections.append(f'''<article id="{name}"{cls}>
<div class="head"><h2>{name[4:]} &nbsp; {h(label if label!=name else shot["place"])}</h2>
<button data-start="{start/24:.6f}" data-end="{(start+length)/24:.6f}">Play {start/24:.2f}–{(start+length)/24:.2f}s</button></div>
<small>{h(" · ".join(str(x) for x in details if x))}</small>
<div class="row"><div class="pictures">{"".join(figures)}</div><div class="text">
<strong>{h(warning)}</strong><p>{h(shot["action"])}</p>{"".join(lines)}
<small>{h(" · ".join(facts))}</small><p class="links">{" ".join(links)}</p></div></div>
{props_html}
<details><summary>Direction and revision controls</summary>
<p>{h(notes.get("reason","Written blocking"))} {h(shot.get("fallback",""))}</p>
<p>{h(why or "No recorded change")}</p>
{controls}</details></article>''')
    cast = []
    for role,person in state["people"].items():
        tag = person.get("portrait","")
        if re.fullmatch(r"[a-z0-9_-]+",tag) and (project/"looks"/(tag+".png")).is_file():
            group = []
            for side,key in [("left",person.get("views",{}).get("left")),("front",tag),
                             ("right",person.get("views",{}).get("right"))]:
                if key and re.fullmatch(r"[a-z0-9_-]+",key) and (project/"looks"/(key+".png")).is_file():
                    group.append(f'<a target="_blank" href="looks/{key}.png" title="{h(role)} {side}">'
                                 f'<img src="looks/{key}.png" alt="{h(role)} {side}"></a>')
            cast.append(f'<div><div class="portraits">{"".join(group)}</div>'
                        f'{h(role)}<br><small>{h(person["voice"])}</small></div>')
    if selectors:
        lines = "".join(f'<code>Actor {h(role)}: {h(selector)}</code>' for role,selector in selectors.items())
        cast.append('<details><summary>Cast someone in a new show</summary>'
                    '<p>Copy a line to the top of your new script. Change the role name. '
                    'Keep the actor ID for the same face and voice. Describe the new outfit in prose, '
                    'or use a Wardrobe line in a screenplay.</p>'
                    f'{lines}</details>')
    header = "Rehearsal" if movie==draft else "Episode"
    cost = " · ".join(f"{run[k]} {label}" for k,label in (("seconds_to_render","s render"),("gpu_board_wh","Wh GPU"),
                     ("peak_board_mib","MiB peak")) if run.get(k) is not None)
    html = Template(Path(__file__).with_name("dailies.html").read_text(encoding="utf8")).substitute(
        title=h(plan["title"]),version=h(project.name),summary=h(f'{len(shots)} shots · {clock["frames"]/24:.2f}s · {attention} automatic flag{"s" if attention!=1 else ""}'),
        movie=url(project,movie),draft=url(project,draft),nav="".join(nav),shots="".join(sections),
        actors="".join(cast),cost=h(cost),header=header)
    with staging(project) as temp:
        (temp/target.name).write_text(html,encoding="utf8")
        os.replace(temp/target.name,target)
    return target


if __name__=="__main__":
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("revision",type=Path)
    args = cli.parse_args()
    print(write(args.revision))
