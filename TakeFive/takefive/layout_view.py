"""Self-contained project view. The exported JSON is a supported director input."""
from base64 import b64encode
from html import escape
import json
from pathlib import Path
import re

from .script import WORK
from .finishing import checksum


def write(folder,production,*,title=None,image=None):
    if "layout" not in production:
        return
    plan,room = production["layout"],production["room"]
    source = plan.get("source_sha256")
    if source and not image and re.fullmatch(r"[0-9a-f]{64}",str(plan.get("receipt",""))):
        cached = WORK/"floor-plans"/plan["receipt"]/"source"
        if (cached.parent.parent.resolve()==(WORK/"floor-plans").resolve() and cached.is_file()
                and checksum(cached)==source):
            image = cached
    original = ""
    pixels = None
    if image:
        from PIL import Image
        with Image.open(image) as im:
            media = {"PNG":"png","JPEG":"jpeg","WEBP":"webp"}.get(im.format)
            pixels = list(im.size)
        if media:
            original = f"data:image/{media};base64,"+b64encode(image.read_bytes()).decode("ascii")
    title = title or plan.get("title") or production["cast"]["place"]
    names = {str(i):n for n,i in room["bindings"].items()}
    fixtures = [room["fixtures"].get(names.get(str(i),f"feature {i}")) for i in range(1,len(plan["features"])+1)]
    intervals = production["intervals"]
    routes = [dict(id=c["id"],op=c["op"],actor=c["actor"],path=c["path"])
              for c in intervals if c["metres"]>.001]
    people = intervals[0]["before"]["people"] if intervals else {}
    state = dict(layout=plan,fixtures=fixtures,people=people,routes=routes,image=original,pixels=pixels)
    page = Path(__file__).with_name("layout.html").read_text(encoding="utf8")
    page = page.replace("%%TITLE%%",escape(str(title))).replace("%%STATE%%",json.dumps(
        state,ensure_ascii=True,separators=(",",":")).replace("<","\\u003c"))
    (folder/"layout.html").write_text(page,encoding="utf8")
    return folder/"layout.html"
