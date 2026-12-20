"""The Windows drop target for TakeFive's normal portrait production path."""
from copy import copy
import os
from pathlib import Path
import re
import shutil
import sys
import traceback

import episodes
from takefive.casting import read_json, save_actor
from takefive.finishing import checksum
from takefive.production import staging
from takefive.dailies import watch_link, write
from takefive.screenplay import tag
from takefive.script import ROOT, digest


def pick():
    try:
        import tkinter
        from tkinter.filedialog import askopenfilenames
    except ImportError:
        return [Path(input("Drop a text file here, then press Enter\n").strip().strip('"'))]
    window = tkinter.Tk()
    window.withdraw()
    try:
        return [Path(f) for f in askopenfilenames(parent=window,title="Choose your episode scripts",
                filetypes=[("Text scripts","*.txt")])]
    finally:
        window.destroy()


def scripts(paths, series=None, number=1):
    """Use a numbered script's parent as the series. An unnumbered file stands alone."""
    jobs = {}
    for f in paths:
        f = f.resolve()
        if not f.is_file() or f.suffix.casefold()!=".txt":
            raise ValueError(f"Choose a .txt script. Received {f}")
        match = re.fullmatch(r"(?:e(?:p(?:isode)?)?[ ._-]*)?(\d{1,4})(?:[ ._-].*)?",f.stem,re.I)
        name = tag(series or (f.parent.name if match else f.stem))
        index = int(match[1]) if match else number
        if not 1<=index<=9999:
            raise ValueError(f"Start the episode numbering at 01.txt in {f.parent}")
        if (name,index) in jobs:
            raise ValueError(f"Two scripts would both be episode {index} of {name}. Give them different numbers.")
        jobs[name,index] = f
    return [(name,index,source) for (name,index),source in sorted(jobs.items())]


def watch_copy(movie, destination):
    """Publish only complete movies and retain the previous cut when changed."""
    folder = destination.parent
    folder.mkdir(exist_ok=True,parents=True)
    current = checksum(movie)
    old = checksum(destination) if destination.exists() else None
    if current==old:
        return
    with staging(folder) as temp:
        ready = temp/destination.name
        shutil.copyfile(movie,ready)
        if checksum(ready)!=current:
            raise ValueError(f"Could not verify the copy of {movie}")
        if old:
            previous = folder/"Earlier"/f"{destination.stem}-{old[:16]}.mp4"
            previous.parent.mkdir(exist_ok=True)
            if not previous.exists():
                shutil.copyfile(destination,previous)
            if checksum(previous)!=old:
                raise ValueError(f"Could not save the earlier cut at {previous}")
        os.replace(ready,destination)


def continue_direction(options, folder):
    """Carry an edited show's camera choices forward from the local director menu."""
    if (not getattr(options,"studio_menu",False) or options.reuse_direction or
            options.reuse_unchanged or not (folder/"current.json").is_file()):
        return
    source = episodes.current(folder)/"director.json"
    if not source.is_file():
        return
    saved = read_json(source).get("scene_direction",{})
    model = saved.get("model","")
    if (saved.get("version")!=2 or not saved.get("dependencies") or saved.get("legacy_seeds")
            or not (model.startswith("local/") or model=="saved")):
        return
    options.reuse_direction = source
    options.reuse_unchanged = True
    print("Keeping unchanged camera choices from",source.parent.name,flush=True)


def produce(args, jobs, mode):
    output = args.out.resolve() if args.out else ROOT/"output"/"series"
    watch = output/"Watch" if args.out else ROOT/"Watch"
    last = None
    for series,number,source in jobs:
        options = copy(args)
        options.story,options.series,options.episode,options.out = source,series,number,output
        options.seed = args.seed if args.seed is not None else 4100+number
        options.through = "guides" if mode=="guides" else "film"
        options.preview = mode!="production"
        options.score = True
        options.defer_publication = True
        folder = episodes.episode_root(options)
        if number>1 and not (folder.parent/f"e{number-1:02}"/"current.json").is_file():
            raise ValueError(f"Make {number-1:02}.txt for {series} first. A quick movie is enough to continue the story.")
        print(f"\n{series}   /   Episode {number:02}   /   {source.name}",flush=True)
        text = source.read_text(encoding="utf-8-sig")
        if not text.strip():
            raise ValueError(f"Write a scene in {source} first.")
        continue_direction(options,folder)
        movie = episodes.run(text,options)
        if mode=="guides":
            project = movie.parents[1]
            # A cached movie already has a review with its selected performances.
            write(project,movie)
        else:
            project = movie.parents[2]
            selectors = {}
            print("To cast these performers in another script, copy a line and change the role name.")
            for role in read_json(project/"continuity.json")["people"]:
                actor = series+"-"+tag(role)
                if len(actor)>48:
                    actor = actor[:35]+"-"+digest(actor)[:12]
                saved = save_actor(project,options.library,role,actor)
                selectors[role] = saved
                print(f"Actor {role}: {saved}")
            print("Review",write(project,movie,selectors=selectors),flush=True)
        suffix = {"preview":"-preview","guides":"-blender","production":""}[mode]
        video = watch/series/f"{number:02}{suffix}.mp4"
        watch_copy(movie,video)
        print("Review shots",watch_link(project,movie,video),flush=True)
        if mode!="guides":
            episodes.publish(project)
        print(f"\nReady to watch\n{video}\n\nEditable files\n{project}",flush=True)
        last = video,project
    return last


def start(args):
    # Keep the window open for Explorer launches. Explicit console commands
    # must also work from a terminal with no further input attached.
    interactive = sys.stdin.isatty() and not (args.preview or args.score or args.social or args.through!="film")
    try:
        if args.story or args.sample or args.extend or args.through not in ("guides","film"):
            raise ValueError("Use Make-Film.cmd for individual shots, planning stops and extensions.")
        if args.seed is not None and not 0<=args.seed<=2147483647:
            raise ValueError("Choose a seed between 0 and 2147483647")
        files = args.episode_files
        if not files:
            if not sys.stdin.isatty():
                raise ValueError("Supply one or more text files to Make-Episode.cmd")
            files = pick()
            if not files:
                return
        jobs = scripts(files,args.series,args.episode)
        print("TakeFive   /   Vertical episodes")
        for name,index,path in jobs:
            print(f"  {name}   /   {index:02}   /   {path.name}")
        if args.through=="guides":
            mode = "guides"
        elif args.preview:
            mode = "preview"
        elif args.score or args.social:
            mode = "production"
        elif interactive:
            print("\n1   Quick movie with sound and music (recommended first)")
            print("2   Blender preview with sound, before using the GPU")
            print("3   Production movie with sound and music")
            print("\nWith the local AI director and native dialogue timing")
            print("4   Quick movie")
            print("5   Voiced Blender rehearsal")
            print("6   Production movie")
            choice = input("\nPress Enter for 1, or type a number from 1 to 6\n").strip() or "1"
            modes = {"1":"preview","2":"guides","3":"production","4":"preview","5":"guides","6":"production"}
            if choice not in modes:
                raise ValueError("Choose a number from 1 to 6")
            if choice in ("4","5","6"):
                args.studio = True
                args.studio_menu = True
            mode = modes[choice]
        else:
            mode = "preview"
        video,project = produce(args,jobs,mode)
    except Exception as exc:
        print(f"\nTakeFive stopped\n{exc}",file=sys.stderr)
        try:
            log = ROOT/"output"/"episode-error.log"
            log.parent.mkdir(exist_ok=True,parents=True)
            log.write_text(traceback.format_exc(),encoding="utf-8")
            print(f"Details saved in {log}",file=sys.stderr)
        except OSError:
            pass
        if interactive:
            try:
                input("Press Enter to close.\n")
            except EOFError:
                pass
        raise SystemExit(1)
    if interactive:
        try:
            answer = input("\nW to watch, R to review the shots, E for editable files, or Enter to finish\n").strip().lower()
        except EOFError:
            return
        if answer in ("w","e","r"):
            review = project/("rehearsal.html" if mode=="guides" else "review.html")
            os.startfile({"w":video,"e":project,"r":review}[answer])
