"""Cumulative limits for one editable production attempt. In-flight work is reserved on disk."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
import json
import os
from pathlib import Path
import time
from uuid import uuid4

from .script import dump,WORK,digest

ACTIVE = ContextVar("takefive_allowance",default=None)


class LimitReached(ValueError):
    """An exhausted allowance isn't an invalid model response to retry."""


def current():
    return ACTIVE.get()


@dataclass
class Allowance:
    folder: Path
    seconds: float
    corrections: int

    def __post_init__(self):
        if not 0<self.seconds<=86400 or not 0<=self.corrections<=300:
            raise ValueError("Choose a local render allowance up to 1440 minutes and 0–300 corrections")
        self.folder.mkdir(parents=True,exist_ok=True)
        self.path = self.folder/"allowance.json"
        self.rows = {}
        self.begin = None
        self.batch = ""

    def load(self):
        if self.path.exists():
            saved = json.loads(self.path.read_text(encoding="utf8"))
            self.rows = saved["jobs"]
            self.retries = set(saved.get("corrections",[]))
        else:
            self.retries=set()

    def elapsed(self):
        return sum(v["seconds"] for v in self.rows.values())

    def save(self):
        record=dict(jobs=self.rows,corrections=sorted(self.retries),seconds=round(self.elapsed(),3),
                    seconds_limit=self.seconds,correction_limit=self.corrections)
        tmp = self.folder/(uuid4().hex+".tmp")
        dump(tmp,record)
        os.replace(tmp,self.path)
        return record

    def claim_correction(self,kind,key):
        code=kind+"/"+key
        if code not in self.retries and len(self.retries)>=self.corrections:
            raise LimitReached(f"Correction budget reached before {code}. Review the retained material or raise --max-corrections.")
        self.retries.add(code)

    def checkpoint(self):
        if self.begin is not None and time.monotonic()-self.begin>=self.remaining:
            raise LimitReached(f"Local time allowance spent on {self.batch}. Reuse the saved work with a higher --gpu-minutes limit.")

    @contextmanager
    def run(self,kind,key,reserve,*,correction=None):
        """Estimate before submitting a job. Accounts for previous crashes by retaining their reservations."""
        if self.begin is not None:
            self.checkpoint()
            if correction:
                self.claim_correction(*correction)
                self.save()
            yield
            return
        self.load()
        self.remaining = self.seconds-self.elapsed()
        if reserve>self.remaining:
            raise LimitReached(f"{kind} {key} needs an estimated {reserve:.0f} s. Only {max(0,self.remaining):.0f} s "
                             "remain. Verified work is retained. Raise --gpu-minutes to continue.")
        # Only a real submission consumes a correction. Save its claim and time
        # reservation together so a cache hit or a rejected estimate costs nothing.
        if correction:
            self.claim_correction(*correction)
        code = uuid4().hex
        row=self.rows[code]=dict(kind=kind,key=key,seconds=reserve,status="reserved")
        self.save()
        self.begin=time.monotonic()
        self.batch=kind+" "+key
        try:
            yield
            row["status"]="finished"
        except BaseException:
            row["status"]="stopped"
            raise
        finally:
            row["seconds"]=round(time.monotonic()-self.begin,3)
            self.begin=None
            self.save()


@contextmanager
def enable(args,story):
    if not (getattr(args,"editable",False) or getattr(args,"project",None)):
        yield
        return
    if getattr(args,"saved_project",None):
        attempt = digest(str(args.saved_project),args.project_edits,str(args.blend),
                         args.work_folder.name,args.series,args.episode)
    else:
        from .finishing import checksum
        attempt = digest(story,args.seed,args.series,args.episode,args.director_model,args.preview,
                         args.cast,args.voice,str(args.previous_revision),
                         checksum(args.floor_plan) if args.floor_plan else None,args.floor_note,args.room_width)
    budget=Allowance(WORK/"allowances"/attempt,getattr(args,"gpu_minutes",240)*60,
                     getattr(args,"max_corrections",48))
    budget.load()
    token = ACTIVE.set(budget)
    try:
        yield
    finally:
        ACTIVE.reset(token)


@contextmanager
def job(kind,key,estimate,*,correction=None):
    value=current()
    if value is None:
        yield
    else:
        with value.run(kind,key,estimate,correction=correction):
            yield


def retry(kind,key):
    if value:=current():
        value.load()
        value.claim_correction(kind,key)
        value.save()


def checkpoint():
    if value:=current():
        value.checkpoint()


def snapshot(project):
    if value:=current():
        value.load()
        summary=value.save()
        dump(project/"allowance.json",dict(summary,attempt=value.folder.name))
        return summary
