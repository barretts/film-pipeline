"""One user on loopback. The UI runs the installed Make-Episode entry point with explicit options."""
import argparse
from collections import deque
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import threading
from urllib.parse import urlsplit, parse_qs
import webbrowser

if __package__ in (None,""):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from takefive import projects, studio_data as data
from takefive.casting import read_json, save_actor
from takefive.production import staging
from takefive.script import ROOT, WORK, binary, digest

HERE=Path(__file__).resolve().parent/"studio"
CACHE=WORK/"studio"
DIRECT_RUNS=WORK/"direct-guide"
TYPES={".png":"image/png",".jpg":"image/jpeg",".wav":"audio/wav",".mp4":"video/mp4",
       ".html":"text/html; charset=utf-8",".json":"application/json",".js":"text/javascript; charset=utf-8",
       ".css":"text/css; charset=utf-8",".blend":"application/octet-stream"}
UPLOADS=(".png",".jpg",".jpeg",".webp",".wav",".mp3",".json")
SERIES=ROOT/"output"/"series"


def keep(content,suffix):
    """Only the server chooses a filename. Never route a browser path to a shell or local file."""
    name=sha256(content).hexdigest()
    folder=CACHE/"inputs"/name
    folder.mkdir(exist_ok=True,parents=True)
    target=folder/("01"+suffix)
    if target.is_file() and target.read_bytes()==content:
        return target
    with staging(folder) as temp:
        (temp/target.name).write_bytes(content)
        os.replace(temp/target.name,target)
    return target


def bounded(value,minimum,maximum):
    n=float(value)
    if not math.isfinite(n) or not minimum<=n<=maximum:
        raise ValueError(f"Choose a value between {minimum} and {maximum}")
    return str(n)


def command(form):
    mode=form["action"]
    if mode in ("create","new"):
        if mode=="new":
            data.fresh(form["key"],form["token"])
        text=form["text"]
        if not isinstance(text,str) or not text.strip() or len(text)>50000:
            raise ValueError("Start with a nonempty script up to 50,000 characters")
        source=keep(text.encode("utf8"),".txt")
        through=form.get("through","film")
        if through not in ("plan","guides","film"):
            raise ValueError("Choose how far to take this script")
        args=[sys.executable,"-B","-u",str(ROOT/"generation/make_film.py"),str(source),
              "--through",through,"--preview"]
        if form.get("submit") is True:
            if form.get("send") is not True:
                raise ValueError("Approve one OpenRouter request before sending the script")
            # The Studio authorization covers building the reply. make_film refuses without it.
            if through!="plan":
                args+=["--run-generated"]
            args+=["--submit"]
            if form.get("uncapped") is True:
                args+=["--uncapped"]
            else:
                args+=["--budget-usd="+str(form.get("budget",""))]
        return args

    through=form.get("through","film")
    if through not in projects.STAGES:
        raise ValueError("Choose a production stage")
    args=[sys.executable,"-B","-u",str(ROOT/"generation/make_film.py"),"--episode-files"]
    # Hand off as an argument vector. No command interpreter and no extra options from a project.
    folder,info=data.fresh(form["key"],form["token"])
    args+=["--project",str(folder)]
    if mode=="export":
        if not projects.up_to_date(folder,info):
            raise ValueError("Render the saved changes before exporting a phone copy")
        data.revision(folder,info,"published")
        return args+["--social" if form.get("captions") is True else "--score"]
    elif mode=="forecast":
        args+=["--forecast"]
    elif mode=="sample":
        if not re.fullmatch(r"shot[0-9]+",form["shot"]):
            raise ValueError("Choose a shot")
        args+=["--sample",form["shot"]]
    elif mode=="render":
        args+=["--render-changes"]
        if form.get("refresh"):
            args+=["--refresh"]
    else:
        raise ValueError("Choose a project action")
    if mode in ("forecast","sample"):
        through="guides" if mode=="forecast" else "film"
    return args+["--through",through,"--gpu-minutes",bounded(form.get("minutes",240),.01,1440)]


class Studio:
    def __init__(self):
        self.lock=threading.RLock()
        self.reports=deque(maxlen=60)
        self.status=dict(running=False,log=[],number=0)
        self.names={}
        self.uploads={}

    def media(self,path):
        if not path.is_file():
            return
        file=path.resolve()
        roots=(projects.PROJECTS,SERIES,data.LIBRARY,CACHE/"auditions")
        direct_root=DIRECT_RUNS.resolve()
        if file.is_relative_to(direct_root):
            part=file.relative_to(direct_root).parts
            kind={"film.mp4":"film","guide.blend":"build"}.get(file.name)
            if not kind or len(part)!=2 or not part[0].startswith(kind+"-"):
                return
        elif (file.suffix.lower() not in TYPES or file.suffix.lower()==".blend"
              or not any(file.is_relative_to(root.resolve()) for root in roots)):
            return
        stat=file.stat()
        key=digest(str(file),stat.st_size,stat.st_mtime_ns)+file.suffix.lower()
        self.names[key]=file
        return "media/"+key

    def uploaded(self,ext,content):
        if ext not in UPLOADS or not content or len(content)>64_000_000:
            raise ValueError("Choose a supported file, up to 64 MB")
        if ext==".json" and len(content)>2_000_000:
            raise ValueError("The layout JSON is too large")
        file=keep(content,ext)
        key=file.parent.name+ext
        self.uploads[key]=file
        return dict(upload=key)

    def process(self,args,form):
        folder=None
        rev=None
        phone=None
        result={}
        direct=form["action"] in ("create","new")
        preview=[] if direct and form.get("submit") is not True else None
        try:
            with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,cwd=ROOT,stdin=subprocess.DEVNULL,
                                  env=dict(os.environ,PYTHONIOENCODING="utf-8"),text=True,encoding="utf-8",
                                  errors="replace",creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as child:
                for line in child.stdout:
                    if preview is not None:
                        preview.append(line)
                    text=line.strip()
                    if not text:
                        continue
                    if text.startswith("Episode "):
                        candidate=Path(text[8:]).resolve()
                        if candidate.is_relative_to(SERIES.resolve()) and candidate.is_dir():
                            rev=candidate
                    if text.startswith("Production folder "):
                        folder=projects.check_folder(Path(text[len("Production folder "):]))
                    if form["action"]=="export" and text.startswith("Phone export "):
                        phone=Path(text[len("Phone export "):]).resolve()
                    if direct and preview is None:
                        for prefix,key,name in (("Last completed movie ","movie","film.mp4"),
                                                ("Editable guide ","guide","guide.blend")):
                            if text.startswith(prefix):
                                output=Path(text[len(prefix):])
                                if not output.is_absolute():
                                    continue
                                output=output.resolve()
                                if output.is_relative_to(DIRECT_RUNS.resolve()) and output.name==name:
                                    if route:=self.media(output):
                                        result[key]=route
                    if text.startswith(("Local ComfyUI job ","Inference log ")):
                        continue
                    with self.lock:
                        self.reports.append(text[:1400])
                code=child.wait()
            if code:
                result["error"]=self.reports[-1] if self.reports else f"Stopped with code {code}"
            elif preview is not None:
                result["request"]=json.loads("".join(preview))
            if folder:
                result["key"]=data.project_key(folder)
            if not code and form["action"]=="export":
                cut,info=data.fresh(form["key"],form["token"])
                published=data.revision(cut,info,"published")
                if (not phone or phone.parent.parent!=published/"exports" or phone.name!="episode.mp4"
                        or not re.fullmatch("[0-9a-f]{16}",phone.parent.name) or not phone.is_file()):
                    raise ValueError("Could not confirm the phone copy for this cut")
                result["phone"]=self.media(phone)
                suffix="-captioned" if form.get("captions") is True else ""
                result["filename"]=f'{info["series"]}-{info["episode"]:02}-{cut.name}{suffix}.mp4'
            if rev and not code:
                if (rev/"forecast.json").is_file():
                    result["forecast"]=read_json(rev/"forecast.json")
                if form["action"]=="sample":
                    result["sample"]=self.media(rev/"samples"/(form["shot"]+".mp4"))
                result["revision"]=rev.name
        except (OSError,ValueError,KeyError) as error:
            result["error"]=str(error)
        finally:
            with self.lock:
                self.status.update(result,running=False)

    def submit(self,form):
        with self.lock:
            if self.status["running"]:
                raise ValueError("A job is already running here. You can still watch your films.")
            args=command(form)
            self.reports.clear()
            self.status=dict(running=True,number=self.status["number"]+1,action=form["action"],
                             key=form.get("key"),shot=form.get("shot"))
            threading.Thread(target=self.process,args=(args,form),daemon=False).start()
            return dict(self.status)

    def call(self,route,form):
        if route=="library":
            return data.library(self.media)
        if route=="project":
            return data.read(form["key"],self.media)
        if route=="status":
            with self.lock:
                return dict(self.status,log=list(self.reports))
        if route=="run":
            return self.submit(form)
        if route=="audition":
            return dict(audio=self.media(data.audition(form,CACHE/"auditions")))
        if route=="save":
            with self.lock:
                if self.status["running"]:
                    raise ValueError("Wait for this render before changing the project")
                data.save(form,self.uploads)
            return data.read(form["key"],self.media)
        folder,info=data.fresh(form["key"],form["token"])
        if route=="save-actor":
            label=projects.tag(form["actor"].strip())
            if not label:
                raise ValueError("Name the performer")
            if (data.LIBRARY/label/"current.json").exists() and form.get("confirm")!=label:
                raise ValueError("That name is already in the library. Choose another name to save a different actor.")
            save_actor(data.revision(folder,info),data.LIBRARY,form["role"],label)
            return dict(actor=label)
        if route=="folder":
            os.startfile(folder)
            return {}
        if route=="camera":
            path=folder/"stage.blend"
            if not path.is_file() or path.resolve().parent!=folder.resolve():
                raise ValueError("Render a rehearsal first")
            subprocess.Popen([binary("blender"),"--disable-autoexec",str(path)],cwd=folder)
            return {}
        raise ValueError("Unknown command")


def span(header,size):
    if not header:
        return 0,size-1
    match=re.fullmatch(r"bytes=(\d*)-(\d*)",header)
    if not match or not any(match.groups()) or size<=0:
        raise ValueError("Invalid range")
    left,right=match.groups()
    if not left:
        start,end=max(0,size-int(right)),size-1
    else:
        start,end=int(left),min(size-1,int(right)) if right else size-1
    if not 0<=start<=end<size:
        raise ValueError("Range outside the movie")
    return start,end


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass  # Keep the private per-session URL out of logs.

    def answer(self,obj,status=200):
        content=json.dumps(obj,ensure_ascii=True,allow_nan=False).encode("utf8")
        self.send_response(status)
        self.header("application/json",len(content))
        if self.command!="HEAD":
            self.wfile.write(content)

    def header(self,kind,size,layout=False):
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(size))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy",(
            "sandbox allow-scripts allow-downloads; default-src 'none'; img-src data: blob:; "
            "script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'" if layout else
            "default-src 'self'; img-src 'self' blob: data:; base-uri 'none'; form-action 'none'; object-src 'none'; frame-ancestors 'none'"))
        self.end_headers()

    def send_file(self,path,asset):
        with path.open("rb") as f:
            size=os.fstat(f.fileno()).st_size
            request=self.headers.get("Range","")
            try:
                start,end=span(request,size)
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range",f"bytes */{size}")
                self.header("application/octet-stream",0)
                return
            self.send_response(206 if request else 200)
            self.send_header("Accept-Ranges","bytes")
            if request:
                self.send_header("Content-Range",f"bytes {start}-{end}/{size}")
            length=end-start+1
            self.header(TYPES[path.suffix.lower()],length,asset and path.suffix==".html")
            if self.command=="HEAD":
                return
            f.seek(start)
            while length>0:
                part=f.read(min(length,128*1024))
                if not part:
                    break
                self.wfile.write(part)
                length-=len(part)

    def dispatch(self):
        studio=self.server.studio
        parts=urlsplit(self.path)
        origin="http://127.0.0.1:"+str(self.server.server_port)
        prefix=self.server.prefix
        if (self.headers.get("Host")!=origin[7:] or not parts.path.startswith(prefix)
                or self.headers.get("Origin",origin)!=origin
                or self.headers.get("Sec-Fetch-Site","none") not in ("same-origin","none")
                or self.command=="POST" and self.headers.get("Origin")!=origin):
            return self.answer({"error":"Open the local Studio address from the launcher."},403)
        path=parts.path[len(prefix):]
        query=parse_qs(parts.query,max_num_fields=8)
        if self.command in ("GET","HEAD"):
            if path in ("","studio.css","studio.js"):
                return self.send_file(HERE/(path or "index.html"),False)
            if path.startswith("media/"):
                file=studio.names.get(path[6:])
                # Only serve the same local file version that was catalogued.
                if file and studio.media(file)==path:
                    return self.send_file(file,True)
            return self.answer({"error":"Item unavailable. Refresh the project."},404)
        length=int(self.headers.get("Content-Length",0))
        upload=path=="upload"
        if not 0<length<=(64_000_000 if upload else 1_000_000):
            return self.answer({"error":"Empty or oversized request"},413)
        if self.headers.get_content_type()!=("application/octet-stream" if upload else "application/json"):
            return self.answer({"error":"Unexpected request type"},415)
        body=self.rfile.read(length)
        if upload:
            return self.answer(studio.uploaded(query["ext"][0],body))
        form=json.loads(body)
        if not isinstance(form,dict):
            raise ValueError("Choose a valid action")
        self.answer(studio.call(path,form))

    def handle_request(self):
        try:
            self.dispatch()
        except (ConnectionError,TimeoutError):
            return
        except (ValueError,OSError,TypeError,KeyError,RuntimeError,IndexError,subprocess.SubprocessError) as exc:
            self.answer({"error":str(exc)[:650]},400)

    do_GET=do_POST=do_HEAD=handle_request


def server():
    service=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    service.studio=Studio()
    service.prefix="/"+secrets.token_urlsafe(24)+"/"
    service.url="http://127.0.0.1:"+str(service.server_port)+service.prefix
    return service


def main():
    cli=argparse.ArgumentParser(description="Open the local TakeFive editing desk")
    cli.add_argument("project",type=Path,nargs="?")
    cli.add_argument("--no-browser",action="store_true")
    args=cli.parse_args()
    with server() as service:
        url=service.url
        if args.project:
            folder=args.project.absolute()
            if folder.name==projects.INDEX:
                folder=folder.parent
            projects.open_project(folder)
            url+="#"+data.project_key(folder)
        print("TakeFive is running here. Keep this window open. Ctrl+C stops the studio.",flush=True)
        print(url,flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            service.serve_forever()
        except KeyboardInterrupt:
            print("Closing TakeFive Studio. Local renders in progress will finish.")


if __name__=="__main__":
    main()
