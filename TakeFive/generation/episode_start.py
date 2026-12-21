"""File selection and watch-copy helpers for the episode launcher."""
import os
from pathlib import Path
import re
import shutil

from takefive.finishing import checksum
from takefive.production import staging
from takefive.screenplay import tag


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
