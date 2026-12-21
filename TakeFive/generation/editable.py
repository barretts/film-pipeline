"""Normal launcher paths for creating and revisiting an editable production."""
from pathlib import Path
import re

from takefive import projects
from takefive.casting import read_json
from takefive.screenplay import tag
from takefive.script import ROOT


def options(cli):
    from project_edits import options as edit_options
    edit_options(cli)
    g = cli.add_argument_group("Editable productions")
    start = g.add_mutually_exclusive_group()
    start.add_argument("--editable", action="store_true", help="Make a new editable production from the text file")
    start.add_argument("--from-cut", type=Path, metavar="REVISION", help="Open an existing revision in a new production folder")
    start.add_argument("--project", type=Path, help="Open a saved production without running the director")
    g.add_argument("--run-director", choices=("new","overwrite"),help="Fresh direction in a sibling folder or replace this production")
    g.add_argument("--render-changes", action="store_true",help="Render from this project's saved decisions")
    g.add_argument("--refresh",action="store_true",
                   help="Rebuild with updated renderer code without asking the director to rewrite the scene")
    g.add_argument("--continue-from", type=Path, metavar="PROJECT",help="Choose a completed production as the preceding episode")
    g.add_argument("--floor-plan",type=Path,metavar="FILE",
                   help="Optional top-down sketch (PNG, JPEG, WebP or saved layout JSON) for prose")
    g.add_argument("--floor-note",default="",metavar="TEXT",help="Explain a symbol or an important relationship on the sketch")
    g.add_argument("--room-width",type=float,metavar="METRES",help="Approximate real width from left to right across the sketch")
    g.add_argument("--gpu-minutes",type=float,default=240,metavar="MIN",
                   help="Cumulative local inference allowance for this direction or change (default 240 minutes)")
    g.add_argument("--max-corrections",type=int,default=48,metavar="COUNT",
                   help="Total automatic corrections in addition to individual one-retry limits")


def describe(folder):
    info = projects.open_project(folder)
    print(f'{info["title"]} / {info["series"]} / episode {info["episode"]} / {info["phase"]}')
    if info["saved_key"]!=projects.edit_key(folder,info):
        print("Unrendered edits")
    print("Production folder",folder)
    if info.get("published"):
        print("Last completed movie",projects.film(folder,info))
    if (folder/"rehearsal.mp4").exists():
        print("Rehearsal",folder/"rehearsal.mp4")
    print("Saved stage",projects.revision(folder,info))
    return folder


def from_cut(source,series=None,episode=None):
    source = source.resolve()
    if not (source/"director.json").is_file():
        raise ValueError("Choose the revision folder containing director.json")
    number = re.fullmatch(r"e(\d{2,4})",source.parent.name)
    take = read_json(source/"director.json")
    show = series or (source.parent.parent.name if number else take["title"])
    number = int(number[1]) if number else (episode or 1)
    previous = None
    prior = take.get("continued_from")
    if prior and number>1 and re.fullmatch("[0-9a-f]{16}",prior):
        path = source.parent.parent/f"e{number-1:02}"/prior
        if (path/"director.json").is_file():
            previous = path
    return projects.create(source,series=show,episode=number,previous=previous)


def _prior(folder):
    info = projects.open_project(folder)
    projects.film(folder,info)
    return info,projects.revision(folder,info,"published")


def _launch(args,source,old=None):
    import episodes
    from episode_start import scripts
    guard = None
    if old:
        folder,info = old
        if args.run_director=="overwrite":
            guard = projects.working_copy(folder)
        name,number = info["series"],info["episode"]
        previous = projects.revision(folder,info,"previous") if info.get("previous") else None
        if args.run_director=="overwrite" and source.resolve().is_relative_to(folder.resolve()) and source!=folder/"source.txt":
            raise ValueError("Keep the new script outside the production being overwritten")
        args.preview = args.preview or info["settings"]["preview"]
        if args.director_model is None:
            args.director_model = info["settings"].get("director_model")
        if not args.floor_plan and (folder/"layout.json").is_file():
            args.floor_plan = folder/"layout.json"
    else:
        [(name,number,source)] = scripts([source],args.series,args.episode)
        previous = None
    if args.continue_from:
        prior,previous = _prior(args.continue_from.resolve())
        if old and (prior["series"]!=name or prior["episode"]+1!=number):
            raise ValueError("Choose the preceding episode in this series")
        name,number = prior["series"],prior["episode"]+1
    if number>1 and previous is None:
        raise ValueError("Choose the last finished episode with --continue-from")
    text = source.read_text(encoding="utf-8-sig")
    if not text.strip():
        raise ValueError("Start with a nonempty story")
    args.out = args.out or ROOT/"output"/"series"
    args.series,args.episode,args.previous_revision = tag(name),number,previous
    args.defer_publication = True
    args.production_director = True
    args.seed = args.seed if args.seed is not None else (info["settings"]["seed"]+1 if old else 4100+number)
    if not 0<=args.seed<=2147483647:
        raise ValueError("Choose a seed between 0 and 2147483647")
    if args.sample or args.extend or args.keep or args.reuse_direction or args.reuse_unchanged:
        raise ValueError("A fresh director pass needs a whole script without saved takes or direction")
    settings = dict(seed=args.seed,preview=args.preview,director_model=args.director_model)
    if not args.speech_handles and args.lip_sync!="musetalk":
        args.speech_handles = ["all"]
    episodes.run(text,args)
    return projects.create(args.render_folder,series=name,episode=number,settings=settings,
                           source_text=text,previous=previous,overwrite=old if args.run_director=="overwrite" else None,
                           guard=guard)


def start(args):
    """Master the accepted edit on request, even if no pictures need rendering."""
    if not (args.score or args.social):
        return _start(args)
    if args.forecast or args.sample or args.through!="film":
        raise ValueError("Choose Finished film to export a phone copy")
    from copy import copy
    from types import SimpleNamespace
    import episodes
    # Defer the score until the new project and the plain master are safely committed.
    plain=copy(args)
    plain.social=plain.score=False
    folder=_start(plain)
    info=projects.open_project(folder)
    if not projects.up_to_date(folder,info):
        raise ValueError("Render the saved changes before exporting a phone copy")
    project=projects.revision(folder,info,"published")
    if read_json(project/"run.json")["sha256"]!=info["published"]["sha256"]:
        raise ValueError("The saved film and its original revision no longer match")
    movie=episodes.deliver(project,SimpleNamespace(through="film",episode=info["episode"],
                           score=True,social=args.social,defer_publication=True))
    print("Phone export",movie,flush=True)
    return folder


def _start(args):
    if args.refresh and not (args.render_changes and args.project):
        raise ValueError("Use --refresh with --project and --render-changes")
    if args.floor_plan and not (args.editable or args.run_director):
        raise ValueError("Use --editable or a fresh director run to attach a new floor plan")
    if (args.floor_note or args.room_width is not None) and not (args.floor_plan or args.run_director):
        raise ValueError("Supply a --floor-plan with its note or scale")
    sources = list(args.episode_files or [])
    if args.story is not None:
        sources.append(args.story)
    if len(sources)>1:
        raise ValueError("Choose one text script per editable production")
    if args.run_director and args.render_changes:
        raise ValueError("Choose either new direction or rendering saved changes")
    if args.project:
        folder = args.project.absolute()
        if folder.name==projects.INDEX:
            folder = folder.parent
        info = projects.open_project(folder)
        if args.run_director:
            return describe(_launch(args,sources[0] if sources else folder/"source.txt",(folder,info)))
        if sources or args.continue_from:
            raise ValueError("Use --run-director new or overwrite to reinterpret a script")
        from project_edits import edit,render
        if (args.scene_director or args.director_model or args.studio or args.reuse_direction or args.reuse_unchanged
                or args.series or args.extend or args.out or args.guide or args.blend or args.blocking or args.framing
                or args.seed is not None or args.refmod or args.follow_blender or args.turnaround or args.actor_view
                or args.align_words or args.bookends or args.quiet_guide or args.classic_timing or args.speech_handles):
            raise ValueError("Use saved project controls, edit stage.blend in the folder, or start a fresh director pass.")
        info = edit(folder,info,args)
        if args.render_changes or args.forecast or args.sample:
            if not args.sample and not args.forecast and not args.refresh and projects.up_to_date(folder,info,args.through):
                print("Reused verified project. No direction or generation required.")
            else:
                render(folder,info,args)
        return describe(folder)
    if args.run_director or args.render_changes:
        raise ValueError("Select a --project first")
    if args.from_cut:
        if sources:
            raise ValueError("Choose a single existing revision to import")
        return describe(from_cut(args.from_cut,args.series,args.episode))
    if not sources:
        raise ValueError("Choose a text file for the new production")
    return describe(_launch(args,sources[0]))
