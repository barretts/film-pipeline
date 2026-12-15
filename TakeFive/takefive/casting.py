"""Small, versioned library of neutral portraits and voice choices."""
import json
import os
import re
import shutil

from .finishing import checksum
from .production import staging
from .screenplay import tag
from .script import digest, dump
from .story_audio import VOICES


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def actor_dir(library, actor):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}",actor):
        raise ValueError("Actor IDs use lowercase letters, digits, underscores and dashes")
    return library/actor


def verified(path, expected):
    if not path.is_file() or checksum(path) != expected:
        raise ValueError(f"Missing or changed reference {path}")
    return path


def save_actor(project, library, role, actor):
    state = read_json(project/"continuity.json")
    if role not in state["people"]:
        raise ValueError(f"Unknown role {role}")
    person = state["people"][role]
    key = person["portrait"]
    sha = state["references"][key]
    source = verified(project/"looks"/(key+".png"),sha)
    info = {"appearance":person["appearance"],"voice":person["voice"],"sha256":sha}
    version = digest(info)[:16]
    folder = actor_dir(library,actor)
    folder.mkdir(parents=True,exist_ok=True)
    dest = folder/version
    with staging(folder) as temp:
        if not dest.exists():
            payload = temp/"version"
            payload.mkdir()
            shutil.copyfile(source,payload/"portrait.png")
            dump(payload/"actor.json",info)
            payload.rename(dest)
        if read_json(dest/"actor.json") != info:
            raise ValueError(f"Unexpected actor version data in {dest}")
        verified(dest/"portrait.png",sha)
        dump(temp/"current.json",{"version":version})
        os.replace(temp/"current.json",folder/"current.json")
    return actor+"@"+version


def load_actor(library, selector):
    name,sep,version = selector.partition("@")
    folder = actor_dir(library,name)
    if not sep:
        version = read_json(folder/"current.json")["version"]
    if not re.fullmatch(r"[0-9a-f]{16}",version):
        raise ValueError(f"Bad actor version {selector}")
    folder = folder/version
    info = read_json(folder/"actor.json")
    if digest(info)[:16] != version or info["voice"] not in VOICES:
        raise ValueError(f"Corrupt actor version {selector}")
    image = verified(folder/"portrait.png",info["sha256"])
    return name+"@"+version, info, image


def cast(plan, library, assigned, voices, prior=None):
    """Return immutable image inputs to copy. New portraits are rendered by FLUX."""
    state = plan["state"]
    people = state["people"]
    unknown = (assigned.keys() | voices.keys()) - people.keys()
    if unknown:
        raise ValueError("Unknown roles: "+", ".join(sorted(unknown)))
    sources = {}
    if prior:
        for key,sha in state.get("references",{}).items():
            if not re.fullmatch(r"[a-z0-9_-]+",key):
                raise ValueError(f"Invalid reference name {key}")
            sources[key] = verified(prior/"looks"/(key+".png"),sha)
    for role, person in people.items():
        if role in assigned:
            version,info,source = load_actor(library,assigned[role])
            person.update(appearance=info["appearance"],voice=info["voice"],actor=version)
            # A recast cannot inherit the previous face's clothing photographs.
            prefix = "look_"+tag(role)+"_"
            sources = {k:v for k,v in sources.items() if not k.startswith(prefix)}
            sources["face_"+tag(role)] = source
        person["portrait"] = "face_"+tag(role)
        if role in voices:
            if voices[role] not in VOICES:
                raise ValueError(f"Unknown voice for {role}")
            person["voice"] = voices[role]
        if role in assigned or role in voices:
            for shot in plan["shots"]:
                for line in shot["lines"]:
                    if line["speaker"] == role:
                        line["voice"] = person["voice"]
    state["references"] = {name:checksum(p) for name,p in sources.items()}
    return sources


def materialize(project, sources):
    looks = project/"looks"
    looks.mkdir(exist_ok=True)
    for key,source in sources.items():
        target = looks/(key+".png")
        if not target.exists() or checksum(target)!=checksum(source):
            with staging(looks) as temp:
                shutil.copyfile(source,temp/target.name)
                os.replace(temp/target.name,target)


def freeze(project, plan, assets):
    state = plan["state"]
    for name in assets:
        state["references"][name] = checksum(project/"looks"/(name+".png"))
    for person in state["people"].values():
        person["identity_sha256"] = state["references"][person["portrait"]]
    dump(project/"continuity.json",state)
