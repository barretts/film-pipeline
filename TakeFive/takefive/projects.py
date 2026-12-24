"""Editable productions next to, and separate from, immutable renderer revisions."""

from contextlib import contextmanager
import os
from pathlib import Path
import re
import shutil
from uuid import uuid4

from .casting import read_json, verified
from .finishing import checksum
from .production import staging
from .screenplay import tag
from .script import ROOT, digest, dump

PROJECTS = ROOT/"Projects"
INDEX = "TakeFive.json"
FORMAT = "TakeFive production 1"
FILES = {"input.txt":"source.txt", "layout.json":"layout.json", "layout.html":"layout.html",
         "blocking/stage.blend":"stage.blend",
         "blocking/preview.mp4":"rehearsal.mp4", "blocking/storyboard.jpg":"storyboard.jpg",
         "mix.wav":"mix.wav", "film.mp4":"film.mp4"}
STAGES = ("plan","guides","frames","film")


def _redirect(path):
    return path.is_symlink() or (hasattr(path,"is_junction") and path.is_junction())


def check_folder(folder, root=PROJECTS):
    """Restrict replacement to one direct, unredirected production in this episode."""
    folder = Path(folder).absolute()
    root = Path(root).absolute()
    if not folder.is_relative_to(root) or len(folder.relative_to(root).parts)!=3:
        raise ValueError(f"Choose a TakeFive production inside {root}")
    series,episode,name = folder.relative_to(root).parts
    if (not re.fullmatch(r"e\d{2,4}",episode) or not int(episode[1:])
            or tag(series)!=series or tag(name)!=name
            or any(_redirect(p) for p in (root,folder.parent.parent,folder.parent,folder))
            or folder.resolve().parent.parent.parent!=root.resolve()):
        raise ValueError("Choose an original TakeFive folder, not an alias or linked directory")
    return folder


def _revision_info(revision):
    render = read_json(revision/"render.json")
    plan = read_json(revision/"director.json")
    run = read_json(revision/"run.json") if (revision/"run.json").exists() else None
    if run:
        verified(revision/"film.mp4",run["sha256"])
        verified(revision/"input.txt",run["input_sha256"])
        phase = "film"
    elif (revision/"continuity.json").is_file():
        phase = "frames"
    elif (revision/"blocking"/"preview.mp4").is_file():
        phase = "guides"
    else:
        phase = "plan"
    return plan,render,run or {},phase


def _relative(file, anchor):
    try:
        return Path(os.path.relpath(file,anchor)).as_posix()
    except ValueError:  # The renderer may live on another drive.
        return str(file.resolve())


def _file(folder, reference):
    return (folder/reference).resolve()


def revision(folder, info, key="latest"):
    row = info[key]
    source = _file(folder,row["path"])
    verified(source/"director.json",row["director"])
    return source


def _snapshot(folder, source):
    return {"path":_relative(source,folder),"director":checksum(source/"director.json")}


def _replace_json(path, content):
    with staging(path.parent) as temp:
        dump(temp/path.name,content)
        os.replace(temp/path.name,path)


@contextmanager
def _publishing(parent):
    # Hold only while swapping folders or saving an edit, never across a GPU job.
    import msvcrt
    with (parent/".publish.lock").open("a+b") as handle:
        if not handle.tell():
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(),msvcrt.LK_LOCK,1)
        except OSError as exc:
            raise ValueError("Another project save is in progress") from exc
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)


def _inspect(folder):
    path = folder/INDEX
    if _redirect(path) or not path.is_file():
        raise ValueError(f"{folder} is not a TakeFive production")
    data = read_json(path)
    if (data.get("format")!=FORMAT or data["series"]!=folder.parent.parent.name
            or folder.parent.name!=f'e{data["episode"]:02}' or data.get("folder")!=folder.name):
        raise ValueError(f"Invalid TakeFive production identity at {folder}")
    return data


def open_project(folder, root=PROJECTS):
    folder = check_folder(folder,root)
    backup = folder.with_name(".restore-"+folder.name)
    if not folder.exists() and backup.is_dir() and not _redirect(backup):
        with _publishing(folder.parent):
            if not folder.exists() and backup.is_dir() and not _redirect(backup):
                backup.rename(folder)
    return _inspect(folder)


def film(folder, info):
    sha = info.get("published",{}).get("sha256")
    if not sha:
        raise ValueError("This project has not reached a completed film yet")
    return verified(folder/"film.mp4",sha)


def changed_stage(folder, info):
    path = folder/"stage.blend"
    return path.is_file() and checksum(path)!=info.get("stage_hash")


def edit_key(folder, info):
    return digest(info["origin"],info["settings"],info["edits"],
                  checksum(folder/"stage.blend") if changed_stage(folder,info) else None)


def up_to_date(folder, info, through="film"):
    if info["saved_key"]!=edit_key(folder,info) or STAGES.index(info["phase"]) < STAGES.index(through):
        return False
    if through=="film":
        film(folder,info)
    return True


def working_copy(folder):
    """Protect in-place writer and Blender changes while a fresh pass is rendering."""
    return {name:checksum(folder/name) for name in ("source.txt","stage.blend","layout.json","stage.blend1")
            if (folder/name).is_file() and not _redirect(folder/name)}


def _check_replace(folder, previous):
    if _inspect(folder)!=previous:
        raise ValueError("The project changed during this operation. Reopen it and try again.")
    allowed = set(FILES.values()) | {INDEX,"stage.blend1","imports"}
    for item in folder.iterdir():
        if item.name not in allowed or _redirect(item) or item.is_dir()!=(item.name=="imports"):
            raise ValueError(f"Keep {item.name} outside the project before replacing it")
        if item.name=="imports":
            for asset in item.iterdir():
                if (not asset.is_file() or _redirect(asset)
                        or not re.fullmatch(r"[a-f0-9]{64}\.[a-z0-9]+",asset.name)):
                    raise ValueError(f"Unrecognized file in imports: {asset.name}")


def _swap(folder, ready, old):
    if old is None:
        ready.rename(folder)
        return
    backup = folder.with_name(".restore-"+folder.name)
    if backup.exists() or _redirect(backup):
        raise ValueError(f"Check the previous interrupted save at {backup}")
    _check_replace(folder,old)
    folder.rename(backup)
    try:
        ready.rename(folder)
    except BaseException:
        backup.rename(folder)
        raise
    # Remove only the managed prior contents after the new folder is readable.
    _inspect(folder)
    if backup.resolve().parent==folder.parent.resolve() and not _redirect(backup):
        shutil.rmtree(backup)


def _new_path(parent, root):
    for index in range(1,10000):
        path = check_folder(parent/f"cut-{index:02}",root)
        if not path.exists() and not (parent/(".restore-"+path.name)).exists():
            return path
    raise ValueError("Choose a different series or episode")


def create(source, *, series, episode, settings=None, previous=None, overwrite=None,
           root=PROJECTS, source_text=None, guard=None):
    """Import a revision or publish a fresh direction. Never inherit an earlier edit."""
    source = Path(source).resolve()
    plan,render,receipt,phase = _revision_info(source)
    root = Path(root).absolute()
    series = tag(series)
    parent = root/series/f"e{episode:02}"
    check_folder(parent/"cut-01",root)
    parent.mkdir(exist_ok=True,parents=True)
    with _publishing(parent), staging(parent) as temp:
        old = None
        if overwrite is not None:
            target, old = overwrite
            target = check_folder(target,root)
            if target.parent!=parent or source.is_relative_to(target.resolve()):
                raise ValueError("Overwrite must target the same episode, separate from the source")
            if _redirect(target):
                raise ValueError("Cannot replace a linked folder")
        else:
            target = _new_path(parent,root)
        ready = temp/"new"
        ready.mkdir()
        options = dict(seed=receipt.get("seed",4100+episode),preview=render["width"]==360,
                       lip_sync=receipt.get("lip_sync","native"))
        if receipt.get("style"):
            options["style"] = receipt["style"]
        options.update(settings or {})
        snapshot = _snapshot(target,source)
        info = dict(format=FORMAT,id=uuid4().hex,folder=target.name,series=series,episode=episode,
                    title=plan["title"],origin=snapshot,latest=snapshot,phase=phase,
                    settings=options,edits={},previous=_snapshot(target,previous) if previous else None)
        for src,dest in FILES.items():
            if (source/src).is_file() and (dest!="film.mp4" or receipt):
                shutil.copyfile(source/src,ready/dest)
        if source_text is not None:
            (ready/"source.txt").write_text(source_text,encoding="utf8")
        if (ready/"stage.blend").exists():
            info["stage_hash"] = checksum(ready/"stage.blend")
        if receipt:
            info["published"] = dict(snapshot,sha256=receipt["sha256"])
            film(ready,info)
        info["saved_key"] = edit_key(ready,info)
        dump(ready/INDEX,info)
        if old and guard is not None and working_copy(target)!=guard:
            raise ValueError("The script, layout or Blender file changed during rendering. Kept this folder intact.")
        _swap(target,ready,old)
        return target


def save_edits(folder, info, edits, *, root=PROJECTS):
    folder = check_folder(folder,root)
    with _publishing(folder.parent):
        if _inspect(folder)!=info:
            raise ValueError("The project changed. Reopen before editing.")
        updated = dict(info,edits=edits)
        _replace_json(folder/INDEX,updated)
        return updated


def attach(folder, source, suffixes):
    source = Path(source).resolve()
    suffix = source.suffix.lower()
    if not source.is_file() or suffix not in suffixes or not re.fullmatch(r"\.[a-z0-9]+",suffix):
        raise ValueError(f"Supply a file ending in {', '.join(suffixes)}")
    assets = folder/"imports"
    if _redirect(assets):
        raise ValueError("The imports directory must be local to the project")
    assets.mkdir(exist_ok=True)
    sha = checksum(source)
    dest = assets/(sha+suffix)
    if _redirect(dest):
        raise ValueError("Invalid linked import")
    if not dest.exists():
        with staging(assets) as temp:
            shutil.copyfile(source,temp/dest.name)
            verified(temp/dest.name,sha)
            os.replace(temp/dest.name,dest)
    verified(dest,sha)
    return dest.name


def imported(folder, name):
    if not re.fullmatch(r"[a-f0-9]{64}\.[a-z0-9]+",name):
        raise ValueError("Invalid import reference")
    path = folder/"imports"/name
    if _redirect(path.parent) or _redirect(path):
        raise ValueError(f"Invalid linked import {name}")
    return verified(path,path.stem)


def accept(folder, info, source, key, *, root=PROJECTS):
    """Publish a successful edit. Leave a prior movie watchable during partial passes."""
    folder = check_folder(folder,root)
    plan,_,receipt,phase = _revision_info(source)
    with _publishing(folder.parent), staging(folder) as temp:
        if _inspect(folder)!=info or edit_key(folder,info)!=key:
            raise ValueError("Edits changed during rendering. The rendered files are safe. Reopen to refresh.")
        snapshot = _snapshot(folder,source)
        updated = dict(info,title=plan["title"],latest=snapshot,phase=phase,saved_key=key)
        manual_stage = changed_stage(folder,info)
        for src,dest in FILES.items():
            if (dest=="source.txt" or dest=="stage.blend" and manual_stage
                    or dest=="film.mp4" and not receipt or not (source/src).is_file()):
                continue
            shutil.copyfile(source/src,temp/dest)
            if dest=="stage.blend":
                updated["stage_hash"] = checksum(temp/dest)
        if receipt:
            if info.get("published") and info["published"]["path"]!=snapshot["path"]:
                prior=info["published"]
                history=[r for r in info.get("history",[]) if r["path"]!=prior["path"]]
                updated["history"]=[*history,prior]
            updated["published"] = dict(snapshot,sha256=receipt["sha256"])
            film(temp,updated)
        dump(temp/INDEX,updated)
        for name in [*FILES.values(),INDEX]:
            if (temp/name).is_file():
                os.replace(temp/name,folder/name)
        return updated
