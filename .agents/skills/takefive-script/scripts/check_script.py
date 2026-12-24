"""Read TakeFive screenplay drafts in order without rendering or publishing continuity."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4] / "TakeFive"
sys.path.insert(0, str(ROOT))
from takefive.casting import load_actor, read_json
from takefive.prop_tracks import stage_objects
from takefive.screenplay import casting_notes, prose_input, screenplay


def check(path, prior, library):
    body, actors, portraits = casting_notes(path.read_text(encoding="utf-8-sig"))
    if prose_input(body, prior) is not None:
        raise ValueError("This is prose. Use Make-Film.cmd with --vertical --through plan for local interpretation.")
    cast = {}
    for role, selector in actors.items():
        _, person, _ = load_actor(library, selector)
        cast[role] = {k: person[k] for k in ("appearance", "voice")}
    plan = screenplay(body, prior, performers=cast)
    state = plan["state"]
    unknown = set(portraits) - {"all"} - state["people"].keys()
    if unknown:
        raise ValueError(f"Unknown portrait roles {sorted(unknown)}")
    if not plan["shots"]:
        raise ValueError("Add an action or line to the scene")
    stage_objects(plan)
    print(f"{path}  /  {plan['title']}  /  {len(plan['shots'])} shots")
    print("Cast", ", ".join(f"{n} ({p['voice']})" for n, p in state["people"].items()))
    for shot in plan["shots"]:
        over = " over " + shot["over"] if shot.get("over") else ""
        speech = ", ".join(f"{l['speaker']} {l['mode']}" +
                           (f" -> {l['cut_before']}" if "cut_before" in l else "")
                           for l in shot["lines"])
        guide = "blender" if plan.get("follow_blender") else shot.get("production", {}).get("guide", "auto")
        print(f"  {shot['beat_id']} / {shot['place']} / {shot['camera']}{over} / "
              f"{speech or 'silent'} / guide {guide}")
        for name, item in shot.get("objects", {}).items():
            if item["interaction"] != "keep":
                target = item["end"]
                print(f"    @{name} {item['interaction']} -> {target['holder'] or target['place']}")
    for name, prop in state["props"].items():
        pose = prop.get("physical", {})
        where = pose.get("holder") or ".".join(filter(None, (
            pose.get("place"), pose.get("support"), pose.get("surface"), pose.get("side")
        ))) or prop.get("owner") or "unplaced"
        print(f"  End @{name} / {pose.get('asset', 'unassigned')} / {where}")
    return state


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("scripts", nargs="+", type=Path, help="Screenplays in story order")
    cli.add_argument("--previous", type=Path, help="Prior completed revision's continuity.json")
    cli.add_argument("--library", type=Path, default=ROOT / "output" / "actors")
    args = cli.parse_args()
    source = args.previous
    try:
        state = read_json(source) if source else None
        for source in args.scripts:
            state = check(source, state, args.library)
    except (OSError, ValueError, KeyError, IndexError) as exc:
        cli.error(f"{source}: {exc}")
    print("Draft check only. Camera framing, speech timing and final continuity need rehearsal and review.")
