"""A private, short-lived llama.cpp worker for the selected local production director."""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time

from .script import ROOT, dump, file_stamp


def installation():
    """Keep the models out of the repository. Both paths can be set by the operator."""
    exe = Path(os.environ.get("TAKEFIVE_LLAMA_SERVER",Path.home()/".unsloth/llama.cpp/build/bin/Release/llama-server.exe"))
    models = Path(ROOT.anchor)/"models"
    defaults = (models/"bartowski/google_gemma-4-26B-A4B-it-GGUF/google_gemma-4-26B-A4B-it-IQ3_XS.gguf",
                models/"unsloth/Qwen3.5-9B-GGUF/Qwen3.5-9B-UD-Q5_K_XL.gguf")
    model = Path(os.environ.get("TAKEFIVE_PRODUCTION_MODEL",next((p for p in defaults if p.is_file()),defaults[0])))
    return exe,model


class LocalDirector:
    def __init__(self,exe,model,*,projector=None,cpu=False):
        if not exe.is_file() or not model.is_file():
            raise ValueError("Set TAKEFIVE_LLAMA_SERVER and TAKEFIVE_PRODUCTION_MODEL to existing local files")
        self.exe,self.model = exe.resolve(),model.resolve()
        self.projector,self.cpu = projector,cpu
        self.thinking = int(os.environ.get("TAKEFIVE_THINKING_TOKENS","0"))
        if not 0<=self.thinking<=4096:
            raise ValueError("Use a reasoning allowance between 0 and 4096 tokens")
        self.signature = [file_stamp(self.exe),file_stamp(self.model)]
        if projector:
            self.signature.extend([file_stamp(projector),"cpu" if cpu else "gpu"])
        if self.thinking:
            self.signature.append(self.thinking)
        self.child = None
        self.key = secrets.token_urlsafe(30)

    def _request(self,path,body=None):
        client = HTTPConnection("127.0.0.1",self.port,timeout=400 if body else 5)
        try:
            client.request("POST" if body else "GET",path,json.dumps(body) if body else None,
                           {"Content-Type":"application/json","Authorization":"Bearer "+self.key})
            response = client.getresponse()
            result = json.loads(response.read())
            if response.status>=400:
                message = result.get("error",{}).get("message","local model busy")
                raise RuntimeError(str(message)[:420])
            return result
        finally:
            client.close()

    def start(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            self.port = sock.getsockname()[1]
        libs = ROOT/"runtime/inference-env/Lib/site-packages/torch/lib"
        env = dict(os.environ,PATH=str(libs)+os.pathsep+os.environ["PATH"])
        self.log = tempfile.TemporaryFile()
        cmd = [str(self.exe),"-m",str(self.model),"--host","127.0.0.1","--port",str(self.port),
               "--api-key",self.key,"--no-webui","-np","1","-ngl","0" if self.cpu else "99","-fa","on",
               "-c","16384","--reasoning","on" if self.thinking else "off",
               "--reasoning-budget",str(self.thinking),
               "--chat-template-kwargs",json.dumps({"enable_thinking":bool(self.thinking)})]
        cmd.extend(["--mmproj",str(self.projector)] if self.projector else ["--no-mmproj"])
        if self.cpu:
            cmd.extend(["--device","none","--no-mmproj-offload","-t","6"])
        try:
            self.child = subprocess.Popen(cmd,env=env,stdout=self.log,stderr=subprocess.STDOUT,
                                          creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            until = time.monotonic()+150
            while time.monotonic()<until:
                if self.child.poll() is not None:
                    self.log.seek(0)
                    msg = self.log.read().decode(errors="replace").replace(self.key,"[private]")[-650:]
                    raise RuntimeError(f"Local direction stopped. {msg}")
                try:
                    if self._request("/health").get("status")=="ok":
                        return
                except (RuntimeError,OSError,json.JSONDecodeError):
                    pass
                time.sleep(.2)
            raise TimeoutError("Local director did not become ready in 150 seconds")
        except BaseException:
            self.close()
            raise

    def ask(self,system,user,schema,seed,tokens,path,*,correction=None):
        if path.is_file():
            return json.loads(path.read_text(encoding="utf8"))
        from .allowance import job
        # A queued vision review may be attached to a renderer started before
        # correction reservations were added. Regular jobs use their original call.
        options = {"correction":correction} if correction else {}
        with job("vision" if self.projector else "director",path.parent.name+"-"+path.stem,8,**options):
            return self._infer(system,user,schema,seed,tokens,path)

    def _infer(self,system,user,schema,seed,tokens,path):
        if self.child is None:
            self.start()
        if self.child.poll() is not None:
            raise RuntimeError("Local language model stopped")
        payload = dict(messages=[dict(role="system",content=system),dict(role="user",content=user)],
                       temperature=0.,seed=seed,max_tokens=tokens+self.thinking,
                       response_format={"type":"json_schema","json_schema":{
                           "name":"production","strict":True,"schema":schema}})
        result = self._request("/v1/chat/completions",payload)
        candidate = result["choices"][0]
        row = dict(content=candidate["message"]["content"],finish=candidate["finish_reason"],
                   usage=result.get("usage",{}))
        temp = path.with_suffix("."+secrets.token_hex(6)+".tmp")
        dump(temp,row)
        os.replace(temp,path)
        return row

    def close(self):
        if self.child is not None:
            if self.child.poll() is None:
                self.child.terminate()
                try:
                    self.child.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    self.child.kill()
                    self.child.wait(timeout=10)
            self.child = None
        if hasattr(self,"log"):
            self.log.close()
