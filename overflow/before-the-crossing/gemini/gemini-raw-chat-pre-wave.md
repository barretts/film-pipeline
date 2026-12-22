
Gemini
New chat
Library
Images
Scheduled
Customize
Videos
New notebook
Untitled notebook
Salesforce Trusted Compute Dashboard UI Implementation Plan
Strategic Response to Agentic Token Budget Crisis
All notebooks
Branch • TakeFive Pipeline Optimization
TakeFive Pipeline Optimization
AI Persona Starters
Persona Starters Research
Internal Git Inaccessibility
AI Interoperability Slack Blurb
Branch • Precise Image Edit
Precise Image Edit
Character LoRA Preparation
Heroku Dashboard Codebase
Dashboard Health Prompt
ComfyUI Clothing Restore
MiniMaxH3 Continuity Guide
Navigating Org Flattening
Branch • AI Image Architecture Comparison
Branch • Branch • Branch • The Illusion of Choice in DS2
Claude Code ML Research Request
Branch • Branch • The Illusion of Choice in DS2
Branch • The Illusion of Choice in DS2
The Illusion of Choice in DS2
AI Chat On My Terms
use this prompt and this zip to create and deliver a complete dark theme for my web/mobile applicati
Minimax H3 US Ban Reasoning
Branch • ComfyUI Video Generation Options for 16GB VRAM
ComfyUI Video Generation Options for 16GB VRAM
Unreal Engine vs Three.js for LLMs
Creating Voice Files for Markdown Posts
Best Ways to Share HTML Files
Navigating Local Image Generation Models
Prompting Krea2 for Facial Traits
Fixing Windows Mouse Click Failure
Private GPU Rental Providers Compared
Fixing a Broken Flux.1 Dev ComfyUI Workflow
Cross-Platform Persona Prompt Compatibility
Curbing Annoying AI Conversational Habits
Conversation with Gemini
i had trouble on my windows machine with utf-16 stuff, could that be it?

That is very likely part of it—and there is an interesting clue in how the broken uploads arrived. takefive-missing.txt did not arrive as a 0-byte empty file; it came through as roughly 45 KB of literal space characters, matching the same byte-for-byte whitespace pattern as the .py and .ts files in your previous message.   
reuse.py
+ 2

Two things typically cause that on Windows:

Windows PowerShell 5.1 UTF-16 / BOM defaults: In classic powershell.exe, > and Out-File default to UTF-16 LE (which interleaves 0x00 null bytes after every ASCII character), and even Set-Content -Encoding utf8 writes a UTF-8 BOM (EF BB BF) rather than clean UTF-8—which is likely why several TakeFive scripts already use utf-8-sig defensively. Text extractors frequently choke on UTF-16 null bytes or unexpected BOM headers.   
takefive-all-code.txt
+ 1

Attachment parser quirk on follow-up turns: If the .py files you uploaded in the previous turn came straight from your Git working tree (already plain UTF-8) and still turned into spaces, the chat UI's file-attachment parser may also be blanking out follow-up uploads.

Fastest Way Around Both
Since those six files total only ~45 KB (~1,000 lines), pasting the text directly into the chat box bypasses file-upload parsing completely. Run this from your repo root—it uses Python to auto-decode either UTF-16 or UTF-8-with-BOM into clean, BOM-less UTF-8 and copies the result straight to your Windows clipboard:

PowerShell
.\TakeFive\runtime\inference-env\Scripts\python.exe -c "import pathlib; files = ['TakeFive/takefive/story_audio.py','TakeFive/takefive/scene_director.py','TakeFive/takefive/extension.py','TakeFive/takefive/casting.py','TakeFive/steering/sets.py','.omp/hooks/post/unsloth-log.ts']; parts = []; [parts.append(f'===== {f} =====\n' + (raw := pathlib.Path(f).read_bytes()).decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')) for f in files]; pathlib.Path('takefive-missing-clean.txt').write_text('\n\n'.join(parts), encoding='utf-8', newline='\n')"
Get-Content -Raw -Encoding utf8 takefive-missing-clean.txt | Set-Clipboard
Then just press Ctrl+V directly into your reply here (no file attachment needed). If .omp/hooks/post/unsloth-log.ts is at a slightly different relative path, adjust that last list entry and paste away.

===== TakeFive/takefive/story_audio.py =====

"""Schedule dialogue once on the film clock and derive the dry camera guides from it."""

import math

import shutil

import subprocess



import numpy as np



from .audio import RATE, read_wav, save_wav, speech

from .script import FPS, binary, dump





FRAME = RATE // FPS

VOICES = {"Kristin":"en_US-kristin-medium","Ryan":"en_US-ryan-medium"}





def timing_for(shots, recordings):

lengths, starts, offsets = [], [], []

first = previous_end = 0

for index, (shot, recording) in enumerate(zip(shots, recordings, strict=True)):

duration = shot["seconds"] * FPS

size = len(recording) if recording is not None else 0

onset = None

if size:

across = shot["delivery"] == "across_cut" and index+1 < len(shots)

delay = round((1.0 if shot["delivery"] == "after_beat" else .4)*RATE)

earliest = max(first+delay, previous_end+round(.22*RATE))

tail = min(round(.65*RATE), size//3) if across else 0

duration = max(duration, math.ceil((earliest-first+size-tail)/FRAME))

onset = first+duration*FRAME+tail-size if across else earliest

previous_end = onset+size

# A line can bridge into a silent last shot.

if index+1 == len(shots):

duration = max(duration, math.ceil((previous_end-first+RATE*.2)/FRAME))

starts.append(first//FRAME)

lengths.append(duration)

offsets.append(onset)

first += duration*FRAME

return {"fps":FPS,"rate":RATE,"lengths":lengths,"starts":starts,"frames":first//FRAME,

"speech_samples":offsets}





def add_audio(track, source, start, gain=1.0):

left, right = max(0,start), min(len(track),start+len(source))

if right > left:

track[left:right] += source[left-start:right-start]*gain





def performance(line, cache, recording):

if recording is not None:

if str(recording).casefold().endswith(".mp3"):

# A shot cannot exceed 15 seconds. Decode one extra second so

# oversize lines reach the normal duration check without truncating a take.

decoded = subprocess.run([binary("ffmpeg"),"-v","error","-xerror","-nostdin",

"-f","mp3","-i",str(recording),"-map","0:a:0","-t","16",

"-ac","1","-ar",str(RATE),"-f","s16le","pipe:1"],capture_output=True)

if decoded.returncode:

raise ValueError(f"Cannot decode MP3 for {line['id']}: {recording}")

samples,rate = np.frombuffer(decoded.stdout,dtype="<i2").astype(float)/32768,RATE

else:

samples, rate = read_wav(recording)

if not len(samples) or np.max(np.abs(samples)) < .001:

raise ValueError(f"Empty performance for {line['id']}")

if rate != RATE:

samples = np.interp(np.arange(round(len(samples)*RATE/rate))*rate/RATE, np.arange(len(samples)), samples)

else:

notes = {s.strip().lower() for s in line.get("tone","").split(",")}

pace = 1.15 if "slow" in notes else .91 if "quick" in notes else 1.

spoken = line.get("spoken_text",line["text"])

_, samples, _ = speech({"voice":VOICES[line["voice"]],"line":spoken,"length_scale":pace},cache)

# Match the level of the voiced portion without turning pauses into noise.

active = samples[abs(samples) > .012]

if not len(active):

raise ValueError(f"Silent performance for {line['id']}")

return samples * min(.86/np.max(abs(samples)), .155/np.sqrt(np.mean(active**2)))





def speech_features(signal):

# 25 ms windows at 100 Hz. Compare vocal timbre as well as energy.

frames = np.lib.stride_tricks.sliding_window_view(np.pad(signal,(600,600)),1200)[::480]

spectrum = abs(np.fft.rfft(frames*np.hanning(1200)))[:,:192]

bands = np.log1p(spectrum.reshape(len(frames),32,6).sum(axis=2))

return bands/(np.linalg.norm(bands,axis=1,keepdims=True)+1e-6)





def word_boundary(line,signal,cache):

# Align scratch readings of both phrases against the uninterrupted take.

# Only the original full recording is used for performance and the mix.

suffix = line["cut_before"]

prefix = line["text"][:-len(suffix)].strip()

def reference(text):

part = dict(line,text=text,spoken_text=text)

return speech_features(performance(part,cache,None))

a,b = reference(prefix),reference(suffix)

target = speech_features(signal)

def costs(ref,track):

prev = np.full(len(track)+1,np.inf)

prev[0] = 0.

for frame in ref:

# Diagonal steps advance both recordings. A small warp penalty

# absorbs pauses and different word lengths near the join.

penalty = 1.-track@frame

candidate = np.minimum(prev[:-1],prev[1:]+.11)+penalty

acc = np.cumsum(penalty+.11)

prev[1:] = acc+np.minimum.accumulate(candidate-acc)

prev[0] = np.inf

return prev

split = costs(a,target)+costs(b[::-1],target[::-1])[::-1]

index = int(np.argmin(split))

boundary = index*480

if not FRAME<=boundary<=len(signal)-FRAME:

raise ValueError(f"{line['id']} could not align [cut] inside the recording")

return boundary





def write_performances(shots, output, cache, seed, recordings=None):

"""Use the same sample positions for dialogue, the editor and H3's dry stems."""

recordings = recordings or {}

cache.mkdir(parents=True,exist_ok=True)

voices = output/"voices"

voices.mkdir(exist_ok=True)

events, audio, starts, lengths = [], {}, [], []

unknown = recordings.keys() - {l["id"] for shot in shots for l in shot["lines"]}

if unknown:

raise ValueError(f"Unknown recording IDs: {sorted(unknown)}")

first = end = 0

for i,shot in enumerate(shots):

starts.append(first//FRAME)

lines = shot["lines"]

tight = bool(lines and (lines[0]["delivery"]=="tight" or lines[0].get("cut_before")))

minimum = round((shot["seconds"] or (0.75 if tight else 4.2 if lines else 2.8))*FPS)

length = minimum

for j,line in enumerate(lines):

key = line["id"]

signal = performance(line,cache,recordings.get(key))

save_wav(voices/(key+".wav"),signal)

audio[key] = signal

delay = .78 if line["delivery"]=="after_beat" else .32

if line["delivery"]=="tight":

onset = max(first+2*FRAME, end+3*FRAME if end else 0)

else:

onset = max(first+round(delay*RATE),end+round((.25 if j==0 else delay)*RATE))

across = (line["delivery"]=="across_cut" and j==len(lines)-1 and i+1<len(shots))

tail = min(round(.55*RATE),len(signal)//3) if across else 0

if line.get("cut_before"):

if not across:

raise ValueError("A word cut needs an outgoing line and another shot")

boundary = word_boundary(line,signal,cache)

tail = len(signal)-boundary

# Snap the requested word to a frame, never split the audio.

onset = max(onset,first+minimum*FRAME-boundary)

onset += (-(onset+boundary))%FRAME

elif across:

onset = max(onset,first+minimum*FRAME+tail-len(signal))

end = onset+len(signal)

release = 3*FRAME if tight else round(.38*RATE)

length = max(length, math.ceil((end-first-tail+(0 if across else release))/FRAME))

events.append({**line,"shot":shot["id"],"at_sample":onset,"samples":len(signal),

"source":"recording" if key in recordings else VOICES[line["voice"]]})

# A silent reaction must still contain the complete incoming line.

if not lines and end>first:

length = max(length,math.ceil((end-first)/FRAME))

if length > 15*FPS:

raise ValueError(f"{shot['id']} needs {length/FPS:.1f}s. Split the speech at a sentence or add a cut.")

lengths.append(length)

first += length*FRAME



rng = np.random.default_rng(seed)

mix = np.convolve(rng.normal(0,.009,first),np.ones(24)/24,mode="same")

for event in events:

signal = audio[event["id"]]

if event["mode"]=="radio":

low = np.convolve(signal,np.ones(6)/6,mode="same")

signal = .5*np.tanh(3*(low-np.convolve(low,np.ones(92)/92,mode="same")))

add_audio(mix,signal,event["at_sample"])

for shot,start,length in zip(shots,starts,lengths,strict=True):

practical(mix,shot,start*FRAME,length*FRAME,rng)

guide = np.zeros(length*FRAME)

for event in events:

if event["mode"]=="onscreen" and shot["visible"]==[event["speaker"]]:

add_audio(guide,audio[event["id"]],event["at_sample"]-start*FRAME)

save_wav(output/(shot["id"]+"-camera.wav"),guide)

save_wav(output/"mix.wav",mix/max(1.,np.max(abs(mix))/.96))

dump(output/"dialogue.json",events)

return {"fps":FPS,"rate":RATE,"frames":first//FRAME,"lengths":lengths,"starts":starts},events





def practical(track, shot, first, length, rng):

cue = shot["cue"]

if cue == "none":

return

if cue=="typing":

# Each switch has a short downstroke and a lighter spring return.

at = .025

while at+.12 < length/RATE-.16:

pitch = rng.uniform(540,830)

for offset,gain in ((0,.085),(.063,.036)):

t = np.arange(round(RATE*.055))/RATE

tap = (np.sin(2*np.pi*pitch*t)+.5*np.sin(2*np.pi*3.7*pitch*t)

+rng.normal(0,.64,len(t)))*np.exp(-125*t)

add_audio(track,tap,first+round((at+offset)*RATE),gain)

at += rng.uniform(.105,.205)

return

if cue in ("rain","wind","static"):

noise = rng.normal(0,.07,length)

window = {"rain":8,"wind":160,"static":3}[cue]

sound = np.convolve(noise,np.ones(window)/math.sqrt(window),mode="same")*.36

fade = min(RATE//3, length//2)

sound[:fade] *= np.linspace(0,1,fade)

sound[-fade:] *= np.linspace(1,0,fade)

add_audio(track,sound,first)

return

hz, decay, volume = {"knock":(142,15,.18),"footsteps":(84,16,.12),

"door":(103,9,.13),"bell":(820,4,.09),"click":(420,45,.09)}[cue]

t = np.arange(round(RATE*.65))/RATE

hit = (np.sin(2*np.pi*hz*t)+.39*rng.normal(size=len(t)))*np.exp(-t*decay)*volume

offsets = [.45,.80,1.16] if cue=="knock" else (np.arange(.35,length/RATE-.20,.54)

if cue=="footsteps" else [.65])

for delay in offsets:

add_audio(track,hit,first+round(delay*RATE))





def write_audio(plan, names, output, cache, seed):

cache.mkdir(parents=True,exist_ok=True)

voices = output/"voices"

voices.mkdir(exist_ok=True)

by_person = {p["name"]:VOICES[p["voice"]] for p in plan["people"]}

shots = plan["shots"]

recordings = []

for name, shot in zip(names,shots,strict=True):

if not shot["line"]:

recordings.append(None)

continue

path, samples, visemes = speech({"voice":by_person[shot["speaker"]],"line":shot["line"]},cache)

recordings.append(samples)

shutil.copyfile(path,voices/(name+".wav"))

dump(voices/(name+".mouth.json"),visemes)

timing = timing_for(shots,recordings)

rng = np.random.default_rng(seed)

mix = np.convolve(rng.normal(0,.008,timing["frames"]*FRAME),np.ones(24)/24,mode="same")

events = []

for i,(shot, recording) in enumerate(zip(shots,recordings,strict=True)):

first, length = timing["starts"][i]*FRAME, timing["lengths"][i]*FRAME

practical(mix,shot,first,length,rng)

if recording is None:

continue

onset = timing["speech_samples"][i]

signal = recording

if shot["mode"] == "radio":

# Only the audible receiver is filtered. The sender's dry recording stays intact.

low = np.convolve(recording,np.ones(6)/6,mode="same")

high = low-np.convolve(low,np.ones(92)/92,mode="same")

signal = np.tanh(high*3.0)*.56

add_audio(mix,signal,onset,.84)

events.append({"shot":names[i],"speaker":shot["speaker"],"mode":shot["mode"],

"text":shot["line"],"voice":by_person[shot["speaker"]],

"at_sample":onset,"samples":len(recording)})

mix[-2400:] *= np.linspace(1,0,2400)

save_wav(output/"mix.wav",mix/max(1.0,float(np.abs(mix).max())/.96))

for i,(name,shot) in enumerate(zip(names,shots,strict=True)):

start = timing["starts"][i]*FRAME

guide = np.zeros(timing["lengths"][i]*FRAME)

for j,source in enumerate(shots):

if source["mode"]=="onscreen" and (j==i or shot["visible"]==[source["speaker"]]):

add_audio(guide,recordings[j],timing["speech_samples"][j]-start)

save_wav(output/(name+"-camera.wav"),guide)

dump(output/"dialogue.json",events)

return timing





===== TakeFive/takefive/scene_director.py =====

"""Compile constrained scene decisions into existing screenplay shots."""

from pathlib import Path

import json

import re

from .director import record, choice, TEXT

from .script import digest, WORK



SKILL = Path(__file__).with_name("scene-direction.md")

PERFORM = {

"still":"Hold eye contact and breathe quietly.",

"listen":"Listen, tilt the head slightly, then settle.",

"lean":"Shift weight toward the other person, shoulders following.",

"release":"Lower the hand from the collar and let the shoulders fall.",

"down":"Drop the gaze briefly, then meet the other person's eyes.",

}

VIEWS = {"angled":"medium","shoulder":"medium","tight":"close","pair":"medium"}

LENS = {"wide":"35","insert":"41","medium":"42","close":"52"}

PACING = {"natural":"early","brisk":"tight","bridge":"across_cut","hold":"after_beat"}



def specification(plan):

shots = plan["shots"]

cast = list(plan["state"]["people"])

fields,beats,local = {},[],{}

for i,s in enumerate(shots):

key = s["id"]

lines = s["lines"]

solo = len(s["visible"])==1

pair = len(cast)==2

spoken = any(l["mode"]=="onscreen" for l in lines)

fixed = s.get("camera_lock") or s["camera"]=="insert" or s.get("lens")

coverage = ["written"]

if solo and not fixed:

coverage = ["angled","tight"]

if pair and not s["props"] and spoken:

coverage += ["shoulder"]

if not fixed and len(s["visible"])==2 and pair and not spoken:

coverage = ["pair"]

responses = ["still"]

if solo and not s["props"] and s["cue"]!="typing":

responses += ["listen","lean","down"]

if re.search(r"bow tie|collar",s["action"],re.I):

responses.append("release")

pacing = ["written"]

if spoken and lines[-1]["delivery"]=="early":

pacing = ["natural","brisk","hold"]

if (not any(l["delivery"]=="across_cut" for b in shots for l in b["lines"])

and i+1<len(shots) and shots[i+1]["place"]==s["place"] and shots[i+1]["visible"] and lines[-1]["speaker"] not in shots[i+1]["visible"]):

pacing.append("bridge")

endings = ["written"] if s.get("end_frame_note") else ["free","pose"]

if "release" in responses and not fixed:

coverage = [v for v in coverage if v!="tight"]

responses = ["release"]

fields[key] = record(coverage=choice(coverage),response=choice(responses),

cue=choice(["before","speech","after"]),pacing=choice(pacing),

end=choice(endings),ending=TEXT,reason=TEXT)

beat = {k:s.get(k) for k in ("id","place","visible","action","props","camera","lens","cue","end_frame_note")}

beat["wardrobe"] = s["wardrobe"]

beat["duration"] = s.get("seconds")

beat["lines"] = [{k:l[k] for k in ("id","speaker","text","mode","delivery","tone")} for l in lines]

beats.append(beat)

returning = any(b["visible"]==s["visible"] and b["place"]==s["place"] for b in beats[:-1])

automatic = ("tight" if returning and "tight" in coverage else

"shoulder" if "shoulder" in coverage and i%2 else coverage[0])

local[key] = dict(coverage=automatic,

response="release" if "release" in responses else "still",cue="speech",

pacing=pacing[0],end=endings[0],ending=s["action"][:300],

reason="Hold the written action and preserve screen direction.")

if not any(r["coverage"]=="shoulder" for r in local.values()):

for k,spec in fields.items():

if "shoulder" in spec["properties"]["coverage"]["enum"]:

local[k]["coverage"] = "shoulder"

break

scene = dict(cast=cast,places=plan["state"]["places"],beats=beats)

return scene,record(**fields),local



def review(answer,schema):

from steering.openrouter_client import check_shape

check_shape(answer,schema)

for name,r in answer.items():

if len(r["reason"].split())<3 or (r["end"]=="pose" and len(r["ending"].split())<3) or any(len(r[k])>420 for k in ("reason","ending")):

raise ValueError(f"{name} needs concise motivation and end pose")

available = sum("shoulder" in spec["properties"]["coverage"]["enum"] for spec in schema["properties"].values())

if available>=3 and not any(r["coverage"]=="shoulder" for r in answer.values()):

raise ValueError("Include an over-the-shoulder angle for one exchange")

if sum(r["pacing"]=="bridge" for r in answer.values())>1:

raise ValueError("Use at most one dialogue bridge")



def beat_dependencies(plan,scene,schema):

"""Include neighboring staging and the latest physical state for returning actors."""

state = plan["state"]

keys,marks = {},{}

for i,(beat,shot) in enumerate(zip(scene["beats"],plan["shots"],strict=True)):

key = beat["id"]

roles = list(beat["visible"])

if "shoulder" in schema["properties"][key]["properties"]["coverage"]["enum"]:

roles = scene["cast"]

cast = {n:state["people"][n]["appearance"] for n in roles}

carried = {n:marks.get((beat["place"],n)) for n in roles}

props = {n:state["props"][n]["appearance"] for n in beat["props"]}

adjacent = [b for b in scene["beats"][max(0,i-1):i+2] if b["place"]==beat["place"]]

keys[key] = digest(beat,schema["properties"][key],scene["places"][beat["place"]],

adjacent,cast,carried,props,shot["lines"])

for n in beat["visible"]:

marks[beat["place"],n] = digest(beat["action"],beat["wardrobe"],beat["props"],

beat["end_frame_note"],beat["lens"])

return keys





def revise_saved(saved,keys,schema,local):

prior = saved.get("dependencies")

if not prior:

raise ValueError("Replay the original script once to save per-shot dependencies")

kept = {k for k in keys if prior.get(k)==keys[k] and k in saved["decisions"]}

answer = {k:saved["decisions"][k] if k in kept else local[k] for k in keys}

# A changed beat may have supplied the only shoulder angle in the old cut.

eligible = [k for k in keys if "shoulder" in schema["properties"][k]["properties"]["coverage"]["enum"]]

if len(eligible)>=3 and not any(r["coverage"]=="shoulder" for r in answer.values()):

target = next((k for k in eligible if k not in kept),None)

if target:

answer[target]["coverage"] = "shoulder"

return answer,[k for k in keys if k not in kept]





def direct(plan,args):

scene,schema,local = specification(plan)

skill = SKILL.read_text(encoding="utf8")

signature = digest(scene,schema)

keys = beat_dependencies(plan,scene,schema)

revised = []

model,receipt = "local",None

if getattr(args,"reuse_unchanged",False) and not args.reuse_direction:

raise ValueError("--reuse-unchanged requires --reuse-direction")

if args.reuse_direction:

saved = json.loads(args.reuse_direction.read_text(encoding="utf8"))["scene_direction"]

if getattr(args,"reuse_unchanged",False):

answer,revised = revise_saved(saved,keys,schema,local)

print("Local revision of",", ".join(revised) or "no shots",flush=True)

else:

if saved["input"]!=signature or saved.get("dependencies",keys)!=keys:

raise ValueError("Scene changed. Use --reuse-unchanged or replan.")

answer = saved["decisions"]

model = "saved"

elif args.director_model:

from steering.openrouter_client import CloudPlanner,OpenRouter

model = args.director_model

director = CloudPlanner(OpenRouter(args.director_key_file),model)

text = json.dumps(scene,ensure_ascii=False)

for attempt in range(2):

try:

answer = director.ask(skill,text,schema,args.seed,WORK/"camera-notes",max(2048,len(scene["beats"])*240),

lambda data:review(data,schema),budget=args.director_budget)

break

except ValueError as exc:

if attempt or "incomplete or invalid plan" not in str(exc):

raise

text += "\nCorrect this validation failure: "+str(exc)[:250]

receipt = director.receipts[-1]

print("Direction receipt",receipt["id"],receipt["usage"].get("cost"),flush=True)

else:

answer = local

review(answer,schema)

plan["scene_direction"] = dict(version=1,skill=digest(skill),input=signature,model=model,

decisions=answer,receipt=receipt,dependencies=keys,revised=revised)

notes = {}

for s in plan["shots"]:

key = s["id"]

row = answer[key]

view = row["coverage"]

focus = next(iter(s["visible"]),None)

if view!="written":

s["camera"] = VIEWS[view]

s["coverage"] = view

if len(scene["cast"])==2:

s["partner"] = next(n for n in scene["cast"] if n!=focus)

if view=="pair":

s["view"] = None

s["countershot"] = False

if row["pacing"]!="written":

for line in s["lines"]:

if line["delivery"]=="early":

line["delivery"] = PACING[row["pacing"]] if line is s["lines"][-1] else "tight"

if view=="shoulder":

person = plan["state"]["people"][s["partner"]]

s["foreground"] = person["wardrobe"] or person["appearance"]

# A bridge cuts away while the actor is still speaking. Forcing a

# resting pose here can create a second cut or suppress the last word.

if (row["end"]=="free" or (row["end"]=="pose" and

any(line["delivery"]=="across_cut" for line in s["lines"]))):

s["end_frame_note"] = "free"

if focus and len(s["visible"])==1 and row["response"]!="still":

s["performance"] = dict(response=row["response"],cue=row["cue"])

if row["response"]=="release":

s["opening"] = f"{focus} has one hand at the collar."

notes[key] = dict(lens=LENS[s["camera"]],ending=row["ending"])

return notes



def shot_list(plan):

lines = ["# Scene direction",""]

if revised := plan["scene_direction"].get("revised"):

lines.extend(["Replanned locally after script changes — "+", ".join(revised),""])

for s in plan["shots"]:

r = plan["scene_direction"]["decisions"][s["id"]]

ids = ", ".join(l["id"] for l in s["lines"]) or "silent"

end = "free" if s.get("end_frame_note","").lower()=="free" else r["end"]

lines.append(f"- {s['id']} ({ids}) / {s.get('coverage',r['coverage'])} / {r['response']} {r['cue']} / {r['pacing']} / {end} — {r['reason']}")

return "\n".join(lines)+"\n"





===== TakeFive/takefive/extension.py =====

"""Carry an existing edit forward without sending its shots through inference again."""

import shutil

import wave



from .casting import read_json, verified

from .finishing import write_shot_list

from .script import dump, shot_ids

from .story_audio import FRAME, RATE





def prefix(project, width, height):

receipt = read_json(project/"run.json")

media = receipt["media"]

if (media["width"],media["height"]) != (width,height):

raise ValueError("Use the same preview or production size as the edit being extended")

verified(project/"film.mp4",receipt["sha256"])

cut = (project/receipt["edit"]).resolve()

if not cut.is_relative_to((project/"edits").resolve()):

raise ValueError("The saved edit must live in this project's edits directory")

scene = read_json(cut/"scene.json")

spec = read_json(cut/"render.json")

names = shot_ids(scene)

if sum(spec["timing"]["lengths"])!=media["frames"] or len(names)!=len(spec["timing"]["lengths"]):

raise ValueError("Previous shot lengths disagree with the published film")

for name in names:

path = cut/"shots"/(name+".mp4")

if "edit_sha256" in receipt:

verified(path,receipt["edit_sha256"][name])

elif not path.is_file():

raise ValueError(f"Missing previous shot {name}")

return receipt,cut,scene,spec





def prepend(base, project, previous):

"""Only the new shots were staged and rendered. Restore the original edit before finishing."""

receipt,cut,old,old_spec = base

scene,spec = read_json(project/"scene.json"),read_json(project/"render.json")

names = shot_ids(old)

scene["shots"] = old["shots"]+scene["shots"]

all_names = shot_ids(scene)

timing,before = spec["timing"],old_spec["timing"]

frames = before["frames"]

timing["frames"] += frames

timing["lengths"] = before["lengths"]+timing["lengths"]

timing["starts"] = before["starts"]+[frames+t for t in timing["starts"]]

spec["shot_keys"] = old_spec["shot_keys"]

(project/"shots").mkdir(exist_ok=True)

for name in names:

shutil.copyfile(cut/"shots"/(name+".mp4"),project/"shots"/(name+".mp4"))

shutil.copyfile(cut/(name+"-camera.wav"),project/(name+"-camera.wav"))

shutil.copyfile(previous/"looks"/(name+".png"),project/"looks"/(name+".png"))

shutil.copytree(cut/"voices",project/"voices",dirs_exist_ok=True)

events = read_json(previous/"dialogue.json")

events.extend({**e,"at_sample":e["at_sample"]+frames*FRAME} for e in read_json(project/"dialogue.json"))

with wave.open(str(project/"joined.wav"),"wb") as output:

output.setparams((1,2,RATE,0,"NONE",""))

for parent,expected in ((cut,frames),(project,timing["frames"]-frames)):

with wave.open(str(parent/"mix.wav"),"rb") as source:

if source.getparams()[:4] != (1,2,RATE,expected*FRAME):

raise ValueError(f"Soundtrack length or sample format changed in {parent}")

output.writeframes(source.readframes(source.getnframes()))

(project/"joined.wav").replace(project/"mix.wav")

dump(project/"scene.json",scene)

dump(project/"render.json",spec)

dump(project/"dialogue.json",events)

dump(project/"extension.json",{"version":previous.name,"film_sha256":receipt["sha256"],

"retained_shots":names,"retained_frames":frames})

write_shot_list(project, all_names, timing["lengths"])

return timing





===== TakeFive/takefive/casting.py =====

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





===== TakeFive/steering/sets.py =====

"""Build each named location once. Marks and prop geometry share the same local coordinates."""

import math

import re

from mathutils import Vector

from takefive import stage





def build_prop(name, spec):

"""One editable stand-in for a declared object. Its origin is the grip."""

root = stage.empty("Prop / "+name)

text = f"{name} {spec['appearance']}".lower()

shade = spec["shade"]

brass = "DEA83F"

if re.search(r"\bkey\b",text):

# The key and tag hang from the same ring throughout the edit.

for i in range(16):

a,b = math.tau*i/16,math.tau*(i+1)/16

stage.bar("Ring",(.023*math.cos(a),0,.023*math.sin(a)),

(.023*math.cos(b),0,.023*math.sin(b)),.0038,brass,root)

if "fob" in text or "tag" in text:

tag = stage.box("Fob",(0,0,-.086),(.083,.009,.083),shade,root)

tag.rotation_euler.y = math.pi/4 if "diamond" in text else 0

stage.bar("Loop",(0,0,-.016),(0,0,-.05),.008,shade,root)

stage.bar("Key",(0,-.012,-.016),(.028,-.012,-.120),.006,brass,root)

stage.box("Teeth",(.035,-.012,-.108),(.025,.009,.017),brass,root)

elif "pendant" in text:

for side in (-1,1):

stage.bar("Chain",(side*.055,0,.18),(0,0,-.044),.002,brass,root)

wing = stage.oval("Charm",(side*.018,0,-.056),(.026,.009,.009),brass,root)

wing.rotation_euler.y = -side*.5

elif "wristband" in text:

for x,stripe in ((-.035,"E08396"),(.035,"467ECB")):

stage.box("Band",(x,0,-.065),(.041,.006,.15),"F3F2EB",root)

stage.box("Stripe",(x,-.004,-.065),(.009,.004,.15),stripe,root)

else:

stage.box(name,(0,0,-.058),(.159,.009,.097),shade,root)

if "seal" in text:

stage.oval("Seal",(0,-.006,-.055),(.015,.005,.015),"D4A94D" if "gold" in text else "AB2532",root)

return root





def insert_mark(shot, room):

place = shot["placement"]

if place=="lock":

return room["marks"]["door"]+Vector((-.45*room["sign"],.49,.88))

if shot.get("slide"):

return room["marks"]["work"]+Vector((0,.64,1.048))

return room["marks"]["work"]+Vector((0,.66,{"table":.884,"palm":1.07,"hanging":1.32}[place]))





def insert_support(shot, room, cast):

"""Support a detail shot with a lock or hand, inside its own cut."""

pos = insert_mark(shot,room)

root = stage.empty(shot["id"]+" / Insert")

if shot["placement"]=="lock":

stage.oval("Keyhole",(0,.054,.007),(.041,.034,.068),"A7834B",root)

stage.bar("Pin",(0,0,0),(0,.056,0),.009,"513A2A",root)

elif shot["placement"]=="palm":

actor = cast.get(next(iter(shot["props"].values())),{})

skin = actor.get("skin","BE9370")

stage.oval("Palm",(0,-.064,-.05),(.082,.106,.033),skin,root)

for i in range(4):

stage.oval("Finger",((i-1.5)*.034,.032,-.039),(.018,.066,.019),skin,root)

stage.oval("Thumb",(-.072,-.062,-.028),(.022,.057,.021),skin,root)

stage.bar("Cuff",(0,-.12,-.065),(0,-.48,-.09),.075,actor.get("coat","445563"),root)

elif shot.get("slide"):

for i,name in enumerate(shot["hands"]):

actor = cast[name]

side = 1 if i==0 else -1

hand = stage.empty("Slide" if i==0 else "Receive", (0,0,0),root)

skin = actor["skin"]

stage.oval("Palm",(0,side*.134,.011),(.054,.068,.026),skin,hand)

for j in range(4):

stage.oval("Finger",((j-1.5)*.023,side*(.067+.009*abs(j-1)),0),(.012,.054,.012),skin,hand)

stage.oval("Thumb",(side*.051,side*.099,.003),(.019,.044,.017),skin,hand)

stage.bar("Cuff",(0,side*.175,.017),(0,side*.53,.068),.056,actor["coat"],hand)

if i:

hand.location = (.065,-.221,0)

else:

hand["slides_prop"] = True

return root,pos





def build(name, spec, offset):

root = stage.empty(name, (offset,0,0))

sign = -1 if spec["door_side"]=="left" else 1

outdoor = spec["kind"] in ("street","snow_exterior")

snowy = spec["kind"] in ("radio_room","snow_exterior")

door_x, work_x = 1.65*sign, -1.32*sign

def box(label, pos, size, color, parent=root):

return stage.box(name+" / "+label, pos, size, color, parent)

def oval(label, pos, size, color):

return stage.oval(name+" / "+label, pos, size, color, root)

def wall_section(left, right, z, height):

box("Wall", ((left+right)/2,1.74,z), (right-left,.18,height), "83979D" if snowy else "C4BBAA")

box("Ground", (0,0,-.08), (17,14,.16), "C5D2D6" if spec["kind"]=="snow_exterior" else "858785")

# A physical gap behind the animated leaf allows a person to cross the threshold.

wall_section(-6,door_x-.67,1.8,3.6)

wall_section(door_x+.67,6,1.8,3.6)

wall_section(door_x-.67,door_x+.67,2.98,1.24)

for side in (-1,1):

box("Door casing", (door_x+side*.663,1.61,1.17), (.086,.18,2.34), "46545B")

box("Door casing", (door_x,1.61,2.34), (1.41,.18,.10), "46545B")

pivot = stage.empty(name+" / Door hinge",(door_x+sign*.62,1.66,0),root)

box("Door leaf",(-sign*.62,0,1.14),(1.24,.10,2.28),spec["door_hex"],pivot)

for y in (-.065,.065):

box("Door glazing",(-sign*.62,y,1.66),(.50,.045,.49),"BDD3D5",pivot)

box("Door handle",(-sign*1.07,1.5*y,.99),(.19,.08,.04),"D1BD87",pivot)

box("Beyond the doorway",(door_x,4.70,1.30),(8,.15,3.20),"CEDBDE" if snowy else "A9B9B7")

reception = not outdoor and re.search(r"\b(?:front|reception) desk\b",spec.get("description",""),re.I)

wx = work_x

if reception:

box("Upper reverse",(0,-6.84,4.14),(12,.18,1.1),"164C50")

box("Upper wall",(0,1.74,4.14),(12,.18,1.1),"164C50")

box("Teal key wall",(wx,1.57,2.33),(5.0,.10,4.7),"104344")

for col in range(-5,6):

x = wx+col*.22

box("Brass rail",(x,1.49,1.8),(.012,.028,1.42),"D5A153")

for row in range(5):

z = 1.27+row*.26

box("Brass hook",(x,1.46,z),(.06,.045,.036),"F4BA64")

box("Key tag",(x,1.45,z-.064),(.036,.015,.08),"C48742")

for side in (-1,1):

oval("Globe",(wx+side*1.45,1.33,1.93),(.17,)*3,"FFE4A3")

box("Marble column",(wx+side*2.2,-5.8,2.3),(.55,.55,4.6),"255053")

box("Glass entry",(wx+side*.95,-6.49,1.95),(1.88,.08,3.9),"315079")

box("Entry handle",(wx+side*.15,-6.39,1.42),(.045,.08,.85),"DFA84D")

else:

box("Window surround",(wx,1.60,1.80),(1.99,.13,1.03),"465961")

box("Daylight window",(wx,1.49,1.80),(1.84,.055,.88),"C8E0DF")

box("Mullion",(wx,1.44,1.80),(.055,.06,.91),"64787A")

if outdoor:

box("Pavement",(0,-.25,-.010),(13,3.8,.04),"DFE6E7" if snowy else "A4A19A")

box("Curb",(0,-2.10,-.01),(13,.13,.11),"CCD6D4")

for x in (-3.4,3.4):

box("Downpipe",(x,1.55,1.52),(.10,.10,3.04),"586A70")

if snowy:

for i in range(7):

oval("Snowbank",(-3.8+i*1.28,1.33,.04),(.80,.26,.18),"DBE6E5")

else:

wall = "899FA5" if snowy else "C6BDAC"

for side in (-1,1):

box("Side wall",(side*5.94,-2.52,1.80),(.17,8.7,3.6),wall)

box("Reverse wall",(0,-6.84,1.80),(12,.17,3.60),wall)

box("Ceiling",(0,-2.50,4.68 if reception else 3.64),(12,8.85,.13),"C5CAC5")

box("Reverse wall trim",(0,-6.72,.81),(12,.07,.075),"748687" if snowy else "A69983")

box("Notice board",(1.2,-6.7,1.58),(1.45,.10,.70),"667575")

for x,z in ((.78,1.65),(1.13,1.53),(1.52,1.62)):

box("Notice",(x,-6.63,z),(.23,.015,.31),"D5CDAD")

color = "576A73" if snowy else "8E694E"

box("Worktop",(wx,.36,.81),(1.72,.66,.095),color)

for x in (-.73,.73):

box("Desk support",(wx+x,.37,.39),(.10,.58,.78),"5B6363")

box("Desk apron",(wx,.085,.59),(1.59,.075,.35),color)

if reception:

box("Reception ledge",(wx,.23,.99),(4.8,.44,.07),"784429")

box("Walnut fascia",(wx,.045,.54),(4.78,.08,.9),"693925")

box("Brass trim",(wx,.002,.94),(4.78,.016,.032),"DAA651")

else:

box("Seat",(wx,.94,.43),(.43,.44,.07),"49575C")

box("Seat back",(wx,1.13,.76),(.42,.075,.65),"49575C")

for x in (-.16,.16):

for y in (-.15,.15):

box("Chair leg",(wx+x,.94+y,.21),(.044,.044,.42),"4B5456")

box("Cabinet",(3.18*-sign,1.25,.81),(.67,.47,1.62),"7E8987")

if spec["kind"]=="radio_room":

box("Transceiver",(wx+.24,.37,.98),(.57,.32,.25),"374348")

box("Radio display",(wx+.24,.197,1.00),(.28,.025,.095),"7DA598")

stage.bar("Microphone stem",(wx-.37,.33,.85),(wx-.23,.25,1.35),.021,"3F4847",root)

oval("Microphone",(wx-.22,.24,1.41),(.062,.056,.083),"384546")

elif not reception:

box("Desk blotter",(wx-.20,.33,.872),(.58,.39,.012),"3E5359")

box("Documents",(wx+.34,.39,.887),(.31,.24,.035),"E1D8BB")

marks = {"door":(door_x,1.04,0),"outside":(door_x,2.27,0),"visitor":(wx*.44,-.38,0),

"staff":(wx,.93,0),"work":(wx,-.21,0),"center":(0,-.23,0),"left":(-2,-.17,0),

"right":(2,-.17,0),"far":(-sign*2.12,-.48,0)}

marks["staff_back"] = (wx,1.31,0)

if reception:

marks.update(far=(wx,-3.25,0),work=(wx,-.39,0),staff=(wx,.97,0))

if outdoor:

marks.update(door=(door_x,.80,0),outside=(door_x,.69,0))

for key, xyz in marks.items():

marker = stage.empty(name+" / "+key, xyz, root)

marker.empty_display_type = "PLAIN_AXES"

props = {"microphone":Vector((offset+wx-.22,.24,1.41))} if spec["kind"]=="radio_room" else {}

return {"root":root,"hinge":pivot,"sign":sign,"exterior":outdoor,"props":props,

"marks":{k:Vector((x+offset,y,z)) for k,(x,y,z) in marks.items()},"offset":offset}





===== .omp/hooks/post/unsloth-log.ts =====

import type { ExtensionAPI } from "@oh-my-pi/pi-coding-agent";

import { spawn } from "node:child_process";



// Passive OMP hook: audit-log every Unsloth Studio MCP call through the vetted,

// stdlib-only redactor tools/log_mcp.py (never stores secrets). Handlers return

// nothing (no block/override) and the Python write is fire-and-forget, so a tool

// call is never slowed or altered. Project-scoped: discovered at

// <cwd>/.omp/hooks/post/*.ts, so launch OMP from F:/film-pipeline.

//

// Paths default to production but are env-overridable so an offline test can point

// the log at a throwaway dir (FILM_LOG_DIR) without ever touching the truth log.

const SCRIPT = process.env.FILM_LOG_SCRIPT || "F:/film-pipeline/tools/log_mcp.py";

const PY = process.env.FILM_PY || "py";

const LOG_DIR = process.env.FILM_LOG_DIR || "F:/film-pipeline"; // log_mcp writes <LOG_DIR>/logs/

// Broad prefix (same as log_mcp.py SERVER_PREFIX): tolerant of hyphen/underscore in

// the namespaced tool name (mcp__unsloth-studio__ / mcp__unsloth_studio__).

const PREFIX = "mcp__unsloth";



// Correlate pre<->post by tool name in call order. MCP Studio calls are strictly

// sequential, so a FIFO queue per tool name yields a stable synthetic id shared by

// the matching pre and post (log_mcp.py derives duration_s from it). Avoids relying

// on a toolCallId that is documented on tool_result but not guaranteed on tool_call.

let counter = 0;

const pending = new Map<string, string[]>();

function nextId(toolName: string): string {

const q = pending.get(toolName) ?? [];

const id = `${toolName}#${++counter}`;

q.push(id);

pending.set(toolName, q);

return id;

}

function matchId(toolName: string): string {

const q = pending.get(toolName);

if (q && q.length > 0) return q.shift() as string;

return `${toolName}#orphan-${++counter}`; // unmatched result (shouldn't happen); still log

}



function fire(mode: string, payload: unknown): void {

try {

const child = spawn(PY, ["-3", SCRIPT, mode], {

cwd: LOG_DIR,

env: { ...process.env, CLAUDE_PROJECT_DIR: LOG_DIR },

windowsHide: true,

stdio: ["pipe", "ignore", "ignore"],

});

child.on("error", () => {}); // never break a tool call

child.stdin.end(JSON.stringify(payload)); // UTF-8 bytes

} catch {

/* logging must be invisible to the agent */

}

}



export default function (pi: ExtensionAPI): void {

pi.on("tool_call", (event: { toolName: string; input?: unknown }) => {

if (typeof event?.toolName !== "string" || !event.toolName.startsWith(PREFIX)) return;

fire("pre", {

tool_name: event.toolName,

tool_use_id: nextId(event.toolName),

cwd: LOG_DIR,

tool_input: event.input ?? {},

});

});



pi.on(

"tool_result",

(event: { toolName: string; input?: unknown; content?: unknown; isError?: boolean }) => {

if (typeof event?.toolName !== "string" || !event.toolName.startsWith(PREFIX)) return;

fire(event.isError ? "fail" : "post", {

tool_name: event.toolName,

tool_use_id: matchId(event.toolName),

cwd: LOG_DIR,

tool_input: event.input ?? {},

tool_response: event.content ?? null,

});

},

);

}

Seeing those six files closes every major blind spot from the first pass. Several concrete failure modes are hiding in scene_director.py, story_audio.py, casting.py, extension.py, and sets.py—including a few that are likely to break the next Spare Key continuation (05.txt in the hotel suite) as soon as you add a third character or move away from the front desk.   
takefive-all-code.txt
+ 1

1. Five Concrete Bugs & Traps Exposed in These Files
A. Series Cast Accumulation Breaks scene_director.py on Character #3
In screenplay.py, state = deepcopy(prior) carries every character ever declared in earlier episodes forward in plan["state"]["people"]. Now look at scene_director.py:   
takefive-core.txt

Python
cast = list(plan["state"]["people"])
...
pair = len(cast)==2
And later during shot mutation:

Python
if len(scene["cast"])==2:
    s["partner"] = next(n for n in scene["cast"] if n!=focus)
As soon as a series introduces a third role anywhere—even a one-line bellhop in Episode 1 or the son in Episode 5—len(plan["state"]["people"]) becomes 3 for the rest of the series, even in scenes where only June and Eli are in the room. That silently disables shoulder and pair coverage for every future scene and leaves s["partner"] unset.   
takefive-all-code.txt
+ 1

Fix: Derive scene_cast per scene (contiguous beats sharing shot["place"]) from the union of visible and speaking roles in that scene, rather than global plan["state"]["people"].

Strip the pilot heuristics in scene_director.py: Remove the hardcoded re.search(r"bow tie|collar", ...) 
→
→ "release" override, remove the mandatory OTS quota (Include an over-the-shoulder angle for one exchange), and replace the hard cap of one dialogue bridge per episode (sum(r["pacing"]=="bridge" ...) > 1) with a local rule preventing consecutive bridges.

B. The Two-Actor Speaking Trap Across screenplay.py and story_audio.py
Look at how onscreen speech is gated across three files:

screenplay.py::_beat() forces if speakers: visible = [speakers[0]], silently deleting co-present actors from visible even if the writer explicitly asked for Camera: wide with two characters in the action line.   
takefive-core.txt

story_audio.py::write_performances() gates H3's dry audio stem on if event["mode"]=="onscreen" and shot["visible"]==[event["speaker"]]: (and story_pictures.py uses the exact same single-element list equality check).   
takefive-all-code.txt

If two actors are ever visible in a shot (shot["visible"] == ["June", "Eli"]) while one speaks onscreen, shot["visible"] == [event["speaker"]] evaluates to False. shotXXX-camera.wav is written as pure silence, story_pictures.py injects "Silent reaction, mouth closed, nobody speaks", and MiniMax H3 clamps the speaker's mouth shut while their line plays on mix.wav.   
takefive-all-code.txt

Fix: Change the camera.wav routing condition to event["speaker"] in shot["visible"] whenever the shot uses single-face framing (shoulder, where the listener is turned away) or when H3 prompt speaker-binding (S1 vs. S2) is active, and stop screenplay.py from erasing co-present actors when Camera: wide or medium is explicitly locked.   
takefive-all-code.txt
+ 1

C. Four Audio & Lip-Sync Hazards in story_audio.py
Keeping lip-sync native to MiniMax H3 (LCH3AudioSync) means H3's mouth quality is bounded by the timing and cleanliness of voices/*.wav and *-camera.wav. story_audio.py currently has four issues:   
takefive-all-code.txt
+ 1

word_boundary() aligns [cut] using scratch Piper renders: Even when a user supplies --recording shot001-l1=human.wav (or you upgrade to a cloned voice), word_boundary() calls performance(part, cache, None)—synthesizing two scratch Piper phrases (prefix and suffix) and running spectral DTW against signal. Aligning synthetic Piper timbre against a different human or cloned voice is brittle, and synthesizing half-sentences alters TTS prosody right at the cut point.

Untrimmed TTS dead air stacks with fixed timeline padding: performance() normalizes active samples (abs(samples) > .012) without trimming leading or trailing silence. write_performances() then adds .32s (early) or .78s (after_beat) lead-in plus .38s release padding on top of whatever dead air Piper or an MP3 encoder already left in the clip—explaining the sluggish pauses on short exchanges in Night Desk.   
takefive-all-code.txt
+ 1

Aliased linear resampling (np.interp): Line 64 resamples non-48 kHz audio with np.interp(...). Linear interpolation without an anti-aliasing low-pass filter folds high-frequency artifacts into the waveform fed to minimax_h3_audio_vae_fp32 and mix.wav. Use scipy.signal.resample_poly (already imported in sync_mouth.py) or ffmpeg -ar 48000.   
takefive-all-code.txt
+ 1

Wasted Rhubarb CPU runs: performance() calls _, samples, _ = speech(...), which executes rhubarb viseme extraction on every new line only to discard the third tuple element. Drop Rhubarb from the H3 path completely.   
takefive-core.txt

D. sets.py Builds an Office Inside Every Non-Lobby Location
Inspecting sets.py explains why moving beyond The Spare Key's lobby is risky right now:

sets.py::build() only knows three indoor layouts: reception (triggered by "front|reception desk", which builds the exact teal 55-key hook wall, marble columns, and walnut counter from The Spare Key), radio_room (transceiver + mic), and a single generic interior (which places an office desk, blotter, document stack, grey filing cabinet, and notice board in every room).

If you run spare-key/05.txt in the hotel suite or corridor, Blender builds an office desk, filing cabinet, and notice board.   
takefive-all-code.txt
+ 1

Similarly, build_prop() only models key, pendant, wristband, and a fallback 15.9 × 0.9 × 9.7 cm flat box (envelope). Any new @prop (@mug, @gun, @phone, @lantern) renders in Blender guides and insert layouts as a flat envelope slab.

E. extension.py Splices Independently Normalized Audio Mixes Without Crossfades
In story_audio.py, mix.wav is peak-normalized per run (mix / max(1., np.max(abs(mix)) / .96)). When extension.py::prepend() joins an existing edit with newly extended shots, it concatenates the raw WAV frames of cut/mix.wav and project/mix.wav byte-for-byte. If Part 1 had a loud knock cue or raised voice and Part 2 is quiet dialogue, the background room-tone noise floor jumps audibly at the cut and risks a zero-crossing click. Store unnormalized float stems (or record the normalization gain scalar in render.json) and apply a 15–20 ms equal-power crossfade across the room-tone bed at extension joins.

2. Fixing --reuse-unchanged and Leveraging Your Unsloth Studio Setup
Seeing scene_director.py alongside .omp/hooks/post/unsloth-log.ts connects two major pieces of your stack:

Why --reuse-unchanged Currently Degrades Edited Scenes:
In scene_director.py::beat_dependencies(), keys is indexed by positional beat["id"] (shot001, shot002), and adjacent hashes neighboring beat dicts that also embed positional shot and line IDs (shot002-l1). Inserting one beat invalidates every downstream key. Worse, when a beat does change, revise_saved() does:

Python
answer = {k:saved["decisions"][k] if k in kept else local[k] for k in keys}
Instead of re-directing only the dirty beat(s) with an LLM, it silently falls back to local[k]—the static i % 2 heuristic with response="still".

Fix: Key beat_dependencies() on content/anchor beat_ids (stripping positional indices from adjacent hashes), and add a partial-window LLM call that sends (dirty_beat + frozen_prev_decision + frozen_next_decision) to your local GGUF planner so local edits get real direction rather than still fallbacks.

Wire scene_director.py Into Local llama-completion -ngl 99 + Unsloth LoRA:
specification(plan) already builds the exact flat JSON Schema (record(**fields)) that director.py::ask() passes to llama-completion -jf. Right now scene_director.py only calls CloudPlanner(OpenRouter) or local heuristics. Adding a --director-model local branch calling director.ask(..., ngl=99) takes ~15 lines of code and uses 0 MiB of VRAM during ComfyUI execution because planning finishes before ComfyUI starts.
Furthermore, since .omp/hooks/post/unsloth-log.ts shows you already run Unsloth Studio via MCP on F:/film-pipeline, you have an ideal local fine-tuning loop: export approved (scene_json_input -> director_decisions) pairs from episodes that pass review.py + review_sync.py and fine-tune a Qwen3-4B or Qwen3-8B GGUF planner in Unsloth Studio so local offline scene direction matches DeepSeek Flash quality. (Quick DX fix in unsloth-log.ts: replace the hardcoded "F:/film-pipeline" fallback strings on lines 13–15 with path.resolve(import.meta.dirname, "../../..") so the hook works on any checkout path.)   
takefive-core.txt
+ 1

3. Upgrading casting.py and sets.py Without Blowing Up Complexity
Decoupling casting.py From the 2-Voice (Kristin/Ryan) Bottleneck
Right now casting.py::load_actor() and cast() enforce info["voice"] not in VOICES, locking every series to two Piper voices (Kristin and Ryan). Any scene with two men or two women has identical voices talking to each other.

Keep "Kristin" and "Ryan" valid so existing actor@version SHA-256 digests (june, eli) verify untouched.   
takefive-all-code.txt
+ 1

Extend actor.json (format: 2) to allow a voice spec pointing either to an expanded local fast-TTS preset table (e.g., 8–10 distinct Kokoro-82M ONNX voices on CPU) or a 6-second voice.wav stored right beside portrait.png in output/actors/<actor>/<version>/ for a pre-ComfyUI zero-shot voice-cloning worker. All generated line WAVs still flow through write_performances() into MiniMax H3's LCH3AudioSync unchanged.   
takefive-all-code.txt
+ 1

Modular Room & Prop Kits in sets.py
You don't need complex 3D assets in sets.py—H3 and FLUX only need clean coarse silhouettes, plausible scale, and non-contradictory furniture. Replace the hardcoded if reception: / elif radio_room: branches with:   
takefive-all-code.txt

6–8 composable furniture primitives (counter, desk_chair, bed, sofa_table, corridor_doors, shelving, empty_room) selected once per location by schema enum when a place is declared (Location Hotel Suite: ... 
→
→ kit="bedroom").

6 parametric prop primitives + bounding box dimensions (flat_card, small_hardware, cylinder_cup, handset, bag_box, wearable + [length_m, width_m, height_m]) so @envelope, @mug, or @revolver automatically get accurate 3D grip scale in insert and handoff shots without hand-coding new Python geometry per prop.

4. Updated Priority Order for Your First 2 Weeks
With the full codebase visible, here is how I would adjust your immediate execution order before rendering The Spare Key Episode 5:

Fix the Multi-Character & Audio Traps First (1–2 days):

Scope scene_director.py's cast and partner lookup to the active scene's participants (fixing the 3rd-character series bug) and remove the bow tie heuristic and 1-bridge episode cap.

Trim leading/trailing TTS silence in story_audio.py::performance(), swap np.interp for resample_poly, stop calling rhubarb, and replace word_boundary()'s scratch-Piper DTW with local Whisper word timestamps so [cut] works reliably across any voice or --recording.

Fix extension.py::prepend() audio normalization/crossfade and disable Blender's clay mouth shape-key on H3 steering renders (guides/*.mp4) while keeping it in preview.mp4.   
takefive-all-code.txt
+ 1

ComfyUI Weight Retention & FL2VA/REF2VA Batching (1–2 days):

Remove --cache-none in local_engine.py, group missing shots in h3.py::render_takes() by checkpoint (fl2va batch, then ref2va batch), and keep the ComfyUI session open across choose_takes() retries to avoid cold-reloading 20GB+ weights and flirting with the 16,283 MiB VRAM ceiling.   
takefive-all-code.txt
+ 1

Stable Beat IDs + Per-Shot Guide Reuse (2–3 days):

Move screenplay.py, scene_director.py::beat_dependencies(), story_pictures.py::seed_for(), and reuse.py off positional shot001 IDs onto content/anchor beat_ids, and scope reuse.py::stable_guides() to per-shot cast/set/prop subsets.   
takefive-all-code.txt
+ 1

Composable sets.py Kits + Local -ngl 99 Scene Director (3–4 days):

Add bedroom / corridor / table_two_hander kits and parametric prop bounding boxes to sets.py so spare-key/05.txt doesn't stage June and Eli around an office filing cabinet, and hook scene_director.py up to llama-completion -ngl 99.   
takefive-all-code.txt
+ 1

Would you like concrete drop-in replacement code for story_audio.py (silence trimming, polyphase resampling, and Whisper [cut] alignment) or the scene_director.py active-cast and local -ngl 99 patch first?

well, i feel like im leaving data off the table, should i get a full copy of things to you now that we know the copy paste into the text field works?



i left out overflow btw because it was a bunch of previous work and attemtps

Leaving overflow/ out was the right call—archived attempts and scratch virtual environments mostly add noise when you are trying to harden the active architecture.

You should not re-paste the whole repo, though. Between your first bundle and your last paste, I already have roughly 80% of the active source code (docs/*, TakeFive/generation/*, most of TakeFive/steering/*, and ten TakeFive/takefive/* modules). Re-sending those files burns context window and risks hitting browser text-input limits (typically around 100k–150k characters per message).   
takefive-all-code.txt
+ 1

Sending just the remaining ~20% delta is worth doing before we lock in code refactors. Specifically, these unseen files carry high architectural signal:

Remaining takefive/ and steering/ internals: finishing.py (how takes, framing trims, and soundtracks assemble), audio.py (Piper/WAV/Rhubarb plumbing), script.py (hashing and binary resolution), social.py (upscaling, music score, captions), stage.py (Blender mesh helpers), scene-direction.md (the director prompt), steering/openrouter_client.py (schema validation and budget guards), and the truncated tail of steering/guide_bundle.py.

User-facing contracts and launchers: TakeFive/README.md, TakeFive/WRITING.md, Make-Episode.cmd, Make-Film.cmd, and Directed-Film.cmd, which define the CLI surface and screenplay DSL promises you want to preserve.

Real scripts in TakeFive/examples/: Seeing spare-key/01.txt, 01-directed.txt, 04.txt, and night-desk/01.txt shows how your [cut] markers, @prop tags, and camera locks look in real episodes.

Tests, tools/, and a clean directory tree: TakeFive/tests/ and tools/log_mcp.py show what your automated test suite already guards against and what root scripts exist outside TakeFive/.   
takefive-all-code.txt
+ 1

One-Command Delta Collector (Paste-Safe Chunks)
Run this block from your repo root (F:\film-pipeline). It generates a filtered repo tree, skips overflow/ plus heavy runtime/cache folders and the ~58 files you already sent, and packs only the unseen code, scripts, and configs into ~75 KB UTF-8 chunks (takefive-delta-1.txt, takefive-delta-2.txt, etc.) sized comfortably for the chat box:

PowerShell
@'
import pathlib

ROOT = pathlib.Path(".").resolve()
SKIP_DIRS = {
    "overflow", "runtime", "work", "output", "Watch", ".git",
    "__pycache__", "node_modules", "logs", "ready", "h3-ready",
    "takes", "renders", "asset-library", "earlier-musetalk", "dispatch-looks"
}
ALREADY_SENT = {
    "docs/handoff/film-direction-working-notes.md", "docs/handoff/sol.md",
    "docs/deepseek-director-plan.md", "docs/director-results.md",
    "docs/implementation-plan.md", "docs/production.md",
    "docs/progress.md", "docs/script-to-video.md",
    ".omp/hooks/post/unsloth-log.ts", "TakeFive/film.py",
    "TakeFive/generation/cpu_validate.py", "TakeFive/generation/directed_blender.py",
    "TakeFive/generation/directed_film.py", "TakeFive/generation/directed_video.py",
    "TakeFive/generation/endpoint_stills.py", "TakeFive/generation/episodes.py",
    "TakeFive/generation/episode_start.py", "TakeFive/generation/fetch_models.py",
    "TakeFive/generation/film_assets.py", "TakeFive/generation/h3.py",
    "TakeFive/generation/inspect_take.py", "TakeFive/generation/local_engine.py",
    "TakeFive/generation/make_film.py", "TakeFive/generation/opening_frames.py",
    "TakeFive/generation/performance.py", "TakeFive/generation/prepare.py",
    "TakeFive/generation/README.md", "TakeFive/generation/realistic.py",
    "TakeFive/generation/render_cost.py", "TakeFive/generation/review_camera.py",
    "TakeFive/generation/review_sync.py", "TakeFive/generation/scene_planner.py",
    "TakeFive/generation/setup_engine.py", "TakeFive/generation/setup_h3.py",
    "TakeFive/generation/setup_sync.py", "TakeFive/generation/SPEECH.md",
    "TakeFive/generation/story_pictures.py", "TakeFive/generation/sync_mouth.py",
    "TakeFive/generation/workflows.py", "TakeFive/steering/blender_film.py",
    "TakeFive/steering/blender_stage.py", "TakeFive/steering/blocking.py",
    "TakeFive/steering/compare_takes.py", "TakeFive/steering/episode.py",
    "TakeFive/steering/film.py", "TakeFive/steering/measure_timing.py",
    "TakeFive/steering/sets.py", "TakeFive/steering/shot.py",
    "TakeFive/takefive/casting.py", "TakeFive/takefive/comfy.py",
    "TakeFive/takefive/director.py", "TakeFive/takefive/extension.py",
    "TakeFive/takefive/production.py", "TakeFive/takefive/reuse.py",
    "TakeFive/takefive/review.py", "TakeFive/takefive/scene_director.py",
    "TakeFive/takefive/screenplay.py", "TakeFive/takefive/story_audio.py",
}
TEXT_EXTS = {".py", ".md", ".txt", ".cmd", ".bat", ".ps1", ".ts", ".toml", ".yaml", ".yml", ".json"}

tree_lines = ["===== REPO TREE (FILTERED) ====="]
sections = []

for path in sorted(ROOT.rglob("*")):
    rel_parts = path.relative_to(ROOT).parts
    if any(p in SKIP_DIRS for p in rel_parts):
        continue
    rel = path.relative_to(ROOT).as_posix()
    if rel.startswith("takefive-"):
        continue
    if path.is_file():
        tree_lines.append(f"{rel}  ({path.stat().st_size} B)")
        if rel in ALREADY_SENT or path.suffix.lower() not in TEXT_EXTS:
            continue
        # Skip huge cached JSON dumps while keeping compact config/direction JSONs
        if path.suffix.lower() == ".json" and path.stat().st_size > 20_000:
            continue
        if path.stat().st_size > 80_000:
            continue
        raw = path.read_bytes()
        enc = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        try:
            body = raw.decode(enc)
        except UnicodeDecodeError:
            continue
        sections.append(f"===== {rel} =====\n{body.strip()}\n")

chunks, current, size = [], ["\n".join(tree_lines) + "\n"], len(tree_lines) * 40
MAX_CHARS = 75_000
for sec in sections:
    if size + len(sec) > MAX_CHARS and current:
        chunks.append("\n".join(current))
        current, size = [], 0
    current.append(sec)
    size += len(sec)
if current:
    chunks.append("\n".join(current))

for idx, chunk in enumerate(chunks, 1):
    out = ROOT / f"takefive-delta-{idx}.txt"
    out.write_text(chunk, encoding="utf-8", newline="\n")
    print(f"Wrote {out.name}: {len(chunk):,} chars")
'@ | & .\TakeFive\runtime\inference-env\Scripts\python.exe -
Once that prints how many takefive-delta-*.txt files it created (likely 1 to 3), copy each one to your clipboard with Get-Content -Raw -Encoding utf8 takefive-delta-1.txt | Set-Clipboard and paste them in—then I can give you a complete, zero-guesswork audit across the entire repo.

===== REPO TREE (FILTERED) =====

.gitignore (2132 B)

.omp/hooks/post/unsloth-log.ts (3195 B)

CLAUDE.md (609 B)

docs/deepseek-director-plan.md (10432 B)

docs/director-results.md (5458 B)

docs/handoff/film-direction-working-notes.md (7389 B)

docs/handoff/sol.md (3248 B)

docs/implementation-plan.md (7227 B)

docs/production.md (18244 B)

docs/progress.md (6336 B)

docs/script-to-video.md (7923 B)

README.md (4345 B)

TakeFive/.gitattributes (38 B)

TakeFive/.gitignore (58 B)

TakeFive/Directed-Film.cmd (132 B)

TakeFive/examples/01-last-train.txt (1592 B)

TakeFive/examples/continuity/booking-hall.txt (1174 B)

TakeFive/examples/continuity/counter.json (1465 B)

TakeFive/examples/continuity/last-train.txt (248 B)

TakeFive/examples/continuity/platform.txt (306 B)

TakeFive/examples/dispatch.txt (503 B)

TakeFive/examples/ltx.example.json (459 B)

TakeFive/examples/night-desk/01.txt (703 B)

TakeFive/examples/night-desk/02.txt (696 B)

TakeFive/examples/night-desk/nora-walk.mp4 (304719 B)

TakeFive/examples/snow.txt (421 B)

TakeFive/examples/spare-key/01-directed.txt (4259 B)

TakeFive/examples/spare-key/01-direction.json (3535 B)

TakeFive/examples/spare-key/01-front-desk.txt (4441 B)

TakeFive/examples/spare-key/01.txt (1480 B)

TakeFive/examples/spare-key/02.txt (852 B)

TakeFive/examples/spare-key/03.txt (3405 B)

TakeFive/examples/spare-key/04.txt (5737 B)

TakeFive/film.py (3886 B)

TakeFive/films/bay-five/board.jpg (68920 B)

TakeFive/films/bay-five/edit.ffconcat (144 B)

TakeFive/films/bay-five/employee-camera.wav (480044 B)

TakeFive/films/bay-five/film.mp4 (3278155 B)

TakeFive/films/bay-five/input.txt (505 B)

TakeFive/films/bay-five/manager-camera.wav (768044 B)

TakeFive/films/bay-five/mix.wav (2688044 B)

TakeFive/films/bay-five/render.json (877 B)

TakeFive/films/bay-five/scene.blend (1279355 B)

TakeFive/films/bay-five/scene.json (935 B)

TakeFive/films/bay-five/shots/arrival.mp4 (520649 B)

TakeFive/films/bay-five/shots/departure.mp4 (504845 B)

TakeFive/films/bay-five/shots/employee.mp4 (511825 B)

TakeFive/films/bay-five/shots/manager.mp4 (794401 B)

TakeFive/films/bay-five/shots/street.mp4 (478862 B)

TakeFive/films/bay-five/stills/arrival-end.png (398109 B)

TakeFive/films/bay-five/stills/arrival-middle.png (400542 B)

TakeFive/films/bay-five/stills/arrival-start.png (379965 B)

TakeFive/films/bay-five/stills/departure-end.png (400136 B)

TakeFive/films/bay-five/stills/departure-middle.png (383281 B)

TakeFive/films/bay-five/stills/departure-start.png (379069 B)

TakeFive/films/bay-five/stills/employee-end.png (280654 B)

TakeFive/films/bay-five/stills/employee-middle.png (282960 B)

TakeFive/films/bay-five/stills/employee-start.png (255661 B)

TakeFive/films/bay-five/stills/manager-end.png (287538 B)

TakeFive/films/bay-five/stills/manager-middle.png (292341 B)

TakeFive/films/bay-five/stills/manager-start.png (279597 B)

TakeFive/films/bay-five/stills/street-end.png (302027 B)

TakeFive/films/bay-five/stills/street-middle.png (307266 B)

TakeFive/films/bay-five/stills/street-start.png (297160 B)

TakeFive/films/bay-five/verification.json (209 B)

TakeFive/films/bay-five/voices/employee.mouth.json (1874 B)

TakeFive/films/bay-five/voices/employee.wav (161388 B)

TakeFive/films/bay-five/voices/manager.mouth.json (1342 B)

TakeFive/films/bay-five/voices/manager.wav (109080 B)

TakeFive/films/dispatch-office-board.jpg (97133 B)

TakeFive/films/dispatch-office-h3-board.jpg (102104 B)

TakeFive/films/dispatch-office-h3.mp4 (12424624 B)

TakeFive/films/dispatch-office.mp4 (8737397 B)

TakeFive/films/night-desk/01-midnight-liar.mp4 (6541823 B)

TakeFive/films/night-desk/02-the-will.mp4 (4489163 B)

TakeFive/films/night-desk/envelope-continuity.jpg (241875 B)

TakeFive/films/office/board.jpg (68941 B)

TakeFive/films/office/edit.ffconcat (144 B)

TakeFive/films/office/employee-camera.wav (480044 B)

TakeFive/films/office/film.mp4 (3267941 B)

TakeFive/films/office/input.txt (504 B)

TakeFive/films/office/manager-camera.wav (768044 B)

TakeFive/films/office/mix.wav (2688044 B)

TakeFive/films/office/render.json (877 B)

TakeFive/films/office/scene.blend (1274952 B)

TakeFive/films/office/scene.json (934 B)

TakeFive/films/office/shots/arrival.mp4 (520649 B)

TakeFive/films/office/shots/departure.mp4 (504845 B)

TakeFive/films/office/shots/employee.mp4 (511825 B)

TakeFive/films/office/shots/manager.mp4 (783103 B)

TakeFive/films/office/shots/street.mp4 (478862 B)

TakeFive/films/office/stills/arrival-end.png (398109 B)

TakeFive/films/office/stills/arrival-middle.png (400542 B)

TakeFive/films/office/stills/arrival-start.png (379965 B)

TakeFive/films/office/stills/departure-end.png (400136 B)

TakeFive/films/office/stills/departure-middle.png (383281 B)

TakeFive/films/office/stills/departure-start.png (379069 B)

TakeFive/films/office/stills/employee-end.png (280654 B)

TakeFive/films/office/stills/employee-middle.png (282960 B)

TakeFive/films/office/stills/employee-start.png (255661 B)

TakeFive/films/office/stills/manager-end.png (287596 B)

TakeFive/films/office/stills/manager-middle.png (294944 B)

TakeFive/films/office/stills/manager-start.png (279705 B)

TakeFive/films/office/stills/street-end.png (302027 B)

TakeFive/films/office/stills/street-middle.png (307266 B)

TakeFive/films/office/stills/street-start.png (297160 B)

TakeFive/films/office/verification.json (276 B)

TakeFive/films/office/voices/employee.mouth.json (1874 B)

TakeFive/films/office/voices/employee.wav (161388 B)

TakeFive/films/office/voices/manager.mouth.json (1074 B)

TakeFive/films/office/voices/manager.wav (92298 B)

TakeFive/films/review/h3-voice-delay.mp4 (13795175 B)

TakeFive/films/signal-in-the-snow/crossing-first/film.json (12339 B)

TakeFive/films/signal-in-the-snow/directed/film.json (28848 B)

TakeFive/films/signal-in-the-snow/doorLatch-camera.wav (960044 B)

TakeFive/films/signal-in-the-snow/draft-a/build_cut.py (4469 B)

TakeFive/films/signal-in-the-snow/draft-a/final-frame.png (3132 B)

TakeFive/films/signal-in-the-snow/draft-a/keyframe-test-job.json (5163 B)

TakeFive/films/signal-in-the-snow/draft-a/outside-job.json (4146 B)

TakeFive/films/signal-in-the-snow/draft-a/pickup-job.json (4151 B)

TakeFive/films/signal-in-the-snow/draft-a/radio-mix.wav (3232044 B)

TakeFive/films/signal-in-the-snow/draft-a/README.md (1819 B)

TakeFive/films/signal-in-the-snow/draft-a/sequence.json (3294 B)

TakeFive/films/signal-in-the-snow/draft-a/Three Taps.mp4 (9835955 B)

TakeFive/films/signal-in-the-snow/edit.ffconcat (223 B)

TakeFive/films/signal-in-the-snow/emptyDoorway-camera.wav (960044 B)

TakeFive/films/signal-in-the-snow/jamesChoice-camera.wav (960044 B)

TakeFive/films/signal-in-the-snow/kateAlone-camera.wav (1152044 B)

TakeFive/films/signal-in-the-snow/kateRecognition-camera.wav (960044 B)

TakeFive/films/signal-in-the-snow/looks/doorDetail.png (545997 B)

TakeFive/films/signal-in-the-snow/looks/doorLatch.png (1047346 B)

TakeFive/films/signal-in-the-snow/looks/emptyDoorway.png (888157 B)

TakeFive/films/signal-in-the-snow/looks/james.png (2514917 B)

TakeFive/films/signal-in-the-snow/looks/jamesChoice.png (2381795 B)

TakeFive/films/signal-in-the-snow/looks/kate.png (2269433 B)

TakeFive/films/signal-in-the-snow/looks/kateAlone.png (739180 B)

TakeFive/films/signal-in-the-snow/looks/kateRecognition.png (904297 B)

TakeFive/films/signal-in-the-snow/looks/radioWarning.png (2264903 B)

TakeFive/films/signal-in-the-snow/looks/station.png (637993 B)

TakeFive/films/signal-in-the-snow/looks/warningReturns.png (957004 B)

TakeFive/films/signal-in-the-snow/mix.wav (7296044 B)

TakeFive/films/signal-in-the-snow/opening-frames.json (4203 B)

TakeFive/films/signal-in-the-snow/opening-takes.json (2073 B)

TakeFive/films/signal-in-the-snow/production-sound.wav (7296044 B)

TakeFive/films/signal-in-the-snow/radioWarning-camera.wav (960044 B)

TakeFive/films/signal-in-the-snow/render.json (398 B)

TakeFive/films/signal-in-the-snow/scene.json (4610 B)

TakeFive/films/signal-in-the-snow/sound-edit.json (192 B)

TakeFive/films/signal-in-the-snow/sound.py (2249 B)

TakeFive/films/signal-in-the-snow/sources.json (4593 B)

TakeFive/films/signal-in-the-snow/voices/jamesChoice.wav (248018 B)

TakeFive/films/signal-in-the-snow/voices/kateAlone.wav (194518 B)

TakeFive/films/signal-in-the-snow/voices/kateRecognition.wav (288142 B)

TakeFive/films/signal-in-the-snow/voices/warning.wav (480350 B)

TakeFive/films/signal-in-the-snow/warningReturns-camera.wav (1344044 B)

TakeFive/films/spare-key/01-the-guest.mp4 (5238764 B)

TakeFive/films/spare-key/02-something-borrowed.mp4 (6916944 B)

TakeFive/films/spare-key/03-the-last-page.mp4 (52274314 B)

TakeFive/films/spare-key/04-six-minutes.mp4 (60713559 B)

TakeFive/films/spare-key/h3-dialogue/01-the-guest.mp4 (5238764 B)

TakeFive/films/spare-key/h3-dialogue/02-something-borrowed.mp4 (6916944 B)

TakeFive/films/spare-key/h3-dialogue/03-the-last-page.mp4 (52274314 B)

TakeFive/films/spare-key/h3-dialogue/04-six-minutes.mp4 (60713559 B)

TakeFive/films/spare-key/h3-dialogue/earlier/01-the-guest.mp4 (5368718 B)

TakeFive/films/spare-key/h3-dialogue/earlier/02-something-borrowed.mp4 (6836459 B)

TakeFive/films/spare-key/key-continuity.jpg (314353 B)

TakeFive/films/spare-key/native-h3/01-the-guest.mp4 (10606123 B)

TakeFive/films/spare-key/native-h3/02-something-borrowed.mp4 (9898115 B)

TakeFive/films/spare-key/native-h3/03-the-last-page.mp4 (72903771 B)

TakeFive/films/spare-key/native-h3/04-six-minutes.mp4 (77294442 B)

TakeFive/Generate-H3.cmd (195 B)

TakeFive/Generate-Realistic.cmd (234 B)

TakeFive/Generate-Snow.cmd (336 B)

TakeFive/generation/cpu_validate.py (6137 B)

TakeFive/generation/directed_blender.py (5088 B)

TakeFive/generation/directed_film.py (6630 B)

TakeFive/generation/directed_video.py (14039 B)

TakeFive/generation/endpoint_stills.py (4079 B)

TakeFive/generation/engine-requirements.txt (2083 B)

TakeFive/generation/episode_start.py (7491 B)

TakeFive/generation/episodes.py (21701 B)

TakeFive/generation/fetch_models.py (4074 B)

TakeFive/generation/film_assets.py (5383 B)

TakeFive/generation/h3-office.framing.json (248 B)

TakeFive/generation/h3-office.json (4015 B)

TakeFive/generation/h3-snow.json (4564 B)

TakeFive/generation/h3.py (16661 B)

TakeFive/generation/inspect_take.py (1516 B)

TakeFive/generation/local_engine.py (6818 B)

TakeFive/generation/machine.json (204 B)

TakeFive/generation/make_film.py (11759 B)

TakeFive/generation/models.json (1849 B)

TakeFive/generation/office.framing.json (737 B)

TakeFive/generation/office.json (4416 B)

TakeFive/generation/opening_frames.py (4907 B)

TakeFive/generation/performance.py (6745 B)

TakeFive/generation/prepare.py (6982 B)

TakeFive/generation/README.md (7661 B)

TakeFive/generation/realistic.py (10695 B)

TakeFive/generation/render_cost.py (2644 B)

TakeFive/generation/review_camera.py (3956 B)

TakeFive/generation/review_sync.py (7081 B)

TakeFive/generation/scene_planner.py (3857 B)

TakeFive/generation/setup_engine.py (3343 B)

TakeFive/generation/setup_h3.py (4617 B)

TakeFive/generation/setup_sync.py (3550 B)

TakeFive/generation/SPEECH.md (7496 B)

TakeFive/generation/story_pictures.py (27240 B)

TakeFive/generation/sync_mouth.py (9520 B)

TakeFive/generation/workflows.py (8929 B)

TakeFive/Make-Episode.cmd (144 B)

TakeFive/Make-Film.cmd (166 B)

TakeFive/Make-OpenRouter-Shot.cmd (380 B)

TakeFive/Make-Steering-Video.cmd (512 B)

TakeFive/README.md (32405 B)

TakeFive/Render.cmd (427 B)

TakeFive/requirements.txt (28 B)

TakeFive/setup_runtime.py (2046 B)

TakeFive/steering/blender_film.py (23891 B)

TakeFive/steering/blender_stage.py (14243 B)

TakeFive/steering/blocking.py (19034 B)

TakeFive/steering/compare_takes.py (3161 B)

TakeFive/steering/episode.py (17483 B)

TakeFive/steering/film.py (11828 B)

TakeFive/steering/guide_bundle.py (2912 B)

TakeFive/steering/measure_timing.py (5752 B)

TakeFive/steering/openrouter_client.py (8886 B)

TakeFive/steering/openrouter_shot.py (14067 B)

TakeFive/steering/README.md (4561 B)

TakeFive/steering/reference_link.py (6796 B)

TakeFive/steering/sets.py (9901 B)

TakeFive/steering/shot.py (15510 B)

TakeFive/steering/snow-walk.json (539 B)

TakeFive/steering/station.json (1879 B)

TakeFive/steering/take_inputs.py (4796 B)

TakeFive/takefive/__init__.py (41 B)

TakeFive/takefive/audio.py (6014 B)

TakeFive/takefive/blender_scene.py (8904 B)

TakeFive/takefive/casting.py (4851 B)

TakeFive/takefive/comfy.py (6667 B)

TakeFive/takefive/director.py (25109 B)

TakeFive/takefive/extension.py (3482 B)

TakeFive/takefive/finishing.py (14955 B)

TakeFive/takefive/production.py (11321 B)

TakeFive/takefive/reuse.py (7542 B)

TakeFive/takefive/review.py (12704 B)

TakeFive/takefive/scene-direction.md (2177 B)

TakeFive/takefive/scene_director.py (10951 B)

TakeFive/takefive/score.py (4169 B)

TakeFive/takefive/screenplay.py (17044 B)

TakeFive/takefive/script.py (8727 B)

TakeFive/takefive/social.py (9043 B)

TakeFive/takefive/stage.py (15070 B)

TakeFive/takefive/story_audio.py (13057 B)

TakeFive/tests/test_continuity.py (3293 B)

TakeFive/tests/test_episode.py (33706 B)

TakeFive/tests/test_episode_blocking.py (11750 B)

TakeFive/tests/test_episode_start.py (3695 B)

TakeFive/tests/test_h3.py (15036 B)

TakeFive/tests/test_openrouter_shot.py (5987 B)

TakeFive/tests/test_performance.py (10007 B)

TakeFive/tests/test_realistic.py (7383 B)

TakeFive/tests/test_scene_director.py (9596 B)

TakeFive/tests/test_screenplay.py (9467 B)

TakeFive/tests/test_social.py (3223 B)

TakeFive/tests/test_steering.py (3039 B)

TakeFive/tests/test_text_film.py (3490 B)

TakeFive/tests/test_vertical.py (6580 B)

TakeFive/WRITING.md (4526 B)

tools/log_mcp.py (11370 B)



===== CLAUDE.md =====

# Agent instructions



Read [the current workflow and status](README.md) and [the TakeFive handoff](docs/handoff/sol.md) before continuing. Preserve the film brief, truthful provenance and working evidence. Update the status and resumable handoff before GPU switches or ending a session. Earlier instructions in overflow are historical. Strata is optional and the owner has authorized stopping it when needed.



For film direction and generator work, read the [working notes from the crossing session](docs/handoff/film-direction-working-notes.md) for the owner's workflow, review preferences, and examples.



===== README.md =====

# TakeFive | Start here



**Make a vertical episode** — Double-click [Make-Episode.cmd](TakeFive/Make-Episode.cmd) and choose a text script, or drop the file onto the launcher. Press Enter for a quick movie, 2 for a voiced Blender preview or 3 for a production movie. Look in `TakeFive\Watch` for the result.



Start with the [writer's guide and copyable prompt](TakeFive/WRITING.md). Save scripts as `01.txt`, `02.txt` and so on in a folder named for your series. The next episode inherits the cast, voices, wardrobe, settings and props. A writer can name a recurring object once and use its ID, such as `@room_key`, in each shot that shows it.



**Watch The Spare Key** · [The Guest](TakeFive/films/spare-key/01-the-guest.mp4) · [Something Borrowed](TakeFive/films/spare-key/02-something-borrowed.mp4) · [The Last Page](TakeFive/films/spare-key/03-the-last-page.mp4) · [Six Minutes](TakeFive/films/spare-key/04-six-minutes.mp4)



On the night before her wedding, a hotel clerk checks in a guest whose funeral she attended. The four vertical episodes follow June and Eli from the lobby to room nine. [See how the key carries through the cuts](TakeFive/films/spare-key/key-continuity.jpg). All four links open the native H3 versions. The [earlier MuseTalk cuts](TakeFive/films/spare-key/earlier-musetalk/) remain available.



**Watch Night Desk** · [Midnight Liar](TakeFive/films/night-desk/01-midnight-liar.mp4) · [The Will](TakeFive/films/night-desk/02-the-will.mp4) · [Sealed envelope handoff](TakeFive/films/night-desk/envelope-continuity.jpg)



[Where to resume](docs/progress.md#when-you-return) · [Reproduce all six releases](docs/production.md#launch-and-replay) · [Costs and checks](docs/production.md#render-costs)



The [vertical series guide](TakeFive/README.md#produce-a-vertical-series) covers the command line and controls for a single shot. Compare [Night Desk in prose](TakeFive/examples/night-desk/) with [The Spare Key in screenplay format](TakeFive/examples/spare-key/). The [progress log](docs/progress.md) records the tests and cuts. The [implementation plan](docs/implementation-plan.md) and [H3 research](docs/script-to-video.md) explain the design.



From PowerShell in `TakeFive`, rehearse the first episode with Blender. Replace `--through guides` with `--preview` for the quick movie with music.



~~~powershell

.\Make-Episode.cmd .\examples\spare-key\01.txt --through guides

~~~



## Earlier productions



**Green take approved on December 14, 2026.** Watch [James in green](TakeFive/films/signal-in-the-snow/crossing-first/takes/pinned-e0f9b2d7ba481ea2258b3714f641f01e/cross/guided-h3/video.mp4) beside the [red original](TakeFive/films/signal-in-the-snow/crossing-first/takes/429f483a7a304ae583c4844bb6a2124e/cross/guided-h3/video.mp4), or open the [matched frames](TakeFive/films/signal-in-the-snow/crossing-first/takes/pinned-e0f9b2d7ba481ea2258b3714f641f01e/cross/guided-h3/comparison.jpg).



### Continue Three Taps



The [active film](TakeFive/films/signal-in-the-snow/crossing-first/film.json) selects `james_green` for the six-second `cross` shot. The retake reuses the approved Blender movement and seed. The prompt and reference images changed. [Run notes and commands](docs/handoff/sol.md#green-suit-test) · [Working preferences](docs/handoff/film-direction-working-notes.md)



### Make a landscape film



The earlier automatic run produced a [25-second film](TakeFive/output/text-films/snow-25deed3219ce/film.mp4) from [this script](TakeFive/output/text-films/snow-25deed3219ce/input.txt). The green retake is separate.



Drag a UTF-8 prose paragraph onto [Make-Film.cmd](TakeFive/Make-Film.cmd) to start a landscape render under `TakeFive/output/text-films/`. Screenplays and vertical projects use `TakeFive/output/series/`.



## Where things live



Keep `TakeFive` together. It contains the launchers, source, models, runtime, takes and working files. The root `tools` and `logs` support the project audit hook.



Older projects, environments, experiments and previous startup instructions are in [overflow](overflow/). Original paths are mirrored there. To restore an old workflow, move its files and dependencies back to their original relative paths, checking for conflicts first. Some launchers and environments depend on those paths. Keep a local backup because Git excludes generated media and models.



===== TakeFive/Directed-Film.cmd =====

@echo off

setlocal

"%~dp0runtime\inference-env\Scripts\python.exe" -B -u "%~dp0generation\directed_film.py" %*

exit /b %ERRORLEVEL%



===== TakeFive/examples/01-last-train.txt =====

Title: Last Train

Cast Tess (Kristin): A tall Asian woman in her late forties, short salt and pepper pixie hair, narrow cheekbones and pronounced laugh lines.

Wardrobe Tess: A mustard yellow corduroy jacket over a white blouse.

Cast Ben (Ryan): A young white man of twenty-five with curly auburn hair, pale skin and freckles, clean shaven.

Wardrobe Ben: A navy blue denim shirt with rolled sleeves.

Location Office: A small old railway ticket office at dawn. Warm plaster walls. A single oak table separates the two people. A round station clock on the wall behind the woman. A frosted glass door behind the man. Soft dusty side light.

Prop envelope: A single sealed cobalt blue paper envelope with a small round gold wax seal. No writing.

Holder envelope: Office



INT. Office

View Tess: Wall only. Cream plaster with an old round black station clock on the wall.

View Ben: Wall only. Frosted glass door with a brass handle and a dark wooden frame.

Ben stands on the left facing right. Tess stands on the right facing left across the narrow oak table. The blue @envelope with its gold seal lies flat between them.

Hold: 1.25

End frame: free



Ben tries to catch her eye.

Ben (tight, quietly): You bought two tickets?

End frame: free



Camera: insert, overhead

The sealed cobalt blue @envelope fills the frame, lying flat on honey oak wood with a round gold wax seal.

Tess (tight, off): Open it.

Hold: 1.15

End frame: free



Ben looks down, then up.

Ben (bridge): That's my father's seal.

Hold: 1.45

End frame: free



Tess meets his gaze.

Tess (beat): He's on the train.

Hold: 2.1

End frame: free



===== TakeFive/examples/continuity/booking-hall.txt =====

Title: Return Ticket

Cast Nora (Kristin): A woman of fifty with dark brown skin, a short cap of silver curls, brown eyes and high cheekbones.

Wardrobe Nora: Plum railway uniform jacket with a gold pin, white high collar.

Cast Owen (Ryan): A lean man of forty with light olive skin, a black mustache, tousled black hair and dark eyes.

Wardrobe Owen: Mustard yellow raincoat over a gray sweater.

Prop ticket: An oversized, bright orange paper train ticket with a single bold black star in the center. Rectangular with rounded corners.

Holder ticket: Nora

Location Hall: A deserted railway booking hall at sunrise. Pine counter, bottle green subway tiles, brass clock.

INT. Hall

Camera: close, still camera

Hold: 3.1

Nora meets the gaze of the customer, looking slightly right.

Nora (bridge): This train will take you back ten years.



Camera: close, focus on the eyes

Hold: 1.8

Owen listens in silence, lips pressed together. He looks down at the counter.



Camera: insert, overhead view of two hands at the counter

Hold: 2.8

One orange ticket slides across the pine counter from dark brown fingertips on the left into an olive hand reaching from the right.

Holder ticket: Owen



===== TakeFive/examples/continuity/counter.json =====

{

"version": 1,

"title": "The Last Train",

"fps": 24,

"width": 216,

"height": 384,

"cast": {

"Iris": {

"description": "Station clerk in a navy conductor jacket",

"coat": "182945",

"hair": "994224",

"cap": null,

"skin": "DCA589",

"pants": "384B65",

"boots": "362922",

"glasses": false,

"bun": false

}

},

"sets": {

"Hall": {

"kind": "office",

"description": "Ticket counter at sunrise.",

"door_side": "left",

"door_color": "brown",

"door_hex": "754635",

"door_id": "Hall"

}

},

"shots": [

{

"id": "shot001",

"script": "Iris looks up from the counter and speaks to the visitor.",

"set": "Hall",

"frames": 120,

"camera": {

"view": "close",

"focus": "Iris"

},

"actors": {

"Iris": {

"action": "talk",

"from": "center",

"to": "center",

"face": "front",

"start_frame": 7,

"end_frame": 67,

"moving_at_start": false,

"moving_at_end": false,

"poses": [

{

"frame": 14,

"pose": "look_up",

"weight": 0.65,

"hold_frames": 18

},

{

"frame": 61,

"pose": "nod",

"weight": 0.56,

"hold_frames": 3

}

]

}

}

}

]

}



===== TakeFive/examples/continuity/last-train.txt =====

At sunrise in a Victorian railway booking hall, Iris, a station clerk in a navy blue conductor's blazer with gold buttons, stands at a ticket window. In a steady close-up she looks up from her counter and says, "The last train left ten years ago."



===== TakeFive/examples/continuity/platform.txt =====

Title: Return Ticket

Location Platform: A deserted railway platform at sunrise. Wet paving stones and a dark green passenger train.

EXT. Platform

Camera: medium, waist up facing the camera

Hold: 3.4

Owen holds up the orange ticket at chest height and looks toward the train.

Owen: This time I'll stop her.



===== TakeFive/examples/dispatch.txt =====

At a freight dispatch office an employee named Eli, in a burnt-orange work jacket, enters through the blue street door. Mara, the manager, wears a teal jacket and is seated behind the desk. Cut to Eli. He asks, "The driver just pulled up. Do you want him out front or around back?" Cut to Mara listening before the question finishes. After a short beat she replies, "Around back. Bay two is open." Cut wide as Eli goes back out the same door and Mara stays seated. Outside, Eli is already walking away.



===== TakeFive/examples/ltx.example.json =====

{

"python": "C:/path/to/ltx-environment/Scripts/python.exe",

"checkpoint": "D:/models/ltx-2.5-distilled.safetensors",

"gemma": "D:/models/local-gemma-text-encoder",

"upscaler": "D:/models/ltx-2.5-spatial-upscaler.safetensors",

"layout_lora": "D:/models/ltx-2.5-22b-ic-lora-layout-to-render-1.0.safetensors",

"width": 1024,

"height": 576,

"seed": 7624,

"style": "Handcrafted stop-motion film. Warm daylight, painted timber and muted teal."

}



===== TakeFive/examples/night-desk/01.txt =====

At midnight in a small hotel lobby, brass lamps glow over a dark walnut desk. The lift doors stand on the left. A woman named Nora wears a bottle green silk blouse and black trousers. Leon, the night clerk, wears an ivory dinner jacket and black bow tie.



In a medium tracking shot Nora walks from the lift toward the desk on the right. The camera travels beside her. Without breaking stride Nora says, "You rented our honeymoon suite."



In close-up behind the desk Leon looks up and says, "I thought you were dead."



Nora stops. In a close-up she leans in and asks, "Then who did you marry?"



The bell on the desk rings once. In a tight close-up Leon turns toward the lift and whispers, "Your sister."



===== TakeFive/examples/night-desk/02.txt =====

Prop envelope: A single long ivory paper envelope with a round red wax seal. No writing.



In the same Hotel Lobby, just after midnight, Nora faces Leon across the walnut desk. They are alone.



In a medium shot Leon holds the @envelope at chest height, red seal facing the camera. Leon says, "Your sister made me promise never to open this."



In close-up Nora looks down, startled. Nora says, "I know that seal. That's my father's."



In a medium shot Leon holds out the sealed @envelope across the desk. Leon says, "He changed his will the night you disappeared."



In a close-up Nora holds the @envelope with the red seal just below her chin. Nora says, "Leon, my father died before we even met."



===== TakeFive/examples/snow.txt =====

At an isolated polar station, Kate hears her own voice coming from the radio. It says, "James. Don't open the door." Kate looks up and says, "That was my voice." Three knocks sound from outside. James says, "Someone's out there." He opens the station door to a whiteout. When Kate looks over, James is gone. Alone, she leans into the microphone and sends the warning she heard at the start: "James. Don't open the door."



===== TakeFive/examples/spare-key/01-directed.txt =====

Title: The Spare Key - The Guest

Cast June (Kristin): A woman of thirty-two with pale freckled skin, blue eyes, a blunt copper bob with bangs and a heart-shaped face.

Wardrobe June: Emerald green satin blouse with a pointed collar and tiny gold stud earrings.

Cast Eli (Ryan): A Black man of thirty-six with deep brown skin, a shaved head, expressive brows and a close neatly trimmed black beard.

Wardrobe Eli: Ivory tuxedo jacket with black lapels, white dress shirt and black bow tie.

Location Lobby: A vast square double-height Art Deco seaside hotel atrium at midnight. Broad cream marble floor, tall green marble columns, a grand chandelier and open seating areas. A long polished walnut reception desk runs across the far wall beneath a brass grid of room keys and amber globe lamps on deep teal panels. Opposite the desk are tall moonlit glass entrance doors.

Prop key: A single vintage brass key on a long scarlet diamond-shaped leather fob, unmarked.

Holder key: June

Pronounce Eli: Ee-lie



INT. Lobby

View June: Wall only. A brass grid of hanging hotel keys on deep teal panels between warm globe lamps fills the entire background immediately behind the clerk.

View Eli: Wall only. Reverse angle toward tall blue moonlit glass entrance doors with twin gold handles framed by green marble columns across the open marble floor. Cool blue night outside.

Camera: wide, locked tripod two-shot from behind the guest and to one side, keep the guest to frame left and the clerk visible on the right

Eli starts several strides from the counter, back to camera on the left, and walks across the open marble atrium toward the walnut front desk stretching horizontally across the full width of the room. His footsteps echo on the marble.

June stands behind the desk. As he approaches, she recognizes him, takes one step forward and smiles at him.

End frame: Reposition the entire man to match the smaller figure in image 2. He is now centered in the picture, standing at reception very close to the clerk. Full length rear view of the bald Black guest in his ivory dinner jacket, feet together at the bottom of the wood paneling, his head level with hers. Broad empty expanse of marble floor below his shoes fills the lower third. Preserve image 1 exactly everywhere else, including the reception desk and the smiling redheaded clerk. Photorealistic.

Cue: footsteps

Hold: 3.1



June holds his gaze just off camera left, still smiling.

June (tight, warmly): Hey, Eli.

Hold: 0.95



June stays behind the counter. She drops her gaze to the recessed screen below the countertop. Her smile fades as she reads. She keeps looking down while speaking. Both hands, keyboard and computer remain out of frame.

Cue: typing

End frame: free

June (tight, quietly): Your wife just checked in.

Hold: 1.85



Eli stops straightening his bow tie. His hand drops from his collar. He searches her face just off camera right.

Eli (tight, quietly): I buried Rose two years ago.

Hold: 2.8

Eli: You held [cut] my hand.



June looks up at him. She remembers.

End frame: free

June (beat, softly): I know.

June (tight): Room nine.

Hold: 1.75



Holder key: Lobby

Camera: insert, locked overhead on the walnut counter, staff side at top of frame

June slides the brass @key across the walnut counter toward Eli. At the top of frame a fair-skinned woman’s slender right hand with short manicured nails extends from an emerald green satin blouse cuff and pushes the key. At the bottom a dark brown Black man’s hand extends from an ivory tuxedo sleeve, palm down, waiting motionless. The scarlet leather fob trails behind. The key stops at his fingertips.

End frame: free

June (tight, off): She even paid in cash.

Hold: 1.7



Eli looks down, then back up at her, just off camera right.

Eli (tight, forced calm): Anyone could sign her name, June.

Hold: 2.0



Camera: close, slow push in, gaze left

June leans in over the desk and lowers her voice, eyes fixed just off camera left.

June (tight, coldly): Would anyone know what you put in that empty coffin?

End frame: A tighter portrait of the woman in image 1. She leans forward slightly and stares just to the left of the lens. Serious expression. She is alone in frame. Same lamps, key rack and emerald blouse. Match image 2 for framing.

Hold: 3.6



===== TakeFive/examples/spare-key/01-direction.json =====

{

"scene_direction": {

"version": 1,

"skill": "8a504572a60fd0ff2b920313d5499d0583569913c0858b205b08358071782184",

"input": "98c6e32c9dfb714d4b834215e929572db89109a8d6a91bcf01d85deaac0c743a",

"model": "deepseek/deepseek-v4-flash-0731",

"decisions": {

"shot001": {

"coverage": "written",

"response": "still",

"cue": "before",

"pacing": "written",

"end": "written",

"ending": "",

"reason": "The wide establishing shot covers his approach and her recognition from a fixed two-shot."

},

"shot002": {

"coverage": "angled",

"response": "still",

"cue": "before",

"pacing": "written",

"end": "free",

"ending": "",

"reason": "June's warm greeting is a pivotal turn from professional distance to personal recognition, needing a clear angled single."

},

"shot003": {

"coverage": "tight",

"response": "still",

"cue": "speech",

"pacing": "written",

"end": "written",

"ending": "",

"reason": "Revealing the wife's check-in sparks a shift as June drops her gaze to the screen."

},

"shot004": {

"coverage": "shoulder",

"response": "release",

"cue": "speech",

"pacing": "written",

"end": "pose",

"ending": "Eli stands with his hand lowered from the bow tie, staring directly at June off camera right.",

"reason": "Eli's belief crumbles as he searches her face, and his hand releases from the collar exactly as directed."

},

"shot005": {

"coverage": "angled",

"response": "listen",

"cue": "after",

"pacing": "written",

"end": "written",

"ending": "",

"reason": "June's memory of the funeral becomes a silent admission before she names the room."

},

"shot006": {

"coverage": "written",

"response": "still",

"cue": "speech",

"pacing": "written",

"end": "written",

"ending": "",

"reason": "The key insert is a fixed overhead shot that resolves the prop exchange without cutting away."

},

"shot007": {

"coverage": "tight",

"response": "lean",

"cue": "speech",

"pacing": "written",

"end": "free",

"ending": "",

"reason": "Eli's forced calm cracks as he argues, causing him to lean in defensively while looking back up."

},

"shot008": {

"coverage": "written",

"response": "down",

"cue": "after",

"pacing": "written",

"end": "written",

"ending": "",

"reason": "The final accusation is delivered in the established shot, with June leaning down and locking eyes off camera."

}

},

"dependencies": {

"shot001": "5043bb426e356943c7344864339fd0555fb0f3ea7c1685f52ed37272b67905c0",

"shot002": "ad286ad9aeae7ce0ed2da28e37ae99767a891b5a318db54c4350b583dbbdd785",

"shot003": "d22621cd46bcbc34e72e13070428053eebb85555a5cf66659f9e493518162e36",

"shot004": "b696fe7fb01f587dc14e79ea51c89c310a97a1c8800c06584b6aa97914ae2006",

"shot005": "05975e7493adee61fd1a6d9e16e09fd004d8471574e71661b656450752825b4b",

"shot006": "ac92dabaac3530ea24f522d838d6a7482a5c76b3f2623bd395dc00c7e5aa7476",

"shot007": "d9bce89d8e52c45c030342fc497c99a4f6560d32e005048ca8c6efe618e5bd25",

"shot008": "dcec77264d6aca62ec96e55bc6c81d596bc733340d6e088ceba3db4ea0779180"

}

}

}



===== TakeFive/examples/spare-key/01-front-desk.txt =====

Title: The Spare Key - The Guest

Cast June (Kristin): A woman of thirty-two with pale freckled skin, blue eyes, a blunt copper bob with bangs and a heart-shaped face.

Wardrobe June: Emerald green satin blouse with a pointed collar and tiny gold stud earrings.

Cast Eli (Ryan): A Black man of thirty-six with deep brown skin, a shaved head, expressive brows and a close neatly trimmed black beard.

Wardrobe Eli: Ivory tuxedo jacket with black lapels, white dress shirt and black bow tie.

Location Lobby: A vast square double-height Art Deco seaside hotel atrium at midnight. Broad cream marble floor, tall green marble columns, a grand chandelier and open seating areas. A long polished walnut reception desk runs across the far wall beneath a brass grid of room keys and amber globe lamps on deep teal panels. Opposite the desk are tall moonlit glass entrance doors.

Prop key: A single vintage brass key on a long scarlet diamond-shaped leather fob, unmarked.

Holder key: June



INT. Lobby

View June: Wall only. A brass grid of hanging hotel keys on deep teal panels between warm globe lamps fills the entire background immediately behind the clerk.

View Eli: Wall only. Reverse angle toward tall blue moonlit glass entrance doors with twin gold handles framed by green marble columns across the open marble floor. Cool blue night outside.

Camera: wide, locked tripod two-shot from behind the guest and to one side, keep the guest to frame left and the clerk visible on the right

Eli starts several strides from the counter, back to camera on the left, and walks across the open marble atrium toward the walnut front desk stretching horizontally across the full width of the room. His footsteps echo on the marble.

June stands behind the desk. As he approaches, she recognizes him, takes one step forward and smiles at him.

End frame: Reposition the entire man to match the smaller figure in image 2. He is now centered in the picture, standing at reception very close to the clerk. Full length rear view of the bald Black guest in his ivory dinner jacket, feet together at the bottom of the wood paneling, his head level with hers. Broad empty expanse of marble floor below his shoes fills the lower third. Preserve image 1 exactly everywhere else, including the reception desk and the smiling redheaded clerk. Photorealistic.

Cue: footsteps

Hold: 3.1



Camera: close, locked on the staff side of the counter, brass room hooks behind her

June holds his gaze just off camera right, still smiling.

June (tight, warmly): Hey, Eli.

Hold: 0.95



Camera: close, locked from the guest side, tight on her face and shoulders

June stays behind the counter. She drops her gaze to the recessed screen below the countertop. Her smile fades as she reads. She keeps looking down while speaking. Both hands, keyboard and computer remain out of frame.

Cue: typing

End frame: free

June (tight, quietly): Your wife just checked in.

Hold: 1.85



Camera: close, locked reverse angle

Eli stops straightening his bow tie. He searches her face just off camera left.

Eli (tight, quietly): I buried Rose two years ago.

Eli (tight): You held my hand.



Camera: close, locked

June looks up at him. She remembers.

End frame: free

June (tight, softly): I know.

June (tight): Room nine.

Hold: 1.75



Holder key: Lobby

Camera: insert, locked overhead on the walnut counter, staff side at top of frame

June slides the brass @key across the walnut counter toward Eli. At the top of frame a fair-skinned woman’s slender right hand with short manicured nails extends from an emerald green satin blouse cuff and pushes the key. At the bottom a dark brown Black man’s hand extends from an ivory tuxedo sleeve, palm down, waiting motionless. The scarlet leather fob trails behind. The key stops at his fingertips.

End frame: free

June (tight, off): She even paid in cash.

Hold: 1.7



Camera: close, locked reverse angle

Eli looks down, then back up at her, just off camera left.

Eli (tight, forced calm): Anyone could sign her name, June.

Hold: 2.0



Camera: close, slow push in

June leans in over the desk and lowers her voice, eyes fixed just off camera right.

June (tight, coldly): Would anyone know what you put in that empty coffin?

End frame: A tighter portrait of the woman in image 1. She leans forward slightly and stares just to the right of the lens. Serious expression. She is alone in frame. Same lamps, key rack and emerald blouse. Match image 2 for framing.

Hold: 3.6



===== TakeFive/examples/spare-key/01.txt =====

Title: The Spare Key - The Guest

Cast June (Kristin): A woman of thirty-two with pale freckled skin, blue eyes, a blunt copper bob with bangs and a heart-shaped face.

Wardrobe June: Emerald green satin blouse with a pointed collar and tiny gold stud earrings.

Cast Eli (Ryan): A Black man of thirty-six with deep brown skin, a shaved head, expressive brows and a close neatly trimmed black beard.

Wardrobe Eli: Ivory tuxedo jacket with black lapels, white dress shirt and black bow tie.

Location Lobby: The lobby of a small Art Deco seaside hotel at midnight. Amber globe lamps, dark teal fluted walls, brass key hooks and a polished walnut reception desk.

Prop key: A single vintage brass key on a long scarlet diamond-shaped leather fob, unmarked.

Holder key: June



INT. Lobby

View Eli: Reverse angle. Dark teal fluted wall and the curved brass banister of the hotel staircase in soft focus. A warm amber globe sconce.

June looks up from behind the walnut desk, barely breathing.

June (in disbelief): Your wife just checked in.



Eli stops adjusting his bow tie.

Eli (quietly): I buried Rose two years ago.

Eli: You held my hand.



June lifts the key just below her chin, eyes steady.

June: Room nine. She even paid in cash.



Eli narrows his eyes toward screen left, alone in the shot. The camera stays still.

Eli (forced calm): Anyone could sign her name, June.



June lowers her voice and holds his gaze.

June (beat, coldly): Would anyone know what you put in that empty coffin?



===== TakeFive/examples/spare-key/02.txt =====

Title: The Spare Key - Something Borrowed



INT. Lobby

Camera: close, locked camera, near frontal portrait with soft light on the face

Eli glances slightly to the left of the lens, eyes wide, his head still.

Eli (urgent): Keep your voice down.

Eli: Who else knows she's alive?



June blinks back tears.

June (hurt): You let me cry at an empty grave.

June: Every Sunday.



Camera: medium, chest up, static shot facing almost straight ahead

Eli lowers his eyes, then meets her gaze.

Eli: My father paid her to leave.

Eli (ashamed): I thought it was the only way we could be together.



June looks down at the key between two fingers, lips closed.

Eli (off): She promised she'd disappear.

Eli (off): Why come back tonight?



June looks up slowly, jaw tight and eyes wet.

June (beat, bitter): Because tomorrow I marry you.

June: And she wants her husband back.



===== TakeFive/examples/spare-key/03.txt =====

Title: The Spare Key - The Last Page

Pronounce Eli: Ee-lie

Location Landing: The private elevator landing upstairs in the same 1930s seaside hotel at midnight. A warm bronze Art Deco elevator gate faces tall rain-streaked windows. Teal marble walls, gold wall lamps, amber reflections on wet glass.

INT. Landing

View June: Floor to ceiling windows with rain running down the panes. Blurred harbor lights on deep blue water fill the background.

View Eli: Reverse angle, directly facing a wall of warm burnished bronze. The gold accordion lattice of the Art Deco elevator fills the frame. A single gold sunburst and a sliver of dark green marble.

Camera: close, tight portrait in blue window light, steady camera

June clenches her jaw, glaring just to the right of the lens.

June (firmly): If your wife's upstairs, what did you put in her coffin?



Camera: medium, locked camera, chest up in warm light

Eli lowers his eyes. Both hands stay at his sides.

Eli (quietly): Her wedding dress.

Eli: And the last page of your letter.



Camera: medium, rain in soft focus, static shot

Hold: 3.2

June stops in her tracks and faces right.

June: You swore you never got my letter.



Camera: close, slight dolly to the right

Eli shakes his head just once.

Eli: My father only gave me one page.

Eli: I still know it by heart.



Camera: close, face nearly front on, eyes searching just right of the lens

Hold: 2.6

June lifts her chin.

June: Then say it.



Camera: close, intimate, camera still

Eli looks to the left and draws a shaky breath. His hands are out of frame.

Eli (slow): If you still love Rose, don't come.

Eli (bridge): I can do this alone.



Camera: close, static on the listener

June turns her eyes away to the window, her lips pressed together.

Eli (off): I thought you were saying goodbye.



Camera: close, steady camera

June turns her face toward camera right. Her eyes glisten.

June (hurt): I was in labor, Eli.

June (bridge): I needed you at the hospital.



Camera: insert, macro detail, locked shot

Hold: 2.1

The brass key and its large scarlet diamond leather fob lie together on a trembling open palm. Emerald green satin cuff and a blurred rain-streaked window.



Camera: close, no camera movement

Eli goes very still. His eyebrows lift.

Eli (beat, slow): June, are you saying we had a baby?



Camera: close, locked camera, face nearly front on with rain reflected in her eyes

June looks down, holding back tears.

June (sadly): Your father came instead.

June: He held my hand when they told me the baby died.



Camera: medium, chest-up portrait, steady camera

Eli stiffens. His eyes widen in disbelief.

Eli: March third?

Eli (urgent): Was she born on March third?



Camera: close, slow push in

June stares to the right, wide eyed.

June (slow): Wait. How did you know it was a girl?



Camera: medium, hold his face in the upper half of the frame

Eli touches his lapel, eyes downcast.

Eli (uneasy): A photograph came in the mail this morning.

Eli: No return address.



Camera: close, locked camera on the silent listener

June listens, breathing quickly with lips closed.

Eli (off): A little girl with your eyes.

Eli (off): A birthday cake. Three candles.



Camera: medium, still camera

Hold: 3.1

June reaches out one trembling hand.

June (urgent): Let me see her.



Camera: close, close and still

Eli looks down, then up into the light.

Eli: There's a message on the back.

Eli (slow): Bring her mother to room nine.



===== TakeFive/examples/spare-key/04.txt =====

Title: The Spare Key - Six Minutes

Location Corridor: The upstairs hallway of the Art Deco hotel. Polished walnut doors, dark peacock blue wallpaper and amber shell-shaped sconces. A tarnished brass lock on the door to room nine. Midnight.

Location Suite: A small hotel bedroom at midnight. The only light comes from two gold pleated bedside lamps. Closed dark teal velvet drapes, carved walnut bed, rumpled white linen and a round oak nightstand. Deep warm shadows.

Location Memory: A hazy recollection of a hospital ward. The pale blue cotton of a nurse's uniform lit by soft white morning light.

Prop pendant: A single delicate polished gold swallow with two outstretched wings on a fine gold chain.

Prop envelope: A cream paper envelope closed with a red wax seal. Plain, unmarked.

Prop bands: A pair of tiny white plastic hospital wristbands lying next to each other. One with a pink stripe and one with a blue stripe.

Holder envelope: Suite

Holder bands: Suite

Holder pendant: Memory



INT. Corridor

View June: Soft amber light on midnight blue wallpaper and a long row of glowing shell-shaped sconces receding in the distance.

View Eli: Reverse angle. Polished walnut hotel door and narrow fluted brass molding bathed in soft lamplight.

Camera: close, tight front portrait with a slow push in

June looks just right of camera, frightened.

June (softly): Our daughter is behind that door.

June: I don't even know her name.



Camera: medium, chest up, still camera

Hold: 3.6

Eli tugs at his bow tie, looking left.

Eli: Her name is Lily. It's right under the date.



View June: Reverse angle. A continuous expanse of dark peacock blue wallpaper illuminated by a single fixed amber shell-shaped sconce, softly out of focus.

Camera: close, locked camera, near frontal portrait

June freezes, both eyes wide.

June (softly): Lily was my mother's name.

June: I only told one person I was going to call her that.



Wardrobe Eli: Ivory tuxedo jacket with black satin lapels over a white dress shirt. The top two buttons are undone and his throat is bare inside the open collar.

Camera: close, intimate, slow movement to the left

Hold: 2.4

Eli looks toward screen left, worried.

Eli (quietly): Who did you tell?



View June: Soft amber light on midnight blue wallpaper and a long row of glowing shell-shaped sconces receding in the distance.

Camera: medium, facing almost directly forward

June shivers.

June: The nurse. The one who held me when I woke up.



INT. Memory

Camera: insert, dreamlike macro close-up in pale blue and gold

Hold: 3.3

A tiny gold swallow pendant sways on a fine chain against the pale blue cotton of a nurse's uniform. A glint of morning sunlight touches its wing.

Eli (off): Did she wear a gold necklace?

Eli (off, bridge): A little bird on a chain?



INT. Corridor

Camera: close, focus on the eyes

June takes a moment to remember.

June (beat): It caught in my hair when she leaned down.

June: How did you know?



Camera: close, locked camera, chest-up portrait facing almost straight ahead in warm light

Hold: 3.6

Eli looks just to the left of the lens, his brow creased, his jaw tense.

Eli (slow): I gave Rose that necklace on our honeymoon.



Camera: close, locked camera, eye level portrait nearly front on

June holds a steady gaze just to the right of the lens, stunned, lips relaxed.

June: Your wife was my nurse?

June: She told me my baby died.



Holder key: Corridor

Camera: insert, extreme detail of the lock and key

Hold: 2.55

Cue: click

The brass key hangs from the brass lock in a dark walnut door. The scarlet diamond fob swings slightly.



INT. Suite

View June: Cream lampshades against teal drapes with a sliver of moonlight at the window.

View Eli: Reverse angle. A polished walnut headboard against a dark wood wall. A single gold reading lamp casts soft amber light on rumpled white bed linen at midnight.

Camera: wide, a slow moving shot of an empty room at midnight

Hold: 3.6

Cue: door

An empty unmade bed lit by the bedside lamps. Deep midnight blue outside. Moonlight on a rain-streaked pane of glass between dark curtains. No one is here.

June (off, beat): Lily, sweetheart?



Camera: medium, chest-up, static camera

Eli searches the room with his eyes.

Eli: The sheets are still warm. We just missed them.



Camera: insert, looking down at the nightstand

Hold: 3.0

A single cream envelope lies on the oak nightstand in a pool of lamplight.

Eli (off): June, there's a letter for you.



Holder envelope: June

Camera: medium, chest-up portrait in lamplight

June looks at a sheet of paper below the frame, her lips clearly visible.

June: It's from Rose.

June (reading): Eli's father made me choose.



Camera: medium, locked waist-up shot in the shadows at the foot of the bed

Hold: 3.4

Eli listens, his eyes narrowing, mouth closed.

June (off, slow): I could only save one.



Camera: close, tight on his face in the lamplight, still camera

Hold: 2.4

Eli stops breathing for a moment.

Eli: One what?



Camera: insert, locked tripod, extreme macro close-up from above

Hold: 3.9

Two tiny hospital bands side by side fill the frame. Pink and blue stripes on white plastic. Polished dark oak beneath them in warm lamplight.

June (off): Two hospital bands.

June (off): They both have my name.



Camera: medium, locked camera, hold steady

Eli looks down, keeping his face in view.

Eli: Six fourteen. Six twenty.

Eli: They were born six minutes apart.



Camera: close, natural front portrait

June takes a shallow breath.

June (slow): This one says baby girl.



Camera: close, no camera movement

Eli raises his eyes, stunned.

Eli (beat, slow): This one says baby boy.



Camera: close, very slow push in

June stares past the lens, tears welling in her eyes.

June (quietly): I had twins.

June (beat, devastated): Where's my son?



===== TakeFive/films/bay-five/input.txt =====

At a freight dispatch office an employee named Eli, in a burnt-orange work jacket, enters through the blue street door. Mara, the manager, wears a teal jacket and is seated behind the desk. Cut to Eli. He asks, "The driver just pulled up. Do you want him out front or around back?" Cut to Mara listening before the question finishes. After a short beat she replies, "Around back. Bay five is open." Cut wide as Eli goes back out the same door and Mara stays seated. Outside, Eli is already walking away.



===== TakeFive/films/bay-five/render.json =====

{

"format": 1,

"renderer": "Blender Workbench",

"width": 1280,

"timing": {

"fps": 24,

"rate": 48000,

"starts": [

0,

120,

240,

432,

552

],

"lengths": [

120,

120,

192,

120,

120

],

"frames": 672,

"speech_samples": {

"employee": 349987,

"manager": 552000

},

"bridge_seconds": 0.95

},

"shot_keys": {

"arrival": "250d2af1e2877e83e61ae87e4bd6b1968f9b42a99aff8532504876598d5a3275",

"employee": "7630e0a3d4992a7a4e40d7303307e669c9f9d77655fc503e39b68306ecc37b6b",

"manager": "04a7eb5886308703f4cb5ae5b3d6f85bf054569aaa2925606051d9c778305bb5",

"departure": "913ccc351a72f17d8c3ac6fdf08266ed4a0425eed7265df621544f944737401a",

"street": "b8f8a0970105495db7e5478a85e3f5010db5f91b636d270d3462f545fcbaf32d"

}

}



===== TakeFive/films/bay-five/scene.json =====

{

"format": 1,

"title": "Dispatch Office Interaction",

"door": "blue",

"cast": {

"employee": {

"name": "Eli",

"line": "The driver just pulled up. Do you want him out front or around back?",

"voice": "en_US-ryan-medium",

"coat": "rust"

},

"manager": {

"name": "Mara",

"line": "Around back. Bay five is open.",

"voice": "en_US-kristin-medium",

"coat": "teal"

}

},

"bridge": 0.95,

"reply_beat": 0.55,

"exit_crossing": 0.75,

"shots": [

{

"id": "arrival",

"seconds": 5,

"lens": 30

},

{

"id": "employee",

"seconds": 5,

"lens": 52

},

{

"id": "manager",

"seconds": 8,

"lens": 55

},

{

"id": "departure",

"seconds": 5,

"lens": 30

},

{

"id": "street",

"seconds": 5,

"lens": 34

}

]

}



===== TakeFive/films/bay-five/verification.json =====

{

"frames": 672,

"seconds": 28.0,

"fps": 24,

"width": 1280,

"height": 720,

"audio": "aac",

"sample_rate": 48000,

"rendered_shots": [

"manager"

],

"elapsed_seconds": 54.5

}



===== TakeFive/films/bay-five/voices/employee.mouth.json =====

[

{

"start": 0.0,

"end": 0.03,

"value": "X"

},

{

"start": 0.03,

"end": 0.21,

"value": "B"

},

{

"start": 0.21,

"end": 0.28,

"value": "C"

},

{

"start": 0.28,

"end": 0.35,

"value": "B"

},

{

"start": 0.35,

"end": 0.42,

"value": "G"

},

{

"start": 0.42,

"end": 0.49,

"value": "E"

},

{

"start": 0.49,

"end": 0.7,

"value": "B"

},

{

"start": 0.7,

"end": 0.78,

"value": "A"

},

{

"start": 0.78,

"end": 0.96,

"value": "F"

},

{

"start": 0.96,

"end": 1.1,

"value": "C"

},

{

"start": 1.1,

"end": 1.43,

"value": "A"

},

{

"start": 1.43,

"end": 1.63,

"value": "F"

},

{

"start": 1.63,

"end": 1.7,

"value": "D"

},

{

"start": 1.7,

"end": 1.84,

"value": "B"

},

{

"start": 1.84,

"end": 1.92,

"value": "A"

},

{

"start": 1.92,

"end": 1.97,

"value": "C"

},

{

"start": 1.97,

"end": 2.08,

"value": "B"

},

{

"start": 2.08,

"end": 2.22,

"value": "G"

},

{

"start": 2.22,

"end": 2.29,

"value": "B"

},

{

"start": 2.29,

"end": 2.36,

"value": "C"

},

{

"start": 2.36,

"end": 2.92,

"value": "E"

},

{

"start": 2.92,

"end": 2.99,

"value": "C"

},

{

"start": 2.99,

"end": 3.06,

"value": "E"

},

{

"start": 3.06,

"end": 3.13,

"value": "B"

},

{

"start": 3.13,

"end": 3.21,

"value": "A"

},

{

"start": 3.21,

"end": 3.46,

"value": "C"

},

{

"start": 3.46,

"end": 3.53,

"value": "B"

},

{

"start": 3.53,

"end": 3.65,

"value": "X"

}

]



===== TakeFive/films/bay-five/voices/manager.mouth.json =====

[

{

"start": 0.0,

"end": 0.03,

"value": "X"

},

{

"start": 0.03,

"end": 0.13,

"value": "E"

},

{

"start": 0.13,

"end": 0.27,

"value": "C"

},

{

"start": 0.27,

"end": 0.34,

"value": "E"

},

{

"start": 0.34,

"end": 0.41,

"value": "B"

},

{

"start": 0.41,

"end": 0.49,

"value": "A"

},

{

"start": 0.49,

"end": 0.79,

"value": "C"

},

{

"start": 0.79,

"end": 1.13,

"value": "B"

},

{

"start": 1.13,

"end": 1.25,

"value": "A"

},

{

"start": 1.25,

"end": 1.35,

"value": "C"

},

{

"start": 1.35,

"end": 1.42,

"value": "B"

},

{

"start": 1.42,

"end": 1.56,

"value": "G"

},

{

"start": 1.56,

"end": 1.7,

"value": "C"

},

{

"start": 1.7,

"end": 1.77,

"value": "B"

},

{

"start": 1.77,

"end": 1.84,

"value": "G"

},

{

"start": 1.84,

"end": 1.91,

"value": "B"

},

{

"start": 1.91,

"end": 1.98,

"value": "E"

},

{

"start": 1.98,

"end": 2.06,

"value": "A"

},

{

"start": 2.06,

"end": 2.41,

"value": "C"

},

{

"start": 2.41,

"end": 2.47,

"value": "X"

}

]



===== TakeFive/films/office/input.txt =====

At a freight dispatch office an employee named Eli, in a burnt-orange work jacket, enters through the blue street door. Mara, the manager, wears a teal jacket and is seated behind the desk. Cut to Eli. He asks, "The driver just pulled up. Do you want him out front or around back?" Cut to Mara listening before the question finishes. After a short beat she replies, "Around back. Bay two is open." Cut wide as Eli goes back out the same door and Mara stays seated. Outside, Eli is already walking away.



===== TakeFive/films/office/render.json =====

{

"format": 1,

"renderer": "Blender Workbench",

"width": 1280,

"timing": {

"fps": 24,

"rate": 48000,

"starts": [

0,

120,

240,

432,

552

],

"lengths": [

120,

120,

192,

120,

120

],

"frames": 672,

"speech_samples": {

"employee": 349987,

"manager": 552000

},

"bridge_seconds": 0.95

},

"shot_keys": {

"arrival": "250d2af1e2877e83e61ae87e4bd6b1968f9b42a99aff8532504876598d5a3275",

"employee": "7630e0a3d4992a7a4e40d7303307e669c9f9d77655fc503e39b68306ecc37b6b",

"manager": "fbf524e90dcf7289b2c92e6b7855bf6d4f2c35e8054067466e858e26aef7258a",

"departure": "913ccc351a72f17d8c3ac6fdf08266ed4a0425eed7265df621544f944737401a",

"street": "b8f8a0970105495db7e5478a85e3f5010db5f91b636d270d3462f545fcbaf32d"

}

}



===== TakeFive/films/office/scene.json =====

{

"format": 1,

"title": "Dispatch Office Interaction",

"door": "blue",

"cast": {

"employee": {

"name": "Eli",

"line": "The driver just pulled up. Do you want him out front or around back?",

"voice": "en_US-ryan-medium",

"coat": "rust"

},

"manager": {

"name": "Mara",

"line": "Around back. Bay two is open.",

"voice": "en_US-kristin-medium",

"coat": "teal"

}

},

"bridge": 0.95,

"reply_beat": 0.55,

"exit_crossing": 0.75,

"shots": [

{

"id": "arrival",

"seconds": 5,

"lens": 30

},

{

"id": "employee",

"seconds": 5,

"lens": 52

},

{

"id": "manager",

"seconds": 8,

"lens": 55

},

{

"id": "departure",

"seconds": 5,

"lens": 30

},

{

"id": "street",

"seconds": 5,

"lens": 34

}

]

}



===== TakeFive/films/office/verification.json =====

{

"frames": 672,

"seconds": 28.0,

"fps": 24,

"width": 1280,

"height": 720,

"audio": "aac",

"sample_rate": 48000,

"rendered_shots": [

"arrival",

"employee",

"manager",

"departure",

"street"

],

"elapsed_seconds": 124.2

}



===== TakeFive/films/office/voices/employee.mouth.json =====

[

{

"start": 0.0,

"end": 0.03,

"value": "X"

},

{

"start": 0.03,

"end": 0.21,

"value": "B"

},

{

"start": 0.21,

"end": 0.28,

"value": "C"

},

{

"start": 0.28,

"end": 0.35,

"value": "B"

},

{

"start": 0.35,

"end": 0.42,

"value": "G"

},

{

"start": 0.42,

"end": 0.49,

"value": "E"

},

{

"start": 0.49,

"end": 0.7,

"value": "B"

},

{

"start": 0.7,

"end": 0.78,

"value": "A"

},

{

"start": 0.78,

"end": 0.96,

"value": "F"

},

{

"start": 0.96,

"end": 1.1,

"value": "C"

},

{

"start": 1.1,

"end": 1.43,

"value": "A"

},

{

"start": 1.43,

"end": 1.63,

"value": "F"

},

{

"start": 1.63,

"end": 1.7,

"value": "D"

},

{

"start": 1.7,

"end": 1.84,

"value": "B"

},

{

"start": 1.84,

"end": 1.92,

"value": "A"

},

{

"start": 1.92,

"end": 1.97,

"value": "C"

},

{

"start": 1.97,

"end": 2.08,

"value": "B"

},

{

"start": 2.08,

"end": 2.22,

"value": "G"

},

{

"start": 2.22,

"end": 2.29,

"value": "B"

},

{

"start": 2.29,

"end": 2.36,

"value": "C"

},

{

"start": 2.36,

"end": 2.92,

"value": "E"

},

{

"start": 2.92,

"end": 2.99,

"value": "C"

},

{

"start": 2.99,

"end": 3.06,

"value": "E"

},

{

"start": 3.06,

"end": 3.13,

"value": "B"

},

{

"start": 3.13,

"end": 3.21,

"value": "A"

},

{

"start": 3.21,

"end": 3.46,

"value": "C"

},

{

"start": 3.46,

"end": 3.53,

"value": "B"

},

{

"start": 3.53,

"end": 3.65,

"value": "X"

}

]



===== TakeFive/films/office/voices/manager.mouth.json =====

[

{

"start": 0.0,

"end": 0.03,

"value": "X"

},

{

"start": 0.03,

"end": 0.14,

"value": "E"

},

{

"start": 0.14,

"end": 0.21,

"value": "C"

},

{

"start": 0.21,

"end": 0.28,

"value": "E"

},

{

"start": 0.28,

"end": 0.35,

"value": "B"

},

{

"start": 0.35,

"end": 0.43,

"value": "A"

},

{

"start": 0.43,

"end": 0.65,

"value": "C"

},

{

"start": 0.65,

"end": 1.03,

"value": "B"

},

{

"start": 1.03,

"end": 1.15,

"value": "A"

},

{

"start": 1.15,

"end": 1.26,

"value": "C"

},

{

"start": 1.26,

"end": 1.47,

"value": "F"

},

{

"start": 1.47,

"end": 1.61,

"value": "B"

},

{

"start": 1.61,

"end": 1.68,

"value": "E"

},

{

"start": 1.68,

"end": 1.76,

"value": "A"

},

{

"start": 1.76,

"end": 2.0,

"value": "C"

},

{

"start": 2.0,

"end": 2.09,

"value": "X"

}

]



===== TakeFive/films/signal-in-the-snow/crossing-first/film.json =====

{

"title": "Three Taps",

"style": "Restrained photographic polar drama, practical warm lamp and cold blue fill. No captions.",

"fps": 24,

"size": [1024, 576],

"characters": {

"kate": "Senior operator, remains at the base radio.",

"james": "Field operator, checks the outer threshold.",

"stranger": "Disembodied radio voice only."

},

"locations": {

"interior": "Inside the polar station. Closed outer hatch on the left, radio desk beneath the window on the right.",

"exterior": "Outside the same hatch, on the snow beside the station wall and building corner.",

"black": "Editorial black."

},

"assets": {

"james": {

"label": "James",

"parent": null,

"references": [],

"description": "Character turnaround on neutral gray: front and profile full body plus a large head study of the SAME man, late twenties, angular face, dark curly hair under charcoal earflap hat, faded vermilion survival suit with graphite knees, short black gloves and insulated boots. Empty hands."

},

"james_green": {

"label": "James, forest-green suit",

"parent": null,

"references": ["james"],

"description": "Edit the supplied James character sheet. Recolor the faded vermilion fabric of his survival suit to clearly visible forest green in every view. Keep the same man's face, head study, poses, suit construction, graphite knees, charcoal earflap hat, black gloves, boots and neutral gray backdrop. Preserve every detail outside the red fabric."

},

"kate": {

"label": "Kate",

"parent": null,

"references": [],

"description": "Three studies of the SAME late-forties woman: full body standing, seated profile working at desk height, and face close-up. Short silver-streaked chestnut hair, lined expressive face, navy wool work jacket, cream crewneck sweater, brass ring on a short lanyard, dark trousers. Neutral backdrop."

},

"door": {

"label": "Outer door and latch",

"parent": "cabin",

"references": [],

"description": "Design reference pair of the same closed blue-grey insulated steel personnel hatch at a polar station, its interior face in front elevation plus a detail of its brushed horizontal silver latch. No window in door. Hinges left viewed from room, single handle right. Distinctive chipped lower corner."

},

"window": {

"label": "Station window",

"parent": "cabin",

"references": [],

"description": "A horizontal rectangular double-glazed polar cabin window with rounded corners and a charcoal metal frame. Frost at the edges. Blue-white snow visible outside. Straight-on architectural detail."

},

"desk": {

"label": "Radio desk",

"parent": "cabin",

"references": [],

"description": "Isolated empty broad utilitarian honey-toned birch plywood radio workbench, straight rectangular top, two square grey steel support frames. Three-quarter furniture photograph showing entire desk, no drawers or shelf."

},

"chair": {

"label": "Kate’s chair",

"parent": "cabin",

"references": [],

"description": "A single sturdy navy upholstered task chair, low back, no armrests, black metal footing. Front three-quarter furniture design photograph."

},

"desk_lamp": {

"label": "Desk lamp",

"parent": "desk",

"references": [],

"description": "Small amber-painted metal task lamp with conical shade, adjustable angled neck and heavy round base, switched on. Isolated object."

},

"receiver": {

"label": "Base radio",

"parent": "desk",

"references": [],

"description": "One squat charcoal steel tabletop transceiver. Front three-quarter catalog photograph: amber analog meter on left, six narrow vertical speaker slots on right of front face, one prominent black tuning knob below meter, small amber pilot. Wired mic jack at bottom right. No handset or antenna."

},

"mic": {

"label": "Wired desk microphone",

"parent": "desk",

"references": [

"receiver"

],

"description": "Show the referenced base transceiver with its wired oval black desk microphone on a short silver stalk, black weighted push-to-talk foot and coiled black cable plugged into receiver. Entire connection visible on plain wood. The microphone is the foreground subject."

},

"walkie": {

"label": "James’s walkie",

"parent": null,

"references": [],

"description": "One narrow palm-sized charcoal rubber handheld two-way radio, short black antenna at upper left, distinctive mustard yellow side talk button, belt clip. Product reference showing front and side of same design. No cradle."

},

"charger": {

"label": "Walkie charger",

"parent": "desk",

"references": [

"walkie"

],

"description": "Matched two-view product reference. Left: the referenced handheld radio seated upright in a low black desktop charging cradle. Right: same cradle empty, recessed socket and two brass contacts visible. Simple neutral background."

},

"cabin": {

"label": "Station interior",

"parent": null,

"references": [

"door",

"window",

"desk"

],

"description": "Interior establishing photograph, camera looking across a cramped steel polar station radio room. Closed referenced hatch at back LEFT, referenced birch workbench at RIGHT beneath the referenced frosted window. Open walking aisle from hatch to desk, grounded floor, amber practical light and cold snow fill. Empty of people."

},

"cabin_closed": {

"label": "Station interior, hatch sealed",

"parent": null,

"references": ["cabin", "door"],

"description": "One photographic interior view of the same empty radio room as the first reference. Close the exterior hatch fully. Fill the ENTIRE doorway opening on the left with the opaque blue-grey steel door leaf, flush inside its frame, horizontal silver latch engaged. An uninterrupted steel surface covers the threshold from top to floor. No daylight or snow around the door. The only snow visible is through the frosted window on the right. Keep the birch radio desk, practical lamp and room proportions from the first reference. Show one room, no panels, no people."

},

"cabin_sealed": {

"label": "Radio room with fully latched door",

"parent": null,

"references": ["door", "workstation"],

"description": "Wide frontal photograph from inside an empty polar station. Left wall has a fully closed flush steel hatch: an opaque rectangular blue steel panel with latch, all four edges seated snugly in its steel jamb. Right wall has a birch radio desk, amber practical lamp, radio equipment and a frosted window. Continuous dry interior floor from left to right. Snow visible through window glass only. Single finished photographic room."

},

"workstation": {

"label": "Dressed radio desk",

"parent": "cabin",

"references": [

"mic",

"charger",

"desk_lamp",

"chair"

],

"description": "Integrated set detail at Kate's birch workbench below a frosted window. Match the supplied designs: transceiver at left, separate wired microphone in middle, handheld upright in charging cradle at right. Amber task lamp and low navy chair. Clearly distinguish the two radios. No people."

},

"exterior": {

"label": "Station exterior",

"parent": null,

"references": [

"door",

"window",

"cabin"

],

"description": "Camera stands on the snow looking back at the OUTSIDE of the same single-storey steel polar cabin. Show corresponding outer face of the hatch, frosted window and the near corner of the building; retain plausible orientation relative to interior. Blue dusk, drifting snow. No people."

}

},

"shots": [

{

"id": "cross",

"room_reference": "cabin_sealed",

"asset_variants": {"james": "james_green"},

"set": "interior",

"action": "Three taps from the receiver. James crosses the room from the shut outer door. Kate turns toward him as he arrives. The handheld remains docked.",

"sound": [

{

"source": "receiver",

"cue": "tap"

},

{

"source": "receiver",

"cue": "tap"

},

{

"source": "receiver",

"cue": "tap"

}

],

"must": [

"closed hatch visible"

],

"assets": [

"james",

"kate",

"door",

"window",

"desk",

"chair",

"desk_lamp",

"receiver",

"mic",

"walkie",

"charger",

"cabin",

"workstation"

],

"camera": "From inside the room, open on James full-length at the closed hatch, with Kate and the desk initially out of frame. Travel sideways with the crossing and let James move within the composition. Leave space in his direction of travel. The hatch slips off the left edge and the desk and Kate enter from the right. End on James beside seated Kate. Keep floor and interior walls filling the view throughout."

},

{

"id": "listen",

"frames": 96,

"set": "interior",

"action": "They lean toward the receiver. James turns toward the outer door.",

"sound": [

{

"frame": 4,

"source": "receiver",

"cue": "three taps"

},

{

"frame": 32,

"source": "stranger through receiver",

"cue": "Can somebody open the door?"

}

],

"camera": "Two-shot at the radio desk."

},

{

"id": "pickup",

"frames": 120,

"set": "interior",

"action": "James takes the handheld in his right glove. Empty cradle remains in frame.",

"sound": [

{

"frame": 6,

"source": "james",

"cue": "I'll check the outer door. Stay on the set."

}

],

"camera": "Close insert on the handheld and its charger."

},

{

"id": "latch",

"frames": 72,

"set": "interior",

"action": "At the threshold James opens the door with his left hand, walkie in his right.",

"sound": [

{

"frame": 25,

"source": "latch",

"cue": "click"

}

],

"camera": "Close insert on the outer door latch."

},

{

"id": "outside",

"frames": 120,

"set": "exterior",

"action": "Outside with James. Station wall and open doorway behind him. He radios back and rounds the corner.",

"sound": [

{

"frame": 2,

"source": "wind",

"cue": "gust"

},

{

"frame": 35,

"source": "james over handheld",

"cue": "Kate? There's nobody here."

}

],

"camera": "Exterior camera on the snow with James. Keep the station wall and open doorway behind him."

},

{

"id": "wait",

"frames": 60,

"set": "interior",

"action": "Kate listens for another call; her gaze lifts to the door.",

"sound": [

{

"frame": 1,

"source": "receiver",

"cue": "hiss"

}

],

"camera": "Hold on Kate listening at the desk."

},

{

"id": "transmit",

"frames": 96,

"set": "interior",

"action": "Kate keys the wired desk microphone. Same receiver, empty charger.",

"sound": [

{

"frame": 24,

"source": "kate",

"cue": "James, come back inside."

}

],

"camera": "Close on Kate and her wired desk microphone."

},

{

"id": "black",

"frames": 48,

"set": "black",

"action": "Cut to black. Three taps answer.",

"sound": [

{

"frame": 8,

"source": "receiver",

"cue": "tap"

},

{

"frame": 16,

"source": "receiver",

"cue": "tap"

},

{

"frame": 24,

"source": "receiver",

"cue": "tap"

}

]

}

],

"initial_attachments": {

"walkie": "charger",

"mic": "desk",

"receiver": "desk",

"charger": "desk",

"door": "cabin"

}

}

You stopped this response
===== TakeFive/films/signal-in-the-snow/draft-a/build_cut.py =====

"""Rebuild the approved Draft A picture edit and radio mix from sequence.json."""

import json

import subprocess

import wave

from pathlib import Path

from tempfile import TemporaryDirectory



import numpy as np

from scipy.signal import butter, sosfilt



HERE = Path(__file__).resolve().parent

ROOT = HERE.parents[3]

TAKE = ROOT / "TakeFive"

COMFY = ROOT / "comfy-local/output"

OLD = TAKE / "output/signal-in-the-snow/ab4bc60569aef8/shots"

SPEC = json.loads((HERE / "sequence.json").read_text(encoding="utf-8-sig"))

RATE = 48000

FPS = SPEC["fps"]





def ffmpeg(*args):

return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)])





def clip_for(shot):

name = shot["source"]

if name == "proper-james":

return COMFY / "phase0/proper-james_00001_.mp4"

if name == "listen-together":

return COMFY / "phase0/S1-listen-together_FINAL.mp4"

if name == "generate":

job = json.loads((HERE / (shot["id"] + "-job.json")).read_text())

return COMFY / job["output"]

return OLD / (name + ".mp4")





def soundtrack(tmp):

shots = SPEC["shots"]

starts = {}

cursor = 0

for shot in shots:

starts[shot["id"]] = cursor

cursor += shot["frames"] * RATE // FPS

rng = np.random.default_rng(5002)

noise = rng.normal(size=cursor)

mix = np.zeros(cursor)

def add(at, samples):

end = at + len(samples)

assert end <= cursor

mix[at:end] += samples

def band(low, high):

return sosfilt(butter(3, [low, high], fs=RATE, btype="bandpass", output="sos"), noise)

mix[:starts["black"]] += .008 * band(120, 1600)[:starts["black"]]

wind = band(75, 980)

a, b = starts["latch"], starts["transmit"]

envelope = np.interp(np.arange(b-a), [0, RATE*2, starts["outside"]-a, starts["wait"]-a, b-a], [0,.02,.12,.08,.01])

mix[a:b] += wind[a:b] * envelope

for shot, at in SPEC["taps"]:

for spacing in (0, .32, .67):

t = np.arange(int(RATE*.16))/RATE

tap = np.exp(-t*47)*(.19*np.sin(2*np.pi*520*t)+.08*np.sin(2*np.pi*1450*t))

add(starts[shot]+round((at+spacing)*RATE),tap)

voices = TAKE / "runtime/voices"

for line in SPEC["dialogue"]:

voice = "ryan" if line["voice"] == "james" else "kristin"

wav = tmp / (line["shot"]+".wav")

subprocess.run([str(TAKE/"runtime/piper/piper.exe"), "--model", str(voices/("en_US-"+voice+"-medium.onnx")), "--output_file",str(wav)],input=(line["text"]+"\n").encode(),check=True)

effect = "highpass=f=350,lowpass=f=2450" if line["radio"] else "highpass=f=75"

samples=np.frombuffer(ffmpeg("-i",wav,"-af",effect,"-ac",1,"-ar",RATE,"-f","f32le","pipe:1"),dtype="<f4")

at=starts[line["shot"]]+round(line["at"]*RATE)

shot=next(s for s in shots if s["id"]==line["shot"])

assert at+len(samples)<=starts[line["shot"]]+shot["frames"]*RATE//FPS, line

add(at,samples*(.53/max(.01,np.abs(samples).max())))

with wave.open(str(HERE/"radio-mix.wav"),"wb") as out:

out.setparams((1,2,RATE,0,"NONE",""))

out.writeframes((np.clip(mix,-1,1)*32767).astype("<i2").tobytes())





def assemble(tmp):

segments = []

for shot in SPEC["shots"]:

out=tmp/(shot["id"]+".mp4")

source=["-f","lavfi","-i","color=black:s=1024x576:r=24"] if shot["source"]=="black" else ["-ss",str(shot.get("source_in_frame",0)/FPS),"-i",clip_for(shot)]

ffmpeg(*source,"-an","-vf","fps=24,scale=1024:576:force_original_aspect_ratio=increase,crop=1024:576,setsar=1","-frames:v",shot["frames"],"-c:v","libx264","-crf",16,"-pix_fmt","yuv420p",out)

n=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=nb_frames","-of","csv=p=0",str(out)],text=True)

assert int(n)==shot["frames"],shot

segments.append("file '"+out.name+"'")

listing=tmp/"edit.txt"

listing.write_text("\n".join(segments))

ffmpeg("-f","concat","-safe",0,"-i",listing,"-i",HERE/"radio-mix.wav","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-movflags","+faststart",HERE/"Three Taps.mp4")





if __name__=="__main__":

import sys

with TemporaryDirectory() as folder:

tmp=Path(folder)

if "--picture-only" not in sys.argv:

soundtrack(tmp)

if "--sound-only" not in sys.argv:

assemble(tmp)



===== TakeFive/films/signal-in-the-snow/draft-a/keyframe-test-job.json =====

{

"graph": {

"119": {

"class_type": "VAELoader",

"inputs": {

"vae_name": "minimax_h3_video_vae_fp16.safetensors"

}

},

"120": {

"class_type": "VAELoader",

"inputs": {

"vae_name": "minimax_h3_audio_vae_fp32.safetensors"

}

},

"121": {

"class_type": "VAEDecodeAudio",

"inputs": {

"samples": [

"125",

0

],

"vae": [

"120",

0

]

}

},

"123": {

"class_type": "KSamplerSelect",

"inputs": {

"sampler_name": "res_multistep"

}

},

"124": {

"class_type": "BasicScheduler",

"inputs": {

"model": [

"127",

0

],

"scheduler": "simple",

"steps": 20,

"denoise": 1

}

},

"125": {

"class_type": "SamplerCustomAdvanced",

"inputs": {

"noise": [

"129",

0

],

"guider": [

"126",

0

],

"sampler": [

"123",

0

],

"sigmas": [

"124",

0

],

"latent_image": [

"136",

1

]

}

},

"126": {

"class_type": "BasicGuider",

"inputs": {

"model": [

"127",

0

],

"conditioning": [

"148",

0

]

}

},

"127": {

"class_type": "UNETLoader",

"inputs": {

"unet_name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",

"weight_dtype": "default"

}

},

"128": {

"class_type": "CLIPLoader",

"inputs": {

"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",

"type": "minimax",

"device": "default"

}

},

"129": {

"class_type": "RandomNoise",

"inputs": {

"noise_seed": 313131233214711

}

},

"136": {

"class_type": "MiniMaxH3ReferenceToVideo",

"inputs": {

"clip": [

"128",

0

],

"vae": [

"119",

0

],

"audio_vae": [

"120",

0

],

"ref_images.ref_image_0": [

"137",

0

],

"ref_images.ref_image_1": [

"139",

0

],

"prompt": "Tight continuous live action insert. On the wooden polar station desk from Picture 2, a compact black handheld walkie-talkie with a rubber antenna sits in its charging cradle. One black-gloved hand and orange-red survival sleeve of James from Picture 1 enters, grasps the walkie, lifts it fully out of the cradle and carries it off screen. Hold on the empty cradle. Warm desk lamp, cold window spill. No faces or lettering.",

"width": 1024,

"height": 576,

"length": 124,

"ref_image_size": "match"

}

},

"122": {

"class_type": "VAEDecode",

"inputs": {

"samples": [

"125",

0

],

"vae": [

"119",

0

]

}

},

"130": {

"class_type": "CreateVideo",

"inputs": {

"images": [

"122",

0

],

"audio": [

"121",

0

],

"fps": 24

}

},

"139": {

"class_type": "LoadImage",

"inputs": {

"image": "speech-phase0-a1-v10-composed.png"

}

},

"92": {

"class_type": "SaveVideo",

"inputs": {

"video": [

"130",

0

],

"filename_prefix": "snow-draft-a/keyframe-pickup",

"format": "auto",

"codec": "auto"

}

},

"137": {

"class_type": "LoadImage",

"inputs": {

"image": "phase0-b1-james.png"

}

},

"145": {

"class_type": "LoadImage",

"inputs": {

"image": "snow-draft-a-start.png"

}

},

"147": {

"class_type": "MiniMaxH3AddGuide",

"inputs": {

"positive": [

"136",

0

],

"latent": [

"136",

1

],

"vae": [

"119",

0

],

"image": [

"145",

0

],

"frame_idx": 0

}

},

"146": {

"class_type": "LoadImage",

"inputs": {

"image": "snow-draft-a-end.png"

}

},

"148": {

"class_type": "MiniMaxH3AddGuide",

"inputs": {

"positive": [

"147",

0

],

"latent": [

"136",

1

],

"vae": [

"119",

0

],

"image": [

"146",

0

],

"frame_idx": 123

}

}

},

"prompt_id": "9ad17bb6-e9c9-4324-8945-8b36a8ed6164",

"number": 6,

"node_errors": {},

"output": "snow-draft-a/keyframe-pickup_00001_.mp4"

}



===== TakeFive/films/signal-in-the-snow/draft-a/outside-job.json =====

{

"graph": {

"119": {

"class_type": "VAELoader",

"inputs": {

"vae_name": "minimax_h3_video_vae_fp16.safetensors"

}

},

"120": {

"class_type": "VAELoader",

"inputs": {

"vae_name": "minimax_h3_audio_vae_fp32.safetensors"

}

},

"121": {

"class_type": "VAEDecodeAudio",

"inputs": {

"samples": [

"125",

0

],

"vae": [

"120",

0

]

}

},

"123": {

"class_type": "KSamplerSelect",

"inputs": {

"sampler_name": "res_multistep"

}

},

"124": {

"class_type": "BasicScheduler",

"inputs": {

"model": [

"127",

0

],

"scheduler": "simple",

"steps": 20,

"denoise": 1

}

},

"125": {

"class_type": "SamplerCustomAdvanced",

"inputs": {

"noise": [

"129",

0

],

"guider": [

"126",

0

],

"sampler": [

"123",

0

],

"sigmas": [

"124",

0

],

"latent_image": [

"136",

1

]

}

},

"126": {

"class_type": "BasicGuider",

"inputs": {

"model": [

"127",

0

],

"conditioning": [

"136",

0

]

}

},

"127": {

"class_type": "UNETLoader",

"inputs": {

"unet_name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",

"weight_dtype": "default"

}

},

"128": {

"class_type": "CLIPLoader",

"inputs": {

"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",

"type": "minimax",

"device": "default"

}

},

"129": {

"class_type": "RandomNoise",

"inputs": {

"noise_seed": 313131233214711

}

},

"136": {

"class_type": "MiniMaxH3ReferenceToVideo",

"inputs": {

"clip": [

"128",

0

],

"vae": [

"119",

0

],

"audio_vae": [

"120",

0

],

"ref_images.ref_image_0": [

"137",

0

],

"ref_images.ref_image_1": [

"139",

0

],

"prompt": "Locked view from inside a polar station window out into windswept snow at blue dusk. Outside the window James from Picture 1 wears his orange-red survival suit and ear-flap hat. Checking the deserted threshold, he raises a black handheld radio to his mouth, reports back, lowers it and walks out of view to screen right. Hold on the empty snow blowing past the window. One man. No other people. Photographic realism.",

"width": 1024,

"height": 576,

"length": 124,

"ref_image_size": "match"

}

},

"122": {

"class_type": "VAEDecode",

"inputs": {

"samples": [

"125",

0

],

"vae": [

"119",

0

]

}

},

"130": {

"class_type": "CreateVideo",

"inputs": {

"images": [

"122",

0

],

"audio": [

"121",

0

],

"fps": 24

}

},

"139": {

"class_type": "LoadImage",

"inputs": {

"image": "speech-phase0-a1-v10-composed.png"

}

},

"92": {

"class_type": "SaveVideo",

"inputs": {

"video": [

"130",

0

],

"filename_prefix": "snow-draft-a/outside",

"format": "auto",

"codec": "auto"

}

},

"137": {

"class_type": "LoadImage",

"inputs": {

"image": "phase0-b1-james.png"

}

}

},

"prompt_id": "2babcf7a-0f30-457f-9fba-ae2487c35053",

"number": 5,

"node_errors": {},

"output": "snow-draft-a/outside_00001_.mp4"

}



===== TakeFive/films/signal-in-the-snow/draft-a/pickup-job.json =====

{

"graph": {

"119": {

"class_type": "VAELoader",

"inputs": {

"vae_name": "minimax_h3_video_vae_fp16.safetensors"

}

},

"120": {

"class_type": "VAELoader",

"inputs": {

"vae_name": "minimax_h3_audio_vae_fp32.safetensors"

}

},

"121": {

"class_type": "VAEDecodeAudio",

"inputs": {

"samples": [

"125",

0

],

"vae": [

"120",

0

]

}

},

"123": {

"class_type": "KSamplerSelect",

"inputs": {

"sampler_name": "res_multistep"

}

},

"124": {

"class_type": "BasicScheduler",

"inputs": {

"model": [

"127",

0

],

"scheduler": "simple",

"steps": 20,

"denoise": 1

}

},

"125": {

"class_type": "SamplerCustomAdvanced",

"inputs": {

"noise": [

"129",

0

],

"guider": [

"126",

0

],

"sampler": [

"123",

0

],

"sigmas": [

"124",

0

],

"latent_image": [

"136",

1

]

}

},

"126": {

"class_type": "BasicGuider",

"inputs": {

"model": [

"127",

0

],

"conditioning": [

"136",

0

]

}

},

"127": {

"class_type": "UNETLoader",

"inputs": {

"unet_name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",

"weight_dtype": "default"

}

},

"128": {

"class_type": "CLIPLoader",

"inputs": {

"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",

"type": "minimax",

"device": "default"

}

},

"129": {

"class_type": "RandomNoise",

"inputs": {

"noise_seed": 313131233214711

}

},

"136": {

"class_type": "MiniMaxH3ReferenceToVideo",

"inputs": {

"clip": [

"128",

0

],

"vae": [

"119",

0

],

"audio_vae": [

"120",

0

],

"ref_images.ref_image_0": [

"137",

0

],

"ref_images.ref_image_1": [

"139",

0

],

"prompt": "Tight continuous live action insert. On the wooden polar station desk from Picture 2, a compact black handheld walkie-talkie with a rubber antenna sits in its charging cradle. One black-gloved hand and orange-red survival sleeve of James from Picture 1 enters, grasps the walkie, lifts it fully out of the cradle and carries it off screen. Hold on the empty cradle. Warm desk lamp, cold window spill. No faces or lettering.",

"width": 1024,

"height": 576,

"length": 124,

"ref_image_size": "match"

}

},

"122": {

"class_type": "VAEDecode",

"inputs": {

"samples": [

"125",

0

],

"vae": [

"119",

0

]

}

},

"130": {

"class_type": "CreateVideo",

"inputs": {

"images": [

"122",

0

],

"audio": [

"121",

0

],

"fps": 24

}

},

"139": {

"class_type": "LoadImage",

"inputs": {

"image": "speech-phase0-a1-v10-composed.png"

}

},

"92": {

"class_type": "SaveVideo",

"inputs": {

"video": [

"130",

0

],

"filename_prefix": "snow-draft-a/pickup",

"format": "auto",

"codec": "auto"

}

},

"137": {

"class_type": "LoadImage",

"inputs": {

"image": "phase0-b1-james.png"

}

}

},

"prompt_id": "e83cc02a-b83f-40d1-a840-d5522eea7c08",

"number": 4,

"node_errors": {},

"output": "snow-draft-a/pickup_00001_.mp4"

}



===== TakeFive/films/signal-in-the-snow/draft-a/README.md =====

# Signal in the Snow — Three Taps



[Watch Draft A](Three%20Taps.mp4) · [Shot order and sound cues](sequence.json) · [Radio mix](radio-mix.wav)



The desk crossing is the approved proper-james take. The pickup and snowy exterior were generated locally for this cut using the MiniMax H3 reference model, 20 sampling steps and still references. Their saved submissions identify the input files, model settings and output paths. The receiver, listening two-shot, latch, waiting shot and transmission use existing project footage. The four lines were recorded with local Piper voices and placed against the picture edit. The final taps play over black. The episode ends before Kate goes outside.



## Edit



| Time | Picture and sound |

| --- | --- |

| 0:00–0:03 | Three taps from the receiver. |

| 0:03–0:08.17 | James crosses to Kate at the radio desk. |

| 0:08.17–0:12.17 | They listen. Three more taps, then a voice asks for the door. |

| 0:12.17–0:17.17 | James takes the walkie and tells Kate to stay on the set. |

| 0:17.17–0:20.17 | He opens the outer door. |

| 0:20.17–0:25.17 | Through the window, James radios back and walks out of view. |

| 0:25.17–0:27.67 | Kate waits. |

| 0:27.67–0:31.67 | Kate asks James to come back inside. |

| 0:31.67–0:33.67 | Black. Three taps. |



From the repository root, run the following to assemble the pictures with the saved performances and mix. Running the script without the flag resynthesizes the four lines. The edit uses FFmpeg, ffprobe, Python, NumPy and SciPy.



```powershell

python TakeFive/films/signal-in-the-snow/draft-a/build_cut.py --picture-only

```



[Walkie submission](pickup-job.json) · [Exterior submission](outside-job.json) · [Episode script](../../../../series/signal-in-the-snow/episodes/01-signal-in-the-snow-episode-1/episode.json)



===== TakeFive/films/signal-in-the-snow/draft-a/sequence.json =====

{

"title": "Signal in the Snow — Three Taps",

"fps": 24,

"width": 1024,

"height": 576,

"shots": [

{

"id": "receiver",

"frames": 72,

"source": "radioWarning",

"action": "Three taps interrupt the radio hiss."

},

{

"id": "cross",

"frames": 124,

"source": "proper-james",

"action": "James crosses to Kate at the radio desk."

},

{

"id": "listen",

"frames": 96,

"source": "listen-together",

"action": "Three taps repeat and a faint voice asks to be let in."

},

{

"id": "pickup",

"frames": 120,

"source": "generate",

"action": "Tight continuous live action insert. On the wooden polar station desk from Picture 2, a compact black handheld walkie-talkie with a rubber antenna sits in its charging cradle. One black-gloved hand and orange-red survival sleeve of James from Picture 1 enters, grasps the walkie, lifts it fully out of the cradle and carries it off screen. Hold on the empty cradle. Warm desk lamp, cold window spill. No faces or lettering."

},

{

"id": "latch",

"frames": 72,

"source": "doorLatch",

"action": "James opens the outer door with his free hand.",

"source_in_frame": 46

},

{

"id": "outside",

"frames": 120,

"source": "generate",

"action": "Locked view from inside a polar station window out into windswept snow at blue dusk. Outside the window James from Picture 1 wears his orange-red survival suit and ear-flap hat. Checking the deserted threshold, he raises a black handheld radio to his mouth, reports back, lowers it and walks out of view to screen right. Hold on the empty snow blowing past the window. One man. No other people. Photographic realism."

},

{

"id": "wait",

"frames": 60,

"source": "kateAlone",

"action": "Kate watches the window and waits for his next call."

},

{

"id": "transmit",

"frames": 96,

"source": "warningReturns",

"action": "Kate keys the desk microphone and asks James to come back inside.",

"source_in_frame": 68

},

{

"id": "black",

"frames": 48,

"source": "black",

"action": "Cut to black. Three taps answer."

}

],

"dialogue": [

{

"shot": "listen",

"at": 1.32,

"voice": "stranger",

"text": "Can somebody open the door?",

"radio": true

},

{

"shot": "pickup",

"at": 0.25,

"voice": "james",

"text": "I'll check the outer door. Stay on the set.",

"radio": false

},

{

"shot": "outside",

"at": 2.0,

"voice": "james",

"text": "Kate? There's nobody here.",

"radio": true

},

{

"shot": "transmit",

"at": 0.65,

"voice": "kate",

"text": "James, come back inside.",

"radio": false

}

],

"taps": [

[

"receiver",

0.55

],

[

"listen",

0.12

],

[

"black",

0.3

]

],

"continuity": "Kate stays at the base set. James has the walkie and has passed beyond the window. Episode two opens with Kate going out to look for him."

}



===== TakeFive/films/signal-in-the-snow/opening-frames.json =====

{

"width": 1024, "height": 576,

"shots": {

"kateRecognition": {

"seed": 73511, "references": ["kate", "radioWarning", "station"],

"prompt": "Live-action still from a realistic Antarctic radio-station drama. Single medium close-up of the exact silver-streaked, short-haired older woman in reference one, seated at the wooden radio desk in references two and three. She wears her navy wool jacket, cream sweater and brass ring on a lanyard. Her lined face is fully visible, lips resting together, eyes directed down toward the receiver just outside the lower left edge. Frame her slightly right of center in a three-quarter view looking camera-left. The frosted steel-framed window gives cool blue fill; the desk lamp gives warm side light. The compact vintage black radio, with amber dial, just enters the lower left foreground. Only one person. Cinematic landscape photograph, ordinary proportions, clean frame, no writing over the image."

},

"doorLatch": {

"seed": 73512, "references": ["doorDetail", "jamesChoice"],

"prompt": "Cut to a tightly framed photographic action insert of the same closed blue-grey steel polar-station door as reference one. Fill the entire landscape frame with the worn metal door, its vertical seam and its simple horizontal silver lever handle. A SINGLE black insulated glove and the forearm in an orange-red polar survival sleeve enter from the left. The gloved fingers are poised just above the handle, about to take it. The rest of the man in reference two is completely outside the crop. Close, tactile 50 mm film photography. Cool interior light and the same amber practical highlight glancing along the metal. Sharp handle and knuckles. No faces, no graphics, no titles."

},

"emptyDoorway": {

"seed": 73513, "references": ["doorDetail", "radioWarning"],

"prompt": "Live-action empty doorway at the same polar radio station. Camera inside the blue-grey metal cabin looking squarely out through a fully OPEN human-sized steel exterior door. The dark blue-grey door leaf with its silver lever is swung aside against the RIGHT jamb. The open aperture and threshold, clearly framed by two vertical jambs and lintel, reveal wind-driven powder blowing across a bright empty snowfield fading into white. Bare scuffed linoleum in the near foreground. The cool painted steel and faint amber interior lamp glow are from the reference photographs. This is a wide view of the doorway, with the snow visible all the way to the ground, not a window. Entirely unoccupied on both sides. Still from a grounded, realistic film."

},

"kateAlone": {

"seed": 73514, "references": ["kateRecognition", "station"],

"prompt": "A reverse angle on the SAME seated woman from reference one, her same short silver-streaked hair, navy work jacket, cream sweater and brass pendant in the same polar radio room. Single medium shot from near the radio desk, chest and face in view. Instead of studying the receiver she has just looked toward the unoccupied doorway off frame to her LEFT, anxious but restrained. One seated woman only, lips at rest, no reflection of anyone else. Warm practical desk light on her cheek against an icy blue frosted window, scuffed steel walls and the same wooden desktop. Match her age, face, hair and clothes. Live-action photograph, no text."

},

"warningReturns": {

"seed": 73515, "references": ["kateRecognition", "radioWarning"],

"prompt": "Intimate live-action close-up at the very same polar station. Keep exactly the woman's face, short grey-streaked hair, cream sweater and navy jacket from the first reference. In three-quarter profile facing left, Kate sits beside the old black radio with the glowing amber tuning window from the second reference. The black gooseneck desk microphone is close to her mouth but her mouth, nose and chin remain completely visible. Her hand rests beside the transmit key on the wooden desk. Keep both her face and the familiar microphone in one composition. A warm lamp rim against cold frosted blue glass. She is alone and her lips are gently together. Natural photographic lighting, realistic texture, no captions."

}

}

}



===== TakeFive/films/signal-in-the-snow/opening-takes.json =====

{

"kateRecognition": {

"key": "7ab563200ab34ef047b96fef5727c3c24cd9f877ec8aa8eade47bce41b2f0ac4",

"sha256": "ba65e50e19ae01d9d146725004c866fefdae77029c7ba82e033d6cb70724c8ec",

"references": {

"kate": "74b4822e7d552f9a9ddd70825467a3efc1a3a7bff8a047df8e4bef0c1f41dfa9",

"radioWarning": "0d47c4b37a991e65d7b93cb57360a42acb178cf45080ad0589f1cec46d093eca",

"station": "a6d692c10caad681465183f7d35cdf02915d4cebbcd4e2310622bfc9adfe8008"

}

},

"doorLatch": {

"key": "6c07da4400ab49c6025c4ec379d9d9bcfa92d80038651ee9cf39f48fa623a0a3",

"sha256": "c97c7bab8d1f182eeec7f8675f0ea11eb445a8be57ad34186130d340eafb8461",

"references": {

"doorDetail": "7c427c2972ed1880d16438ef4b1532a665f2caad23c05de2100cf31ac9bdfebe",

"jamesChoice": "8b749729755a7415c64d61e36e4890ad54893403c6372446224a7019fd4fe5fe"

}

},

"emptyDoorway": {

"key": "2ba46231e6280ac7a21afb218ca32025d9e88da544024464be7d012859bfad94",

"sha256": "891632e31e6a5a390267bb55b20eb28c55425344b1332dbea3a4d14f6b4ddff0",

"references": {

"doorDetail": "7c427c2972ed1880d16438ef4b1532a665f2caad23c05de2100cf31ac9bdfebe",

"radioWarning": "0d47c4b37a991e65d7b93cb57360a42acb178cf45080ad0589f1cec46d093eca"

}

},

"kateAlone": {

"key": "ab96792614a2ec34f2885714012714a86697201c2c5321974d862ffb8d3c3d3e",

"sha256": "b57aa2dcf1806a636ed2ebcc59d1c8eed2537e924d760669170e64e3fbc01e0a",

"references": {

"kateRecognition": "ba65e50e19ae01d9d146725004c866fefdae77029c7ba82e033d6cb70724c8ec",

"station": "a6d692c10caad681465183f7d35cdf02915d4cebbcd4e2310622bfc9adfe8008"

}

},

"warningReturns": {

"key": "3d40701a0a4ab9105767970c62ed4848286bbd11c255ef694c2369e95e72094d",

"sha256": "0242ede4384f98af741a5bc073b838613f28eba347798d0169ba03831218150d",

"references": {

"kateRecognition": "ba65e50e19ae01d9d146725004c866fefdae77029c7ba82e033d6cb70724c8ec",

"radioWarning": "0d47c4b37a991e65d7b93cb57360a42acb178cf45080ad0589f1cec46d093eca"

}

}

}



===== TakeFive/films/signal-in-the-snow/render.json =====

{

"format": 1,

"renderer": "Signal in the Snow audio edit",

"width": 1280,

"timing": {

"fps": 24,

"rate": 48000,

"starts": [

0,

120,

240,

360,

480,

600,

744

],

"lengths": [

120,

120,

120,

120,

120,

144,

168

],

"frames": 912

},

"shot_keys": {}

}



===== TakeFive/films/signal-in-the-snow/scene.json =====

{

"schema_version": 1,

"title": "Signal in the Snow",

"brief": "A radio plays Kate's warning before she has spoken it. James opens the station door to help someone outside and disappears. Kate transmits the warning we heard at the start. A complete 38-second warning loop with a choice and a consequence, rather than an episode teaser.",

"style": "Cold blue-white cinematic realism with warm lamp accents, 35mm grain. Restrained natural performances and consistent approved Kate and James designs. No captions or extra people.",

"characters": ["kate", "james"],

"initial_state": {"door": "closed", "james": "inside", "kate": "at radio"},

"shots": [

{"id":"radioWarning","seconds":5,"action":"The radio receives Kate's own urgent warning.","prompt":"Close insert of the station radio on the wooden desk. The receive light glows. No people are visible.","camera":"Locked close insert, no camera movement","visible_cast":[],"offscreen_cast":["kate"],"requires":[],"before":{"door":"closed"},"after":{"warning":"received"},"silence":false,"dialogue":[{"character":"kate","source":"radio","text":"James. Don't open the door.","at_seconds":0.5}],"sound_cues":[{"kind":"static","at_seconds":0}]},

{"id":"kateRecognition","seconds":5,"action":"Kate recognizes her voice coming from the radio.","prompt":"Kate alone beside the radio, her hand still above the controls. Recognition replaces concentration.","camera":"Locked medium close-up of Kate","visible_cast":["kate"],"offscreen_cast":[],"requires":["radioWarning"],"before":{"warning":"received","kate":"at radio"},"after":{"kate":"alarmed at radio"},"silence":false,"dialogue":[{"character":"kate","source":"on_screen","text":"That was my voice.","at_seconds":0.5}]},

{"id":"jamesChoice","seconds":5,"action":"Hearing a desperate knock, James decides someone needs help outside.","prompt":"James alone in the station near the closed door. He hears knocking, looks toward the door, and speaks with concern.","camera":"Locked medium close-up of James facing the door","visible_cast":["james"],"offscreen_cast":[],"requires":[],"before":{"james":"inside","door":"closed"},"after":{"james":"at closed door"},"silence":false,"dialogue":[{"character":"james","source":"on_screen","text":"Someone's out there.","at_seconds":1.2}],"sound_cues":[{"kind":"knock","at_seconds":0.1},{"kind":"knock","at_seconds":0.5},{"kind":"knock","at_seconds":0.9}]},

{"id":"doorLatch","seconds":5,"action":"James's gloved hand opens the door latch.","prompt":"Close insert of James's orange survival sleeve and gloved hand moving the simple metal latch. One deliberate action, no face or extra hands.","camera":"Locked close insert of latch","visible_cast":["james"],"offscreen_cast":[],"requires":["jamesChoice"],"before":{"james":"at closed door","door":"closed"},"after":{"door":"open","james":"at threshold"},"silence":true,"dialogue":[]},

{"id":"emptyDoorway","seconds":5,"action":"A hard cut reveals the open doorway with James gone.","prompt":"Empty open station doorway filled with windblown snow. No person or silhouette inside or outside. The disappearance occurs across the edit, never as a morph.","camera":"Locked medium shot facing the empty doorway","visible_cast":[],"offscreen_cast":[],"requires":["doorLatch"],"before":{"door":"open","james":"at threshold"},"after":{"james":"gone"},"silence":true,"dialogue":[]},

{"id":"kateAlone","seconds":6,"action":"Kate looks toward the empty doorway and calls James.","prompt":"Kate alone at the radio desk, looking toward the doorway outside this frame. Hold her realization. No man in the background.","camera":"Locked medium close-up of Kate","visible_cast":["kate"],"offscreen_cast":[],"requires":["emptyDoorway","kateRecognition"],"before":{"james":"gone","kate":"alarmed at radio"},"after":{"kate":"alone at radio"},"silence":false,"dialogue":[{"character":"kate","source":"on_screen","text":"James?","at_seconds":1}]},

{"id":"warningReturns","seconds":7,"action":"Kate presses transmit and speaks the opening warning.","prompt":"Kate alone with the radio microphone, speaking the warning in the same voice heard at the opening. Hold the transmit light as her sentence ends. End on matching radio static.","camera":"Locked close-up of Kate and radio microphone","visible_cast":["kate"],"offscreen_cast":[],"requires":["kateAlone"],"before":{"kate":"alone at radio"},"after":{"warning":"transmitted"},"silence":false,"dialogue":[{"character":"kate","source":"on_screen","text":"James. Don't open the door.","at_seconds":3.5}],"sound_cues":[{"kind":"static","at_seconds":6.7}]}

]

}



===== TakeFive/films/signal-in-the-snow/sound-edit.json =====

{

"seed": 240711,

"latch_seconds": 17.1,

"wind_envelope": [[0,0],[17.2,0],[18.3,0.012],[20.1,0.054],[22.8,0.06],[24.6,0.045],[25.5,0.02],[29.5,0.013],[32.0,0.007],[37.4,0.004],[38,0]]

}



===== TakeFive/films/signal-in-the-snow/sound.py =====

"""Mix the latch and the wind through the open polar-station door into the timed production sound."""

import json

import os

from pathlib import Path

from tempfile import NamedTemporaryFile

import wave

import numpy as np

from scipy.signal import butter, sosfilt



HERE = Path(__file__).resolve().parent





def mix():

edit = json.loads((HERE/"sound-edit.json").read_text(encoding="utf-8"))

with wave.open(str(HERE/"production-sound.wav"),"rb") as source:

rate = source.getframerate()

if (source.getnchannels(),source.getsampwidth(),rate) != (2,2,48000):

raise ValueError("Expected 48 kHz stereo production sound.")

base = np.frombuffer(source.readframes(source.getnframes()),dtype="<i2").reshape(-1,2)

time = np.arange(len(base))/rate

rng = np.random.default_rng(edit["seed"])

def wind_layer(lo, hi):

band = butter(2,[lo,hi],fs=rate,btype="bandpass",output="sos")

noise = sosfilt(band,rng.standard_normal(len(base)))

return noise/max(noise.std(),1e-9)

body = .72*wind_layer(65,420) + .21*wind_layer(410,1700)

air = np.column_stack([body+.21*wind_layer(300,2600) for _ in range(2)])

times, volumes = zip(*edit["wind_envelope"])

envelope = np.interp(time,times,volumes)

gusts = .81 + .17*np.sin(time*1.38) + .12*np.sin(time*2.67+.6)

effects = air*(envelope*gusts)[:,None]

at = round(edit["latch_seconds"]*rate)

u = np.arange(round(.28*rate))/rate

click = (.065*np.sin(2*np.pi*136*u)*np.exp(-u*48)

+ .045*np.sin(2*np.pi*1470*u)*np.exp(-u*33)

+ .055*rng.standard_normal(len(u))*np.exp(-u*100))

effects[at:at+len(u)] += click[:,None]*[.9,1.]

pcm = np.rint(base.astype(np.float64)+32767*effects)

if np.max(np.abs(pcm)) > 32767:

raise ValueError("The new sound cues clip the mix.")

with NamedTemporaryFile(dir=HERE,suffix=".wav",delete=False) as handle:

staged=Path(handle.name)

try:

with wave.open(str(staged),"wb") as output:

output.setparams((2,2,rate,0,"NONE",""))

output.writeframes(pcm.astype("<i2").tobytes())

os.replace(staged,HERE/"mix.wav")

finally:

staged.unlink(missing_ok=True)





if __name__ == "__main__":

mix()



===== TakeFive/films/signal-in-the-snow/sources.json =====

{

"script": "examples\\signalInTheSnow.json",

"script_sha256": "20593747b383970a6c45ac184473123ec1c2d9e17b4a7a0127bc682dd44cfcab",

"sound_source": "film-projects\\film-14ce7ba2-c038-5358-93e9-24fb786d0a27\\commands\\prepareEstablishedStyleV2\\attempt-1",

"shots": {

"radioWarning": {

"mix_part_sha256": "9efab47512d74da70ba9d802cd251a74566248b36233e6a46d585591c9848247",

"camera_wav_sha256": "c5f5b94f6900524f13910b578b94b488e506b21cfc58b718fc648d468ac1e51a"

},

"kateRecognition": {

"mix_part_sha256": "5a07e241f281ce8a4ab663d54b2b65ad65abcb3d37df6441e86b1838a225ef2f",

"camera_wav_sha256": "296e865f6efb2fd1747a601709d9db0b90573651d1c4a9391dd8d8e0b0797e22"

},

"jamesChoice": {

"mix_part_sha256": "471b582a85158cff7db2df6079e589584116bb673da5fb9124a0cc556543b8c7",

"camera_wav_sha256": "a86fd227af9eacda5a025712ee577f6d25bf36230d8c161f48688b5c56d6b15b"

},

"doorLatch": {

"mix_part_sha256": "9ccc9e5387f6b3dc219123a250cef2daf3301de356c8d62f1e6262391a4ba4b5",

"camera_wav_sha256": "c5f5b94f6900524f13910b578b94b488e506b21cfc58b718fc648d468ac1e51a"

},

"emptyDoorway": {

"mix_part_sha256": "572a05e29b40707a36d3578518cfb7fce6c4c3dd42f29807f3ef8db75e5fa03b",

"camera_wav_sha256": "c5f5b94f6900524f13910b578b94b488e506b21cfc58b718fc648d468ac1e51a"

},

"kateAlone": {

"mix_part_sha256": "a7228a0a695de72db323ba24f7e6fb9da66ba6807f0f2dcb4ca238093a564057",

"camera_wav_sha256": "938710ddd1e8fe664b500717e0bae1eb123ca7372bb4f2cc6519aeb2f62e1b9d"

},

"warningReturns": {

"mix_part_sha256": "c3a7bc6ac9a933d8fd399229dec284796a737abafbfb3460b94f9a00bafab32d",

"camera_wav_sha256": "d6ec04891ada049a2aa041f356441ed816ad79219e2d3c05a77f6c7b4b6f08c7"

}

},

"mix_sha256": "5cdaca9fad103a07525177bca189f4078d6abc8df5871352be406a15f5283ef9",

"photos": {

"kate.png": {

"source": "series\\characters\\kate\\portrait.png",

"sha256": "74b4822e7d552f9a9ddd70825467a3efc1a3a7bff8a047df8e4bef0c1f41dfa9"

},

"james.png": {

"source": "series\\characters\\james\\portrait.png",

"sha256": "c86d1df930e69fbf56a301e86b0219480504d2fdb02afa67261138e92fb9270d"

},

"radioWarning.png": {

"source": "film-projects\\gpuLaunch\\signal-20261117\\radioWarning-candidate-1.png",

"sha256": "0d47c4b37a991e65d7b93cb57360a42acb178cf45080ad0589f1cec46d093eca"

},

"jamesChoice.png": {

"source": "film-projects\\gpuLaunch\\signal-20261117\\jamesChoice-candidate-2.png",

"sha256": "8b749729755a7415c64d61e36e4890ad54893403c6372446224a7019fd4fe5fe"

}

},

"station_reference": {

"clip": "V11b-no-blockout_FINAL-audio.mp4",

"frame": 0,

"photo_sha256": "a6d692c10caad681465183f7d35cdf02915d4cebbcd4e2310622bfc9adfe8008"

},

"dialogue": {

"radioWarning": {

"character": "kate",

"text": "James. Don't open the door.",

"source": "radio",

"start": 0.5,

"seconds": 2.5014166666666666,

"file": "voices/warning.wav",

"sha256": "372fae2f65f24094a988522695de8287c62313ddd8ce99e0c4755d790730e506"

},

"kateRecognition": {

"character": "kate",

"text": "That was my voice.",

"source": "on_screen",

"start": 0.5,

"seconds": 1.5003333333333333,

"file": "voices/kateRecognition.wav",

"sha256": "4822af1ac8db1257fa50fe020aec521990ae2c48b23153b0c9eddd6ea2c7eb84"

},

"jamesChoice": {

"character": "james",

"text": "Someone's out there.",

"source": "on_screen",

"start": 1.2,

"seconds": 1.2913541666666666,

"file": "voices/jamesChoice.wav",

"sha256": "304e9e3c1dc9e597365c2e8ab8e977ee00fdca95ec915c1260aa83364ecd7b8c"

},

"kateAlone": {

"character": "kate",

"text": "James?",

"source": "on_screen",

"start": 1.0,

"seconds": 1.0127083333333333,

"file": "voices/kateAlone.wav",

"sha256": "0fc57816445199e440a808806673bf2920b1164139e72e4869227e6d933c8821"

},

"warningReturns": {

"character": "kate",

"text": "James. Don't open the door.",

"source": "on_screen",

"start": 3.5,

"seconds": 2.5014166666666666,

"file": "voices/warning.wav",

"sha256": "372fae2f65f24094a988522695de8287c62313ddd8ce99e0c4755d790730e506"

}

},

"doorDetail": {

"source": "looks/jamesChoice.png",

"crop_ltrb": [

0.59,

0.09,

0.986,

0.96

]

}

}



===== TakeFive/Generate-H3.cmd =====

@echo off

setlocal

cd /d "%~dp0"

set "shot=%~1"

if not defined shot set "shot=all"

"%~dp0runtime\inference-env\Scripts\python.exe" -B generation\h3.py render --shot "%shot%"

exit /b %ERRORLEVEL%



===== TakeFive/Generate-Realistic.cmd =====

@echo off

setlocal

cd /d "%~dp0"

set "shot=%~1"

if not defined shot set "shot=manager"

"%~dp0runtime\inference-env\Scripts\python.exe" -B generation\realistic.py render --shot "%shot%"

set "result=%ERRORLEVEL%"

pause

exit /b %result%



===== TakeFive/Generate-Snow.cmd =====

@echo off

setlocal

cd /d "%~dp0"

set "shot=%~1"

if not defined shot set "shot=all"

"%~dp0runtime\inference-env\Scripts\python.exe" -B generation\h3.py render --shot "%shot%" --bundle films\signal-in-the-snow --looks films\signal-in-the-snow\looks --direction generation\h3-snow.json --out output\signal-in-the-snow

exit /b %ERRORLEVEL%



===== TakeFive/generation/engine-requirements.txt =====

aiohappyeyeballs==2.7.1

aiohttp==3.14.5

aiosignal==1.4.0

alembic==1.20.1

annotated-doc==0.0.6

annotated-types==0.8.0

anyio==4.16.0

attrs==26.1.0

av==19.0.0

blake3==1.0.11

certifi==2026.10.23

charset-normalizer==3.5.2

click==8.5.1

colorama==0.4.6

comfy-aimdo==0.5.5

comfy-angle==0.1.1

comfy-kitchen==0.2.36

comfyui-embedded-docs==0.5.13

comfyui-frontend-package==1.53.10

comfyui-workflow-templates==0.11.74

comfyui-workflow-templates-core==0.3.365

comfyui-workflow-templates-json==0.1.100

comfyui-workflow-templates-media-api==0.3.84

comfyui-workflow-templates-media-assets-01==0.1.48

comfyui-workflow-templates-media-assets-02==0.1.8

comfyui-workflow-templates-media-image==0.3.160

comfyui-workflow-templates-media-other==0.3.229

comfyui-workflow-templates-media-video==0.3.101

einops==0.8.2

filelock==4.2.12

frozenlist==1.8.0

fsspec==2026.9.0

h11==0.16.0

hf-xet==1.8.0

httpcore==1.0.9

httpx==0.28.1

huggingface-hub==1.33.0

idna==3.20

jinja2==3.1.6

kornia==0.9.2

kornia-rs==0.2.0

mako==1.4.3

markdown-it-py==4.3.0

markupsafe==3.0.4

mdurl==0.1.2

mpmath==1.3.0

multidict==7.2.1

networkx==3.7

numpy==2.5.2

packaging==26.3

pillow==12.3.0

propcache==0.5.4

psutil==7.2.2

pydantic==2.14.3

pydantic-core==2.50.4

pydantic-settings==2.16.3

pygments==2.21.0

pyopengl==3.1.10

python-dotenv==1.2.4

pyyaml==6.0.3

regex==2026.11.15

requests==2.34.2

rich==15.0.0

safetensors==0.8.0

scipy==1.18.1

sentencepiece==0.2.3

setuptools==81.0.0

shellingham==1.5.4

simpleeval==1.0.8

spandrel==0.4.2

sqlalchemy==2.1.9

sympy==1.14.0

tokenizers==0.23.2

torch @ https://download-r2.pytorch.org/whl/cu130/torch-2.11.0%2Bcu130-cp313-cp313-win_amd64.whl

torchaudio @ https://download-r2.pytorch.org/whl/cu130/torchaudio-2.11.0%2Bcu130-cp313-cp313-win_amd64.whl

torchsde==0.2.6

torchvision @ https://download-r2.pytorch.org/whl/cu130/torchvision-0.26.0%2Bcu130-cp313-cp313-win_amd64.whl

tqdm==4.70.1

trampoline==0.1.2

transformers==5.18.0

typer==0.29.1

typing-extensions==4.16.0

typing-inspection==0.4.5

urllib3==2.8.0

yarl==1.25.1



===== TakeFive/generation/h3-office.framing.json =====

{

"manager": {

"for_take": "d2cf3c46d7207a20f111aa5659de6e60b72a1cf7d0ac641da0fb8caf2c1e3e97",

"crop": [0, 0.155, 0.76, 0.76],

"reaction_lead": {

"source_frame": 98,

"resume_frame": 34,

"blend_frames": 3

}

}

}



===== TakeFive/generation/h3-office.json =====

{

"camera_width": 1280,

"camera_height": 704,

"steps": 4,

"sparsity": 0.75,

"bridge_alpha": 0.15,

"shift_video": 6.0,

"shift_audio": 3.0,

"cast_crops": {

"employee": [0.22, 0.00, 0.57, 1.00],

"manager": [0.28, 0.05, 0.40, 0.95]

},

"shots": {

"arrival": {

"seed": 5002,

"cast": ["employee", "manager"],

"prompt": "A single live-action wide shot inside a small depot dispatch office in soft daylight. The open blue street door is at frame left. Eli, the man in <Picture 1>, wears a rust work jacket, cream shirt and dark trousers. He is already stepping through the doorway. He walks steadily from left to right across the worn floor toward Mara's desk. The door swings shut behind him. Mara, the woman in <Picture 2>, wears glasses and a teal blouse. She remains seated behind the wooden desk at frame right, looking up from her paperwork as he approaches. The camera gently follows his movement to the right, retaining the view of the desk and both actors. He comes to a natural stop on the left side of her desk and looks at her. Two people, natural footfalls, quiet mouths."

},

"employee": {

"seed": 5013,

"cast": ["employee"],

"photo_frames": [0, 51],

"prompt": "Locked tripod shot. A solo photographic head-and-shoulders portrait of Eli from <Picture 1> in his rust jacket and cream shirt. His face stays centered against the same empty softly blurred blue glass door. His gaze is just to camera right. For the first two and a quarter seconds his lips rest gently together as he listens and blinks. When the recorded voice starts, he speaks in time with it: \"{line}\" His expression is understated, the words land naturally and his eyes stay on the same point. The composition holds just his face and the empty background through the entire take."

},

"manager": {

"seed": 5014,

"cast": ["manager"],

"opening_crop": [0.025, 0.065, 0.68, 0.68],

"photo_frames": [0, 16, 33],

"prompt": "A locked photographic close-up. Mara from <Picture 1>, a Black woman with natural hair, glasses and a teal blouse, sits at her desk. She watches a point just left of the lens. At the beginning she is quietly waiting, eyes attentive, lips gently touching for a full second and a half. When her recorded voice begins she says, \"{line}\" She shapes the two phrases with her lips in time with the recording. She finishes in the first half of the shot; in the second half she is silent, gives a subtle nod and settles. Only Mara is in the frame. The blinds, the teal wall and the camera stay in place."

},

"departure": {

"seed": 5005,

"cast": ["employee", "manager"],

"prompt": "A single live-action wide shot in the same daylight dispatch office. Eli from <Picture 1> stands beside the left end of the desk, facing Mara from <Picture 2>, who sits to the right behind it. His jacket is rust, her blouse teal. Eli finishes listening, turns his back to Mara and walks left across the floor toward the blue glass-paneled door on the far left. He reaches the handle, opens the door, and steps through into daylight. Mara stays seated behind the desk and follows him with her eyes. The camera holds the wide view of both people and the door; their movement tells the story. Both remain silent."

},

"street": {

"seed": 5006,

"cast": ["employee"],

"prompt": "A single live-action exterior shot in soft daylight outside the dispatch depot. The same man as <Picture 1>, in a rust jacket and dark trousers, is already walking left at an ordinary steady pace along the pavement as the shot begins. The open blue office door is behind him on the right. He continues away from the door toward the far left down the block, gradually getting smaller. The camera watches from a fixed position. Natural alternating strides and arm swing continue through the end of the shot. The storefront and pavement remain stationary, the street is otherwise empty and quiet."

}

}

}



===== TakeFive/generation/h3-snow.json =====

{

"camera_width": 1280, "camera_height": 704,

"steps": 4, "sparsity": 0.75, "bridge_alpha": 0.15, "shift_video": 6.0, "shift_audio": 3.0,

"cast_crops": {"kate":[0.08,0.13,0.84,0.67],"james":[0.08,0.05,0.84,0.73]},

"shots": {

"radioWarning": {

"cast":[], "seed":74011,

"prompt":"Opening shot, one continuous live-action insert of the vintage radio on a worn wood table in a polar station. Match the radio, gooseneck microphone, desk lamp, and frosted window from <Picture 1>. An amber receive light wakes and softly pulses as a distant transmission breaks the static. A slow small camera push draws the eye to the tuning dial. Across the window, pale wind-blown snow moves in the dark. The radio stays put. Empty room, no people or hands. No lettering over the picture."

},

"kateRecognition": {

"cast":["kate"], "seed":74012, "photo_frames":[0,8],

"prompt":"A continuous live-action single of Kate from <Picture 1>, at the wooden radio desk in the same navy jacket and cream sweater. She is still and looking down at the receiver, her lips together. Half a second in, she looks up slightly in startled recognition and says with the supplied voice: \"{line}\". After the short line her lips meet. The rest of the shot is a quiet reaction. Her eyes move toward the door off to the left. Keep the camera and the face's position steady in the frosted window light. Alone, restrained, no subtitles."

},

"jamesChoice": {

"cast":["james"], "seed":74013, "photo_frames":[0,24],

"prompt":"A continuous locked single of James, the sole man from <Picture 1>, wearing his burnt-orange survival jacket and black thermal collar in the blue steel station. Beside the closed door he hears three knocks. His eyes turn toward the latch. His mouth is gently closed until his recorded voice begins just over one second in. He says \"{line}\" in time with the audio. He closes his mouth and makes a small resolved turn toward the door. Keep his face readable and the door closed through the cut. Natural low-key light, clean cinematographic frame."

},

"doorLatch": {

"cast":[], "seed":74014,

"prompt":"One tightly framed live-action insert of the exact silver door lever and single black glove in <Picture 1>. Continuing James's decision, the hand in an orange survival sleeve firmly grasps the lever, pushes it DOWN, then pulls. The steel door moves as a single solid object. Its seam widens to a sliver of bright snow outside; cold daylight spills across the glove. The lever and its mounting remain attached to the door. One deliberate unbroken gesture, stable close camera, no face in frame. End with the door moving open."

},

"emptyDoorway": {

"cast":[], "seed":74015,

"prompt":"Hard cut to the already open station doorway from <Picture 1>. An empty threshold. For the entire shot the open door and iron jamb stay still and visible, blowing snow races sideways across the opening and powder swirls just past the threshold. The white snowfield beyond is empty. Nobody enters, no figure anywhere in the snow. The movement comes from the gusts, not the camera. One continuous photographic shot in the cold blue daylight."

},

"kateAlone": {

"cast":["kate"], "seed":74016, "photo_frames":[0,20],

"opening_crop":[0.32,0.055,0.68,0.68],

"prompt":"The same Kate from <Picture 1> sits alone inside the polar radio room. She is looking past the camera toward the empty doorway, eyes searching. A second of listening with quiet lips. She calls once, in the supplied voice: \"{line}\". Her mouth closes. For the remaining seconds she listens for a reply that never comes; her eyes lower slowly toward the radio. Her shoulders settle. Keep the room, her face and camera position steady. One continuous, uncaptioned, understated live-action performance."

},

"warningReturns": {

"cast":["kate"], "seed":74017, "photo_frames":[0,77],

"prompt":"One continuous close-up. Kate from <Picture 1> is alone in the same cold steel radio room. The same black radio microphone is in front of her, below her lips. For the first three and a half seconds she listens in silence, lips together, hand touching the transmit control. A small indicator glows. She leans slightly toward the microphone and delivers only the recorded warning: \"{line}\" Her lips articulate the two short phrases with the audio. She stops, releases the control and holds in the silence. Keep Kate, the microphone, and radio in the same composition. No text or cutaways."

}

}

}



===== TakeFive/generation/machine.json =====

{

"comfy_directory": "runtime/comfyui",

"python": "runtime/inference-env/Scripts/python.exe",

"tested_comfy_version": "0.38.0",

"tested_comfy_commit": "65787d668397d230bf5839d69a0a7239e2dad378"

}



===== TakeFive/generation/models.json =====

[

{

"folder": "checkpoints",

"repo": "Lightricks/LTX-2.3-fp8",

"revision": "91eda216f820e5ecb3d17dc9fe3b7cdaf56b587d",

"path": "ltx-2.3-22b-distilled-fp8.safetensors",

"bytes": 29531884062,

"sha256": "d9646b6f2d5c42d337b23671634c43bfeece6989644f51b4a3aa088465ccd3b2"

},

{

"folder": "text_encoders",

"repo": "Comfy-Org/ltx-2",

"revision": "ccde4ba417d7900669fd56dd292a883cee11ff37",

"path": "split_files/text_encoders/gemma_3_12B_it_fp8_scaled.safetensors",

"bytes": 13205434827,

"sha256": "60216ce97c01c3a8753c2dfd0a89fc76e16fbe446d1a32ef8f1b528ac8bae466"

},

{

"folder": "loras",

"repo": "Lightricks/LTX-2.3-22b-IC-LoRA-Union-Control",

"revision": "20a580c8606c06a0988d40375a61309e0fe5893d",

"path": "ltx-2.3-22b-ic-lora-union-control-ref0.5.safetensors",

"bytes": 654465352,

"sha256": "a1b888a87f661d27f08b394ae559e8e1050be33900bcc36a5cdf659e48f88d18"

},

{

"folder": "diffusion_models",

"repo": "black-forest-labs/FLUX.2-klein-4b-fp8",

"revision": "5b4408e59397a4a37ccb46afe426d8ed86379441",

"path": "flux-2-klein-4b-fp8.safetensors",

"bytes": 4070624520,

"sha256": "97ed34fe0567e436200f2faee3939b88f2b5d99f8af2a4dc16532c4245c0ccb6"

},

{

"folder": "text_encoders",

"repo": "Comfy-Org/Flux-2-Klein-4B",

"revision": "5b3abca5c0dc1ecd4eaf3340868d09063fc1c965",

"path": "split_files/text_encoders/qwen_3_4b.safetensors",

"bytes": 8044982048,

"sha256": "6c671498573ac2f7a5501502ccce8d2b08ea6ca2f661c458e708f36b36edfc5a"

},

{

"folder": "vae",

"repo": "Comfy-Org/Flux-2-Klein-4B",

"revision": "5b3abca5c0dc1ecd4eaf3340868d09063fc1c965",

"path": "split_files/vae/flux2-vae.safetensors",

"bytes": 336211292,

"sha256": "868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3"

}

]



===== TakeFive/generation/office.framing.json =====

{

"manager": [0.025, 0.065, 0.68, 0.68],

"employee": {

"for_take": "66fa097f960f62586701624bee41160cc3794b116fccc6a28287fa7da7411a3c",

"moving_region": [

[0.630, 0.104], [0.581, 0.063], [0.512, 0.054], [0.443, 0.073],

[0.410, 0.111], [0.394, 0.108], [0.399, 0.127], [0.381, 0.158],

[0.358, 0.250], [0.368, 0.372], [0.355, 0.438], [0.367, 0.527],

[0.358, 0.581], [0.379, 0.626], [0.349, 0.713], [0.234, 0.849],

[0.208, 0.901], [0.185, 0.923], [0.166, 1.000], [0.810, 1.000],

[0.737, 0.837], [0.700, 0.790], [0.620, 0.732], [0.605, 0.704],

[0.646, 0.647], [0.647, 0.579], [0.663, 0.525], [0.662, 0.483],

[0.672, 0.435], [0.674, 0.310], [0.645, 0.212], [0.644, 0.141]

]

}

}



===== TakeFive/generation/office.json =====

{

"camera_width": 1024,

"camera_height": 576,

"look_width": 768,

"seed": 7624,

"steps": 8,

"guide_strength": 0.65,

"style": "A naturalistic live-action film in a working freight depot. Real adult human anatomy, natural skin texture, worn painted walls, practical daylight and restrained color. Observational eye-level cinematography.",

"employee": "A man in his early thirties, medium-light skin, short side-parted dark brown hair, clean-shaven, work jacket over a cream collared shirt.",

"manager": "A Black woman in her forties with short dark natural hair, round brass wire glasses and small gold earrings, wearing a collared work shirt.",

"setting": "A modest freight dispatch office with a wooden counter, teal wainscoting, a window with horizontal blinds and a painted street door with brass hardware. Outside is its adjoining warehouse sidewalk.",

"reference_crops": {

"employee": [0.37, 0.08, 0.34, 0.53],

"manager": [0.39, 0.09, 0.27, 0.47],

"arrival": [0.35, 0.05, 0.27, 0.22]

},

"opening_frames": {

"employee": {

"references": [],

"description": "Tight eye-level head-and-shoulders portrait, cropped at the upper chest. A single real human man in a rust jacket over a cream shirt, standing still in three-quarter profile looking toward screen RIGHT at his manager. His head fills the central half of the frame and his shoulders reach the bottom corners. His face is calm and his lips are together. The blue glass-panel door immediately behind him is softly out of focus. This is the employee's dialogue close-up."

},

"arrival": {

"source_start_frame": 30,

"references": ["employee", "manager"],

"description": "A single live-action photograph, a wide establishing shot from across the dispatch office. Exactly two people. At far left, one man in a rust work jacket and dark trousers is stepping in through an open blue street door, walking toward screen right, his full figure small in the frame. At far right one Black woman in a teal work shirt and round glasses sits behind her small wooden desk, watching him. A broad stretch of empty floor separates them. The door is on the LEFT wall. The desk, window blinds and seated woman occupy the RIGHT side."

},

"departure": {

"references": ["employee", "manager", "arrival"],

"description": "A wide full-body two-shot from across the same office. Exactly two people, separated by open floor. One man in a rust work jacket stands in profile at center-left, two paces from the closed blue street door on the far LEFT wall. One Black woman with a teal shirt and round glasses stays seated behind her wooden desk on the far RIGHT, beneath a window with blinds. Each person has their own distinct position. The camera sees the floor, shoes, desk and walls."

},

"street": {

"references": ["employee"],

"description": "An exterior street-level movie still of one pedestrian walking along a warehouse sidewalk. The only person is the dark-haired man in a rust work jacket, cream shirt and charcoal trousers, in left-facing profile, head to toe, already mid-stride toward the LEFT edge. Behind him on the RIGHT is the same blue glass-panel depot door with brass hardware in a cream and dark teal industrial facade. The building exterior and pavement fill the entire picture."

}

},

"shots": {

"arrival": "A wide view inside the dispatch office. The employee walks through the street door and approaches the seated manager at her desk. Both are silent.",

"employee": "Locked-off head-and-shoulders close-up. The same employee is already standing still, three-quarter profile looking just to screen right toward his manager. The camera and the size of his face stay fixed. He asks his question in a conversational voice with small natural head and jaw movements.",

"manager": "Medium close-up of the seated manager facing the employee off camera. She initially listens with her lips closed. She then gives her short answer, and settles back into attentive silence.",

"departure": "A wide view of the same office. The employee turns and walks through the street door. The manager remains seated behind her desk. Both are silent.",

"street": "From outside the same depot door, the employee is already walking away along the sidewalk. His stride continues smoothly past the door. His back gradually faces the camera."

}

}



===== TakeFive/Make-Episode.cmd =====

@echo off

setlocal

"%~dp0runtime\inference-env\Scripts\python.exe" -B -u "%~dp0generation\make_film.py" --episode-files %*

exit /b %ERRORLEVEL%



===== TakeFive/Make-Film.cmd =====

@echo off

setlocal

"%~dp0runtime\inference-env\Scripts\python.exe" -B "%~dp0generation\make_film.py" %*

set "result=%ERRORLEVEL%"

if "%~1"=="" pause

exit /b %result%



===== TakeFive/Make-OpenRouter-Shot.cmd =====

@echo off

setlocal

if not defined TAKEFIVE_RUNTIME set "TAKEFIVE_RUNTIME=%~dp0runtime"

if not exist "%TAKEFIVE_RUNTIME%\inference-env\Scripts\python.exe" if exist "F:\TakeFive\runtime\inference-env\Scripts\python.exe" set "TAKEFIVE_RUNTIME=F:\TakeFive\runtime"

"%TAKEFIVE_RUNTIME%\inference-env\Scripts\python.exe" -B -u "%~dp0steering\openrouter_shot.py" %*

exit /b %ERRORLEVEL%



===== TakeFive/Make-Steering-Video.cmd =====

@echo off

setlocal

if not defined TAKEFIVE_RUNTIME set "TAKEFIVE_RUNTIME=%~dp0runtime"

if not exist "%TAKEFIVE_RUNTIME%\inference-env\Scripts\python.exe" if exist "F:\TakeFive\runtime\inference-env\Scripts\python.exe" set "TAKEFIVE_RUNTIME=F:\TakeFive\runtime"

if "%~1"=="" (

"%TAKEFIVE_RUNTIME%\inference-env\Scripts\python.exe" -B -u "%~dp0steering\film.py" "%~dp0examples\dispatch.txt"

) else (

"%TAKEFIVE_RUNTIME%\inference-env\Scripts\python.exe" -B -u "%~dp0steering\film.py" %*

)

exit /b %ERRORLEVEL%

You stopped this response
===== TakeFive/README.md =====

# TakeFive



## Produce a vertical series



**From Explorer** — Drop numbered text files onto [Make-Episode.cmd](Make-Episode.cmd). Choose **1** for a quick movie, **2** for the voiced Blender cut or **3** for full production. Press **W** to watch the result or **E** to open the project. The [writing guide](WRITING.md) includes a copyable prompt and examples of prop IDs.



**From PowerShell** — The same launcher takes scripts in any order. It uses the folder name as the show name, saves actors under names such as `spare-key-june` and writes phone copies to `Watch\spare-key`.



~~~powershell

.\Make-Episode.cmd .\examples\spare-key\01.txt .\examples\spare-key\02.txt --preview

.\Make-Episode.cmd .\examples\spare-key\03.txt .\examples\spare-key\04.txt --score

~~~



### Direct a conversation



Use a blank line for each dramatic beat. Declare the cast and location, then describe who is present and what changes. Leave camera choices open wherever the director should decide. An explicit Camera line locks the shot type. Write `End frame: free` to let the action finish naturally. For a cut at a particular word write `Eli: You held [cut] my hand.` as the last line before a listener or insert. Keep a space on each side of the marker. TakeFive estimates the word boundary by comparing two short local scratch readings with the intact performance. Only the uninterrupted recording goes into the film. Check the rehearsal, especially for replacement voices or unusual pronunciation. A Hold sets a minimum duration and may introduce a pause before the marked line. Mark the final line `(bridge)` to finish it over a silent listener. The production mix continues while the listener's lip-sync track stays silent.



Run from TakeFive in PowerShell. The hotel example replays saved DeepSeek choices without an API key. The second example uses local rules. Remove `--through guides` for a finished episode, or use `--through frames` to check the photographic staging first.



~~~powershell

.\Make-Film.cmd examples/spare-key/01-directed.txt --series spare-key-directed --episode 1 --seed 4101 --lip-sync native --scene-director --reuse-direction examples/spare-key/01-direction.json --through guides

.\Make-Film.cmd examples/01-last-train.txt --series last-train --episode 1 --seed 1812 --lip-sync native --scene-director --preview

~~~



For fresh paid direction replace `--reuse-direction` and its filename with `--director-model deepseek/deepseek-v4-flash-0731 --director-key-file "$HOME\Desktop\second\openrouter.txt" --director-budget 1`. This sends scene text, dialogue, wardrobe, set descriptions and allowed choices. Images, recordings and video stay local. The USD limit includes prior directing receipts under work/camera-notes. A request with uncertain billing keeps its reservation. Check provider usage before reconciling it. The planner allows one correction per run. There is no automatic provider switch.



Read `direction.md` in the output folder for the reason behind each cut. To tweak a decision, save a separate copy of director.json, edit scene_direction.decisions and pass that copy to `--reuse-direction`. For example, try angled instead of shoulder on one dialogue shot. After editing a script, add `--reuse-unchanged` alongside `--scene-director --reuse-direction` to keep matching beats and replan affected shots locally. This checks adjacent dialogue, actor positions, wardrobe and prop state. Review the list in direction.md. A changed shot ID or a new actor can invalidate multiple decisions. For older plans without dependency hashes, replay the original screenplay once and use its new director.json. Or omit all model and reuse options for local rules. Keep the same command options across preview and production to reuse decisions. Use `--speech-handles shot004` only for timing experiments. It aims for at least 10 frames of lead and 8 frames of release inside H3 and keeps the original cut length.



To try one local H3 LoRA on a sample, append `--sample shot004 --sample-lora "$HOME\Downloads\MMH3-RealismSlider-V1.safetensors"`. TakeFive stages a hash-named copy in the local model library at strength 0.6. This sample cannot publish over your finished episode. Keep the script, adapter file, direction, voices, seed and resolution fixed when repeating the comparison. Remove both flags for the production cut.



### Keep one room across cuts



Write one location and describe two different walls. Give each actor a fixed side of the counter. Put everyone visible in the wide shot in one paragraph. Start a new paragraph for each reverse. See [the front desk script](examples/spare-key/01-front-desk.txt).



~~~text

View June: Wall only. Brass key rack between amber lamps on the teal wall.

View Eli: Wall only. Blue glass entrance doors across the marble floor.

Camera: wide, tracking two-shot

Eli walks to the front desk. June stands behind the desk and smiles.

End frame: Eli stops with his hands resting on the counter. June smiles across it.

~~~



An optional `End frame:` in any shot enables Blender start and end references for the episode. Other shots use their scripted action. Describe what should be visible at the cut in plain language. TakeFive combines the opening photograph with the last Blender pose. For a sliding prop, the final layout comes first so the prop can leave the original grip. Check the two images under `looks` before spending time on video. Use `--bookends` to enable the same workflow without adding script lines.



~~~powershell

$film = '.\examples\spare-key\01-front-desk.txt'

.\Make-Film.cmd $film --series spare-key-desk --seed 4101 --bookends --through frames

.\Make-Film.cmd $film --series spare-key-desk --seed 4101 --bookends

~~~



For optional paid direction, replace `--bookends` with `--director-model deepseek/deepseek-v4-flash-0731` or `--director-model qwen/qwen3.8-flash`. Set `OPENROUTER_API_KEY` or pass `--director-key-file` with a local key file. Only scene descriptions, names, actions, camera and view notes go to OpenRouter. The model chooses lenses and final poses. Scripted endings take priority. TakeFive caches identical requests in `work/camera-notes`. Reuse the same options when moving from frames to film.



If a shot snaps to a different pose mid-action, try `End frame: free` on that shot. H3 keeps the opening image and any motion guide. The next shot gets its own opening because there is no ending photograph to carry over.



For a revision with the same shot order, framing types, places and visible cast, replace the OpenRouter options with `--reuse-direction path/to/director.json` from the earlier output. This keeps lens choices and pose suggestions offline. Update `End frame:` for any changed action, since the old pose suggestion still applies otherwise.



To adjust one cut, change its action or ending. Use `--restage shot006=1234` for a different opening or `--retake shot006=1234` for different motion. You can still pass a revised scene with `--blend`. Review fine details such as fingers and window reflections in the finished clip.



### Controlling individual episodes



Run from `F:\film-pipeline\TakeFive` in PowerShell. The launcher starts and stops a private ComfyUI process. It uses the installed models. Keep `runtime` and `work` with the project.



~~~powershell

.\Make-Film.cmd .\examples\spare-key\01.txt --series spare-key --episode 1 --preview --seed 4101 --save-actor June=june --save-actor Eli=eli --lip-sync native --score

.\Make-Film.cmd .\examples\spare-key\02.txt --series spare-key --episode 2 --preview --seed 4102 --lip-sync native --score

.\Make-Film.cmd .\examples\spare-key\03.txt --series spare-key --episode 3 --seed 4103 --lip-sync native --score

.\Make-Film.cmd .\examples\spare-key\04.txt --series spare-key --episode 4 --seed 4104 --lip-sync native --score

~~~



[The Guest](films/spare-key/01-the-guest.mp4) and [Something Borrowed](films/spare-key/02-something-borrowed.mp4) use different views of the lobby for June and Eli. [The Last Page](films/spare-key/03-the-last-page.mp4) and [Six Minutes](films/spare-key/04-six-minutes.mp4) continue the story in full-size episodes. All four main files use native H3 dialogue. [Compare the key across all four cuts](films/spare-key/key-continuity.jpg). The [production notes](../docs/production.md) identify the release revisions, render costs and verification steps. Previous editions with a separate mouth pass are in [earlier-musetalk](films/spare-key/earlier-musetalk/). Changing a script creates a new revision under `output`. The release copies under `films` stay intact.



Run the commands in order. The first casts two actors from text and saves them to the library. Each following episode reads the previous episode's last completed revision. It inherits portraits, voices, clothes, locations, camera views, props and story history. The writer supplies the next events. The two short pilots use preview resolution. The last two scripts use the same production workflow at full size.



After writing `05.txt` alongside the other scripts, preview its timing and shots with



~~~powershell

.\Make-Film.cmd .\examples\spare-key\05.txt --series spare-key --episode 5 --seed 4105 --through plan

~~~



Listen to `mix.wav` and check the actor, outfit and props in each shot of `scene.json`. Replace `--through plan` with `--score` for the finished episode.



### Write the script



For prose, start with [Night Desk](examples/night-desk/01.txt). The local Qwen 2.5 3B planner interprets the scene, directs the camera and keeps quoted dialogue. To mark a persistent object, declare it with `Prop ticket: Orange train ticket with one black star.` and write `@ticket` in every action that shows it. In tagged prose, use a blank line between shots and at most one quote per shot. The [second Night Desk script](examples/night-desk/02.txt) shows a transfer.



When two people speak in separate close or medium shots, TakeFive keeps a distinct view of the room for each speaker. For prose, the local director designs a second background and remembers it even if the next episode opens on that speaker. In a screenplay, you can name the background yourself. [The Guest](examples/spare-key/01.txt) uses `View Eli: Reverse angle. Dark teal fluted wall and the curved brass banister of the hotel staircase in soft focus. A warm amber globe sconce.` The next script inherits this direction.



For a screenplay, use UTF-8 text. A blank line ends a shot. A different onscreen speaker automatically starts a new single. Use [01.txt](examples/spare-key/01.txt) and [02.txt](examples/spare-key/02.txt) as templates. This format keeps the exact words and needs no language model.



~~~text

Title: Return Ticket

Cast Nora (Kristin): Silver curls and high cheekbones.

Wardrobe Nora: Plum station uniform.

Cast Owen (Ryan): Black hair and a thin mustache.

Location Hall: Pine ticket counter, green tiles and a brass clock.

Prop ticket: Orange train ticket with one black star.

Holder ticket: Nora

INT. Hall

Camera: close, locked camera

Nora looks at the passenger.

Nora (bridge): This train will take you back ten years.



Owen listens silently.



Camera: insert

The @ticket slides across the counter.

Holder ticket: Owen

~~~



| Script choice | Result |

| --- | --- |

| `INT. Hall` or `EXT. Platform` | Start or revisit a set. `View Nora: ...` describes her background there. Begin the description with `Reverse angle` to show another wall. |

| `Camera: close, slow push in` | Choose `close`, `medium`, `wide` or `insert` and optionally describe the move. Name visible actors and important props in the action. An insert keeps faces out. |

| `Wardrobe Owen: Gray coat` | Change clothing from this point onward. The portrait stays separate. |

| `Holder ticket: Owen` | Write this before the shot that gives Owen possession. A holder can be a person or location. Include `@ticket` in every action where it must appear. |

| `Nora (bridge): ...` | Let the end of the final line in a shot play over the cut. Use `(off)` over a listener or insert and `(radio)` for filtered dialogue. Only visible speech drives lips. |

| `(tight)` | Start dialogue two frames into the shot with a three-frame minimum gap between lines. Use on the first line for a short tail and automatic cuts. A longer `Hold` still applies. |

| `(beat, slow)` or `(quick)` | Delay a line or adjust Piper's speaking rate. Acting notes guide the picture. Supply a recording for an exact delivery. |

| `Pronounce Eli: Ee-lie` | Change pronunciation while keeping the written name in captions. |

| `Hold: 3.2` and `Cue: click`, `Cue: typing` | Set the minimum length in seconds or add a sound. Other cues include `knock`, `door`, `footsteps`, `rain`, `wind`, `static` and `bell`. |



The measured recordings set the final duration. Split a beat that needs more than 15 seconds. The screenplay can exceed 16 shots. For free-form prose, use `--vertical` or `--series` with the paragraph workflow below.



Native H3 dialogue defaults to a fixed camera. To request a move, write `Camera: close, slow push in` or supply a motion guide. To specify a fixed single, use `Camera: close, locked camera` or `Camera: medium, static shot`. “The camera stays still.” in the action works too. Directions after the comma take precedence. The older reference recipe can repeat the opening composition two thirds of the way through an explicitly locked single. A motion guide takes control after the opening frame. For an insert, `locked tripod` adds the camera wording while keeping the prop free to move.



### Choose what to render



| Add to the same command | Result |

| --- | --- |

| `--through plan` | Review `scene.json`, `dialogue.json`, `mix.wav`, `motion.json` and `changes.json` before spending GPU time. |

| `--through guides` | Build the voiced `blocking\preview.mp4`, `blocking\stage.blend` and per-shot guides on CPU. No stills or H3 jobs. |

| `--blocking my-cuts.json` | Use an edited copy of `blocking.json`. Change `frames`, actor positions or poses. Preserve shot IDs, sets and cast. A cut must fit its dialogue. |

| `--blend my-stage.blend` | Use a saved copy of the stage with adjusted cameras or actors and the same cuts. Changed shots use the edited motion guide. |

| `--guide shot003=blender` | Force the generated Blender guide into one shot, including a stationary shot. |

| `--through frames` | Review the cast, sets and shot openings under `looks`. |

| `--sample shot003` | After the stills, perform just that shot against the production mix. Find it under `samples`. The series pointer stays unchanged. |

| `--lip-sync native` | Default for new episodes. H3 follows the timed recording directly. Only `--lip-sync musetalk` runs a second mouth pass. |

| `--recording shot003-l1=voice.mp3` | Use an MP3 or mono 16-bit PCM WAV for one line. Keep the matching transcript in the script. The edit follows the recorded duration. |

| `--guide shot003=movement.mp4` | Use a portrait Blender guide alongside the cast, opening and dry speech. Match the duration from `render.json` at 24 fps. |

| `--restage shot003=57` | Change one opening image seed. |

| `--retake shot003=57` | Change one motion seed while keeping the opening image. |

| `--preview` | Generate 352 × 640 footage and master it at 360 × 640. Production uses 576 × 1024. |

| `--score` | Export a stereo phone copy with music and no text. Previews upscale to 720 × 1280 and production upscales to 1080 × 1920. |

| `--social` | Include titles and burned captions on the scored phone copy. |



A full run saves `film.mp4` at 24 fps with 48 kHz sound. Both phone options print the path to `exports\<version>\episode.mp4`. The captioned version also saves `captions.srt`. See the [speech setup and mouth timing guide](generation/SPEECH.md) for `--lip-sync` options.



The normal run makes the Blender preview automatically. A walk, requested camera move or edited guide uses REF2VA with the guide, reference photos and recorded performance. A stationary speaking shot uses FL2VA with the staged first frame and the same audio path on this installation. Check the final motion and lip timing in the movie. To adjust staging, edit a **copy** of the source file and add the appropriate option above to the same command.



### Reproduce Night Desk



The two prose scripts use the June and Eli actors saved by the first Make-Film command above. The first command keeps the original walking performance by selecting a [saved Blender guide](examples/night-desk/nora-walk.mp4). Leave off the final `--guide` option for a fresh walk from the automatic Blender stage. The second script brings the performers back without a casting option. It assigns one recurring envelope to three shots. The final option on episode two selects Nora's alternate take on “I know that seal.” Omit it for the original performance.



~~~powershell

.\Make-Film.cmd .\examples\night-desk\01.txt --series night-desk --preview --seed 7180 --cast Nora=june --cast Leon=eli --score --guide shot001=.\examples\night-desk\nora-walk.mp4

.\Make-Film.cmd .\examples\night-desk\02.txt --series night-desk --episode 2 --preview --seed 7181 --score --retake shot002=718102

~~~



The everyday Make-Episode launcher creates its own library names, such as `spare-key-june` and `spare-key-eli`. A new show can start with plain text and no casting options. To recast someone, use the saved actor ID from `--list-actors`.



### Cast a returning actor or extend a cut



~~~powershell

.\Make-Film.cmd --list-actors

.\Make-Film.cmd --series spare-key --episode 1 --save-actor June=june

.\Make-Steering-Video.cmd .\examples\continuity\counter.json

.\Make-Film.cmd .\examples\continuity\last-train.txt --series last-train --preview --shots 1 --cast Iris=june@33eac10af8297b79 --seed 6601 --lip-sync musetalk --guide shot001=.\output\steering\counter\draft.mp4

~~~



`--cast Iris=june` selects the current actor for a new role. To pin a version, use the exact ID printed by `--list-actors`, such as `--cast Iris=june@33eac10af8297b79`. Only identity and default voice travel to a new film. `--voice Iris=Ryan` overrides the voice independently. The installed English voices are Kristin and Ryan.



Increment `--episode` for the next episode. To **append** a scene to the same edit, point `--extend` at a completed revision and keep the same preview or production size. Save the original path for later edits of the new scene.



~~~powershell

.\Make-Film.cmd .\examples\continuity\booking-hall.txt --series return-ticket --preview --seed 5301 --lip-sync musetalk

$folder = '.\output\series\return-ticket\e01'

$original = Join-Path $folder (Get-Content -Raw "$folder\current.json" | ConvertFrom-Json).version

.\Make-Film.cmd .\examples\continuity\platform.txt --series return-ticket --preview --extend $original --seed 5302 --lip-sync musetalk

~~~



### Verify or resume



After an interruption, run the same command with the same seed, input and options. For revisions, edit the source script and run again. `changes.json` predicts affected shots. `reuse.json` records actual selections. `extension.json` lists retained shots. `costs.jsonl` records GPU stage time, board energy and peak memory when available.



~~~powershell

$folder = '.\output\series\spare-key\e02'

$revision = Join-Path $folder (Get-Content -Raw "$folder\current.json" | ConvertFrom-Json).version

.\runtime\inference-env\Scripts\python.exe -B -m takefive.review $revision

.\runtime\sync\python.exe -I -B .\generation\review_sync.py $revision

.\runtime\sync\python.exe -I -B .\generation\review_camera.py $revision

~~~



For a new export from a completed edit, run `.\Make-Film.cmd $revision --score` or `.\Make-Film.cmd $revision --social`. This skips generation and keeps the series pointer unchanged.



Pass an exported `episode.mp4` to `takefive.review` to check that file with its receipts. It decodes the picture, checks every presentation timestamp against the 24 fps edit and compares recorded dialogue at the planned sample positions. Review the mouths, acting, backgrounds and hands visually. The camera estimate can include motion by the actor.



For locked shots, `review_camera.py` checks the image scale and both upper corners. It prints `inspect` for a scale change over 10% or sustained corner changes. `peak_frame` is the zero-based frame in that shot with the largest sampled corner change. Check that frame against the opening. A passing hand or a light change can also trigger the check.



Add `--costs` to the review command for a production estimate. `selected_job_seconds` sums the original still, motion and speech jobs behind the selected shots, even after a cache hit. It excludes model startup, discarded takes and shots retained from an earlier edit. Missing job times show up as `null`. The run figures cover the GPU stages of the completed revision, including cache checks and any retries during those stages. Earlier samples and preflight runs have their own entries in `costs.jsonl`. Board energy covers the whole GPU. The export time is separate.



## Make a landscape film from a paragraph



Drag a plain English UTF-8 `.txt` story onto **Make-Film.cmd**, or double-click it and paste a paragraph. Give characters distinct names and put exact spoken lines in double quotation marks. A silent story works too. From PowerShell you can run the snow example like this.



```powershell

.\Make-Film.cmd .\examples\snow.txt

```



The local Qwen planner casts the film and chooses the camera setups. Piper synthesizes the lines. FLUX generates the cast photographs, sets and opening frames from scratch. MiniMax H3 animates each shot with its own dry voice guide. The editor cuts those shots over one continuous soundtrack, including offscreen speech. Each stage runs automatically on this installation. Once the models are installed, the render uses the local machine and loopback ComfyUI.



Find the finished `film.mp4` and contact sheet in the folder printed by the launcher under `output\text-films`. The exact story, shot directions, voices, timings, generated references and take decisions are saved alongside them. A second launch verifies and reuses the completed MP4. An interrupted render can reuse completed images and video takes.



The default is five shots for a short brief. More quoted turns can increase that count. You can set a global seed, shot count and visual style.



```powershell

.\Make-Film.cmd "D:\Stories\Last ferry.txt" --seed 17 --shots 6 --style "Grainy 1970s color film under overcast light"

```



An unstructured brief supports 1–16 shots and up to one new speaking turn per shot. For a longer vertical story use [one paragraph per shot](WRITING.md#longer-scenes-and-precise-directions) or a screenplay. There are two bundled English voices. Most requested takes last five seconds. A long line can extend its shot. An across-cut delivery can continue into the next picture. A fixed local check can order one extra take for a black picture, a freeze or a possible internal cut. Character identity, the meaning of an action and the accuracy of lip movement still need to be judged by watching the result.



## Generate one steered shot with OpenRouter



This opt-in command uses GPT-6 Luna to cast and block the script, renders the complete editable Blender draft on CPU, and sends the selected shot's moving color guide to HeyGen Video. Run it from the TakeFive folder. Set `OPENROUTER_API_KEY` or pass `--env-file` with the path to your existing key file.



```powershell

.\Make-OpenRouter-Shot.cmd .\examples\snow.txt --shots 7 --shot shot05 --temporary-link

```



HeyGen requires an HTTPS video reference. With `cloudflared` installed, `--temporary-link` serves the single guide at a random path for the duration of the render. The process closes the link on exit. For your own storage, run with `--prepare-only`, host the printed guide and rerun with `--reference-url` and its address. The command checks the hosted bytes before submitting a job.



The full draft is in `output\openrouter\snow\draft.mp4`. The selected shot directory contains the provider original in `render.mp4`, the exact 24 fps cut in `edit.mp4`, and a synchronized `comparison.mp4` with Blender on the left. The edit keeps native audio aligned to the first visible frame. The receipt records the prompt, reference checksum, job ID, and reported usage. The same command reuses a finished shot or resumes an accepted job. Changing the script, guide, prompt, seed, resolution or model can create a new paid take. The local film editor handles dialogue across cuts.



Pass an edited plan JSON instead of the script to reuse cast and blocking, or pass the directory of an already rendered Blender take. Choose a different shot with `--shot`, and use `--out` to select the project output directory.



## Directed reference films



The dispatch-office and earlier snow productions used individually prepared shot directions and references. Their launchers replay those productions.



**[Watch the 28-second LTX film](films/dispatch-office.mp4)** · [Five-shot contact sheet](films/dispatch-office-board.jpg) · [Blender staging draft](films/office/film.mp4) · [Source paragraph](examples/dispatch.txt) · [Editable Blender scene](films/office/scene.blend)



**[Watch the 28-second MiniMax H3 film](films/dispatch-office-h3.mp4)** · [H3 contact sheet](films/dispatch-office-h3-board.jpg) · [H3 shot directions](generation/h3-office.json)



[Seven-shot snow screenplay](films/signal-in-the-snow/scene.json) · [Directed snow launcher](Generate-Snow.cmd)



To reproduce either cut, see the local generation instructions for CPU preparation and GPU rendering. [LTX workflow](generation/README.md) · [MiniMax H3 workflow](generation/README.md#generate-the-minimax-h3-version)



## Render the original Blender scene



For the original dispatch-office staging, run this command from PowerShell in the TakeFive folder. The `Render.cmd` text-file shortcut now uses the same filmmaker as `Make-Film.cmd`.



```powershell

python film.py render examples\dispatch.txt --reuse films\office --out output

```



Write one employee arriving, speaking with a seated manager, then leaving. Give each character one quoted speaking turn, employee first. You can change why they meet, their lines, their names, wardrobe and door color. If you omit the lines, the local planner drafts them. The renderer currently provides one set, two character rigs and five camera setups. A different location, third character or new action needs additional staging in Blender.



Completed renders print the path to the MP4 and keep the edit in a versioned output folder. For an independent render from the paragraph, omit `--reuse` and add `--fresh` to redraw all five shots. For an exact replay of a particular performance, use the saved bundle.



## What happens at the cuts



| Time in the sample | Picture | Sound and performance |

| --- | --- | --- |

| 0–5 s | Eli enters through the blue depot door. Mara is behind the desk. | Footsteps and indoor room tone. |

| 5–10 s | Close on Eli. | He asks where to send a waiting driver. |

| 10–18 s | Cut to Mara listening, then replying. | The last 0.95 seconds of Eli's question play over her reaction. After a 0.55-second beat, her mouth follows her reply. |

| 18–23 s | The wide shot returns. Eli turns and leaves. | Mara stays seated as Eli heads through the same door. |

| 23–28 s | Exterior. Eli is already walking away. | His walk cycle continues across the cut as indoor sound gives way to the street. |



The Blender scene contains both sides of the doorway, one instance of each character and five camera markers. The actors have a continuous 24 fps timeline. A camera cut changes the view while the same performance and 48 kHz sound mix continue.



## Direct a revision



Edit a copy of the source paragraph or copy `films\office\scene.json` to `my-scene.json` and change exact values. Then render against the take you want to revise.



```powershell

Copy-Item films\office\scene.json my-scene.json

# Edit my-scene.json in your text editor, then run

python film.py render my-scene.json --reuse films\office --out output

```



| Control | Effect |

| --- | --- |

| `cast.employee` and `cast.manager` | Each entry holds the name, spoken line, voice model and coat color. For an extra Piper voice, put its ONNX and companion JSON in `runtime\voices`. |

| `door` and `coat` | Choose rust, teal, navy, olive, ochre, plum, blue or cream. |

| `shots[].lens` and `shots[].seconds` | Set lens focal length in millimeters and minimum shot duration in seconds. Longer lines extend the speaking shots automatically. |

| `bridge` and `reply_beat` | Set how much of the employee's line carries onto the manager's shot and the pause before her reply, in seconds. Very short questions use a proportionally shorter bridge. |

| `exit_crossing` | Set where the employee crosses the threshold, as a fraction of the departure shot. |

| `--width` | Change the output resolution. The default width of 1280 gives a 1280 × 720 picture. |



The [Bay five revision](films/bay-five/film.mp4) changes a single word in the paragraph. Only the manager's voice and picture take changed. Both versions include the original prose, scene directions, animated Blender file, individual camera clips, first/middle/last frames, voice recordings, mouth cues, timing and mixed audio.



## Replay the edit or replace a take



```powershell

python film.py assemble films\office output\replay.mp4

```



This uses the five saved camera clips and `mix.wav`. On the tested FFmpeg installation the rebuilt MP4 was byte-identical to the original. Use this operation to preserve the exact take, including each speaker's delivery. Regenerating speech or rerendering on different graphics drivers can change the result.



To use a hand-edited or locally generated picture, put one or more MP4s named `arrival`, `employee`, `manager`, `departure` or `street` in a folder. Each must cover at least its shot's duration. For example, with a replacement `takes\manager.mp4` run



```powershell

python film.py finish films\office --takes takes --out output\finished

```



The editor conforms the replacement to the saved framing and frame rate, checks the length, then lays it under the original sound mix. Point `--reuse` at this finished bundle to retain an approved replacement while revising other shots. `employee-camera.wav` and `manager-camera.wav` contain only the on-camera speaker for that shot. The manager's file starts with silence while the employee finishes his question off camera.



## Local requirements



The supplied runtime includes the Qwen2.5-3B-Instruct GGUF planner and CPU llama.cpp runner, Piper with the Ryan and Kristin voices, and Rhubarb with its English recognition data. No account, network access or background model server is needed for the animated film. The runtime is approximately 2.4 GB. Its files travel with the project.



The verified Windows setup used Python 3.13.15, NumPy 2.5.4, Pillow 13.0.0, Blender 5.2.2 and FFmpeg/FFprobe 8.0.1. The command uses the system Blender and FFmpeg. Install the Python packages in `requirements.txt` if using a new Python environment. `TAKEFIVE_BLENDER`, `TAKEFIVE_FFMPEG` and `TAKEFIVE_FFPROBE` can point to specific executables. `TAKEFIVE_WORK` can point to a different writable cache folder. If restoring a copy that lacks the bundled runtime, `python setup_runtime.py --help` lists the local tool directories and model files to supply.



The text planner, voice models and lip analysis come from their respective upstream projects. Their published model cards and license terms apply to their files. [Qwen](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF) · [llama.cpp](https://github.com/ggml-org/llama.cpp) · [Piper](https://github.com/rhasspy/piper) · [Ryan voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ryan/medium) · [Kristin voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/kristin/medium) · [Rhubarb](https://github.com/DanielSWolf/rhubarb-lip-sync)



## Model-generated footage



The project includes a local FLUX.2 klein and LTX-2.3 FP8 generation workflow for the same five shots. CPU preparation builds the control videos, speech tracks, shot prompts and ComfyUI graphs. An explicit render generates the reference images and motion and puts the result into the existing sound edit. Start with the manager's reply when the GPU is free. [Generation instructions](generation/README.md) · [GPU launcher](Generate-Realistic.cmd)



===== TakeFive/Render.cmd =====

@echo off

setlocal

if "%~1"=="" goto textfilm

if /i "%~x1"==".txt" goto textfilm

set "source=%~f1"

cd /d "%~dp0"

if not defined source set "source=examples\dispatch.txt"

set "reference="

if exist "films\office\render.json" set "reference=--reuse films\office"

python film.py render "%source%" --out output %reference%

set "result=%ERRORLEVEL%"

pause

exit /b %result%

:textfilm

call "%~dp0Make-Film.cmd" %*

exit /b %ERRORLEVEL%



===== TakeFive/requirements.txt =====

numpy==2.5.4

Pillow==13.0.0



===== TakeFive/setup_runtime.py =====

"""Install the local Windows tools, voices and planner used by TakeFive."""

import argparse

import shutil

from pathlib import Path



ROOT = Path(__file__).resolve().parent





def install(piper, voices, rhubarb, llama, model, target=ROOT / "runtime"):

runtime = target.resolve()

packages = (

(piper, "piper.exe", "piper", ("*.dll", "*.ort", "espeak-ng-data", "LICENSE*")),

(rhubarb, "rhubarb.exe", "rhubarb", ("res", "*.dll", "LICENSE*")),

(llama, "llama-completion.exe", "llama", ("llama-completion-impl.dll", "llama-common.dll", "llama.dll",

"ggml.dll", "ggml-base.dll", "ggml-cpu*.dll", "mtmd.dll", "libomp.dll", "LICENSE*")),

)

for source, binary, folder, patterns in packages:

if not (source / binary).is_file():

raise ValueError(f"Missing {source / binary}")

dest = runtime / folder

dest.mkdir(parents=True, exist_ok=True)

for pattern in (binary, *patterns):

for item in source.glob(pattern):

if item.resolve() == (dest / item.name).resolve():

continue

if item.is_dir():

shutil.copytree(item, dest / item.name, dirs_exist_ok=True)

else:

shutil.copy2(item, dest / item.name)

dest = runtime / "voices"

dest.mkdir(exist_ok=True)

for name in ("en_US-ryan-medium", "en_US-kristin-medium"):

for suffix in (".onnx", ".onnx.json"):

voice = voices / (name + suffix)

if voice.resolve() != (dest / voice.name).resolve():

shutil.copy2(voice, dest)

if model.resolve() != (runtime / "planner.gguf").resolve():

shutil.copy2(model, runtime / "planner.gguf")





if __name__ == "__main__":

p = argparse.ArgumentParser(description=__doc__)

for arg in ("piper", "voices", "rhubarb", "llama", "model"):

p.add_argument("--" + arg, type=Path, required=True)

p.add_argument("--target", type=Path, default=ROOT / "runtime")

install(**vars(p.parse_args()))



===== TakeFive/steering/guide_bundle.py =====

"""Export a cut's full depth movement and exact interior frames for a local video model."""

from takefive.finishing import checksum

from takefive.production import ffmpeg, probe

from takefive.script import dump





def guide_length(frames):

return 1+8*((frames-1+7)//8)





def export(take, plan, report):

clips = take/"guides"

clips.mkdir(exist_ok=True)

index = {"version":1,"fps":plan["fps"],"width":plan["width"],"height":plan["height"],"shots":{}}

for shot,checks in zip(plan["shots"],report["shots"],strict=True):

name,n = shot["id"],shot["frames"]

model_frames = guide_length(n)

target = clips/(name+"-depth.mp4")

# Trim before padding so the first frame after a cut can never enter the previous guide.

filters = f"trim=end_frame={n},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop={model_frames-n}"

ffmpeg("-framerate",plan["fps"],"-start_number",checks["start_frame"],"-i",take/"depth"/"frame-%04d.png",

"-vf",filters,"-frames:v",model_frames,"-an","-c:v","libx264","-threads",3,"-crf",0,

"-pix_fmt","yuv420p","-movflags","+faststart",target)

stream = probe(target)["streams"][0]

if int(stream["nb_frames"])!=model_frames or stream["avg_frame_rate"] != f"{plan['fps']}/1":

raise ValueError(f"{name}: the depth guide did not retain the requested timebase")

keys = []

for frame, actions in sorted(checks["keyframes"].items(),key=lambda item:int(item[0])):

frame = int(frame)

png = take/"keyframes"/f"{name}-{frame:03}.png"

keys.append({"frame":frame,"image":png.relative_to(take).as_posix(),"poses":actions,"sha256":checksum(png)})

index["shots"][name] = {"script":shot["script"],"set":shot["set"],"camera":shot["camera"],

"actors":list(shot["actors"]),"first_edit_frame":checks["start_frame"],

"edit_frames":n,"guide_frames":model_frames,"depth":target.relative_to(take).as_posix(),

"depth_sha256":checksum(target),"keyframes":keys}

if "dialogue" in shot:

# One unpadded RGB guide per cut. H3 and LTX use different frame grids.

clip = clips/(name+".mp4")

ffmpeg("-framerate",plan["fps"],"-start_number",checks["start_frame"],

"-i",take/"clay"/"frame-%04d.png","-frames:v",n,"-an","-c:v","libx264",

"-threads",3,"-crf",12,"-pix_fmt","yuv420p","-movflags","+faststart",clip)

if int(probe(clip)["streams"][0]["nb_frames"])!=n:

raise ValueError(f"{name}: the picture guide crossed an edit")

index["shots"][name].update(picture=clip.relative_to(take).as_posix(),

picture_sha256=checksum(clip), dialogue=shot["dialogue"])

dump(take/"guides.json",index)

return index



===== TakeFive/steering/openrouter_client.py =====

"""OpenRouter access for the opt-in cloud steering workflow."""

import json

import os

from pathlib import Path

import re

import shutil

import urllib.error

import urllib.request

from urllib.parse import urlsplit

from uuid import uuid4



from takefive.script import digest, dump





LUNA = "openai/gpt-6-luna"

HEYGEN = "heygen/heygen-video-1"

API = "https://openrouter.ai/api/v1"





def save(path, value):

temp = path.with_name(f".{path.name}-{uuid4().hex}.tmp")

try:

dump(temp, value)

os.replace(temp, path)

finally:

temp.unlink(missing_ok=True)





def read_key(env_file):

if env_file:

for line in Path(env_file).read_text(encoding="utf-8-sig").splitlines():

if re.fullmatch(r"sk-or-[\w-]+",line.strip()):

return line.strip()

match = re.fullmatch(r"\s*(?:export\s+)?OPENROUTER_API_KEY\s*=\s*(.*?)\s*", line)

if match:

value = match[1]

if value[:1] in ("'", '"') and value[-1:] == value[:1]:

value = value[1:-1]

if value:

return value

else:

value = os.environ.get("OPENROUTER_API_KEY")

if value:

return value

raise ValueError("Set OPENROUTER_API_KEY or pass --env-file with an OpenRouter key.")





class NoRedirect(urllib.request.HTTPRedirectHandler):

def redirect_request(self, req, fp, code, msg, headers, newurl):

return None





def safe_message(value):

message = re.sub(r"data:[^\s\x22]+|https?://[^\s\x22]+|sk-or-[\w-]+", "[redacted]", str(value))

return message[:1000]





class RouterError(RuntimeError):

def __init__(self, code, message):

self.code = code

super().__init__(f"OpenRouter HTTP {code}: {safe_message(message)}")





class OpenRouter:

def __init__(self, env_file=None):

self.key = read_key(env_file)

self.http = urllib.request.build_opener(NoRedirect())



def open(self, path, body=None, download=False):

if not path.startswith("/") or path.startswith("//"):

raise ValueError("Expected an OpenRouter API path")

headers = {"Authorization": "Bearer " + self.key, "User-Agent": "TakeFive/1.0"}

data = None

if body is not None:

headers["Content-Type"] = "application/json"

data = json.dumps(body).encode("utf-8")

req = urllib.request.Request(API + path, data=data, headers=headers)

try:

return self.http.open(req, timeout=180)

except urllib.error.HTTPError as error:

location = error.headers.get("Location", "")

if download and error.code in (301, 302, 303, 307, 308) and urlsplit(location).scheme == "https":

# Media CDNs authorize the download in the URL itself.

error.close()

return urllib.request.urlopen(location, timeout=180)

with error:

raw = error.read(3000).decode(errors="replace")

try:

detail = json.loads(raw)["error"]

message = detail.get("message", detail) if isinstance(detail, dict) else detail

except (ValueError, KeyError, TypeError):

message = raw

raise RouterError(error.code, message) from None



def json(self, path, body=None):

with self.open(path, body) as response:

return json.load(response)



def download(self, path, dest):

with self.open(path, download=True) as response, dest.open("wb") as stream:

shutil.copyfileobj(response, stream)





def check_shape(answer, schema):

"""Validate the closed objects, bounded lists, strings and enums used by the director."""

kind = schema["type"]

if kind == "object" and isinstance(answer, dict) and set(answer) == set(schema["properties"]):

for key, child in schema["properties"].items():

check_shape(answer[key], child)

elif kind == "array" and isinstance(answer, list) and schema["minItems"] <= len(answer) <= schema["maxItems"]:

for value in answer:

check_shape(value, schema["items"])

elif kind == "string" and isinstance(answer, str) and ("enum" not in schema or answer in schema["enum"]):

return

else:

raise ValueError(f"Director returned an invalid {kind}")





class CloudPlanner:

def __init__(self, router, model):

self.router = router

self.model = model

self.receipts = []



def ask(self, system, user, schema, seed, directory, tokens, check, *, budget=None):

payload = {

"model": self.model, "seed": seed, "max_completion_tokens": max(2048, tokens * 2),

"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],

"reasoning": {"effort": "low"},

"response_format": {"type": "json_schema", "json_schema": {

"name": "steering_plan", "strict": True, "schema": schema}},

}

if budget is not None:

payload["reasoning"] = {"enabled":False}

if self.model in ("deepseek/deepseek-v4-flash-0731","qwen/qwen3.8-flash"):

payload["provider"] = {"max_price":{"prompt":.30,"completion":1.0}}

directory.mkdir(parents=True, exist_ok=True)

path = directory / (digest("openrouter-chat-v1", payload) + ".json")

rejected = path.with_suffix(".rejected")

if budget is not None and rejected.exists():

raise ValueError(rejected.read_text(encoding="utf8"))

if path.exists():

result = json.loads(path.read_text(encoding="utf-8"))

else:

print(f"Directing with {self.model} (request {len(self.receipts) + 1}).", flush=True)

if budget is None:

reply = self.router.json("/chat/completions",payload)

else:

reply = budgeted_request(self.router,payload,directory,budget)

choice = reply["choices"][0]

receipt = {"id": reply["id"], "model": reply["model"], "provider": reply.get("provider"),

"usage": reply.get("usage", {}), "finish_reason": choice["finish_reason"]}

try:

answer = json.loads(choice["message"].get("content") or "")

check_shape(answer, schema)

check(answer)

except (ValueError, TypeError, KeyError) as error:

save(directory / (path.stem + "-rejected-" + uuid4().hex[:8] + ".json"), receipt)

message = f"{self.model} returned an incomplete or invalid plan: {error}"

if budget is not None:

# Replay the same correction from cache on later render stages.

rejected.write_text(message,encoding="utf8")

raise ValueError(message) from error

result = {"answer": answer, "receipt": receipt}

save(path, result)

check_shape(result["answer"], schema)

check(result["answer"])

self.receipts.append(result["receipt"])

return result["answer"]





def budgeted_request(router,payload,directory,budget):

"""Reserve a conservative upper bound before sending. Keep uncertain spends reserved."""

import math

if not math.isfinite(budget) or budget<=0:

raise ValueError("Supply --director-budget in USD for scene direction")

cap = payload["provider"]["max_price"]

limit = ((len(json.dumps(payload).encode())+4096)*cap["prompt"]

+ payload["max_completion_tokens"]*cap["completion"])/1e6

lock = directory/".spending"

with lock.open("x"):

pass

try:

spent = 0.

seen = set()

for path in directory.glob("*.json"):

saved = json.loads(path.read_text(encoding="utf8"))

if "reservation" in saved:

spent += saved["reservation"]

else:

receipt = saved.get("receipt",saved)

if receipt["id"] in seen:

continue

seen.add(receipt["id"])

cost = receipt.get("usage",{}).get("cost")

if cost is None or not math.isfinite(float(cost)) or float(cost)<0:

raise ValueError("Missing cost on a previous directing receipt")

spent += float(cost)

if spent+limit>budget:

raise ValueError(f"Director budget exceeded. Already spent or reserved USD {spent:.6f}")

reservation = directory/(uuid4().hex+".json")

save(reservation,{"reservation":limit})

reply = router.json("/chat/completions",payload)

# Account immediately, including rejected results. The cached receipt

# is identified by the same request ID on the next budget check.

save(reservation,{"id":reply["id"],"usage":reply["usage"]})

return reply

finally:

lock.unlink()



===== TakeFive/steering/openrouter_shot.py =====

"""Generate one live-action shot from a screenplay and its moving Blender guide."""

import argparse

from contextlib import nullcontext

from datetime import datetime, timezone

import json

import os

from pathlib import Path

import re

import subprocess

import sys

import time

from urllib.parse import quote



ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from steering.openrouter_client import HEYGEN, LUNA, OpenRouter, RouterError, safe_message, save

from steering.reference_link import temporary_link, verify_url

from takefive.finishing import checksum

from takefive.production import ffmpeg, probe, staging

from takefive.script import binary, digest





def read(path):

return json.loads(path.read_text(encoding="utf-8"))





def direction(plan, shot, audit):

place = plan["sets"][shot["set"]]

setting = re.sub(r"[;,]?\s*\bempty of people\b[.]?", "", place["description"], flags=re.I).rstrip(" .")

lines = [

"Re-film the supplied reference video as one continuous shot of a photorealistic live-action film. "

"Use its camera framing, spatial relationships, blocking and action timing throughout. "

"Replace the schematic figures and materials with real performers, clothing and practical scenery.",

f"Location: {shot['set']}. {setting}.",

f"Camera: {shot['camera']['view']}. Script beat: {shot['script']}",

]

for name, actor in shot["actors"].items():

first = next((s for s in audit["samples"] if name in s["cast"]), None)

position = ""

if first:

x = round(100 * first["cast"][name]["center_x"])

position = f" At {first['frame']/plan['fps']:.2f}s their center is {x}% across the reference from the left."

lines.append(f"{name}: {plan['cast'][name]['description']} Action: {actor['action'].replace('_',' ')}.{position}")

for pose in actor["poses"]:

lines.append(f"At {pose['frame']/plan['fps']:.2f}s {name} performs this gesture: {pose['pose'].replace('_',' ')}.")

if actor["action"] == "open":

lines.append(f"{name} reaches the door handle and grasps it before the door starts to swing. "

"Show the contact and the resulting movement in this camera setup.")

lines.append(f"Visible cast count for this shot: {len(shot['actors'])}. "

"Use natural lighting, weight, and diegetic sound. Only speak dialogue quoted in the beat. "

"Keep the frame free of text, graphics and subtitles.")

return "\n".join(lines)





def guide_clip(take, plan, audit, target):

# Fit the complete Blender frame to the requested aspect ratio without cropping blocking at the edges.

ffmpeg("-framerate", plan["fps"], "-start_number", audit["start_frame"], "-i", take/"clay"/"frame-%04d.png",

"-frames:v", audit["frames"], "-vf",

"scale=768:432:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=768:432:(ow-iw)/2:(oh-ih)/2,setsar=1",

"-an", "-c:v", "libx264", "-threads", 4, "-crf", 14, "-pix_fmt", "yuv420p", "-movflags", "+faststart", target)





def job_fields(reply):

result = {k: reply[k] for k in ("id", "generation_id", "status", "usage") if reply.get(k) is not None}

if reply.get("error"):

result["error"] = safe_message(reply["error"])

return result





def ensure_job(router, folder, request, url, receipt):

path = folder/"receipt.json"

if path.exists():

return read(path)

marker = folder/"submit.started"

try:

with marker.open("x", encoding="utf-8") as file:

file.write(datetime.now(timezone.utc).isoformat())

except FileExistsError:

if path.exists():

return read(path)

raise RuntimeError(f"Submission already started in {folder}. Check your OpenRouter activity before resubmitting.")

payload = {**request, "input_references":[{"type":"video_url","video_url":{"url":url}}]}

try:

reply = router.json("/videos", payload)

except RouterError as error:

receipt["submission_http_error"] = str(error)

if error.code in (400, 401, 402, 403, 404, 413, 415, 422, 429):

save(folder/("rejected-" + str(time.time_ns()) + ".json"), receipt)

marker.unlink()

else:

save(path, receipt)

raise

receipt["job"] = job_fields(reply)

save(path, receipt)

return receipt





def edit_to_timeline(source, target, seconds, meta):

"""Use the first visible frame as time zero and shift its native audio by the same amount."""

video = next(s for s in meta["streams"] if s["codec_type"] == "video")

start = float(video.get("start_time", 0))

frames = seconds * 24

tracks = ["-map", "0:v:0", "-vf", f"setpts=PTS-STARTPTS,fps=24,trim=end_frame={frames}"]

if any(s["codec_type"] == "audio" for s in meta["streams"]):

tracks += ["-map", "0:a:0", "-af",

f"asetpts=PTS-({start})/TB,aresample=first_pts=0,apad,atrim=duration={seconds}",

"-c:a", "aac", "-b:a", "192k"]

ffmpeg("-copyts", "-i", source, *tracks, "-t", seconds, "-c:v", "libx264", "-threads", 4, "-crf", 16,

"-pix_fmt", "yuv420p", "-movflags", "+faststart", target)

out = probe(target)

stream = next(s for s in out["streams"] if s["codec_type"] == "video")

actual = int(stream["nb_frames"])

if actual != frames or stream["avg_frame_rate"] != "24/1":

raise ValueError(f"The provider footage yielded {actual} of the requested {frames} editorial frames")

if any(abs(float(s["duration"])-seconds) > 0.025 for s in out["streams"]):

raise ValueError("The conformed streams do not end together on the requested cut")

return {"frames":actual, "fps":24, "seconds":seconds, "source_video_start_seconds":start}





def complete_job(router, folder, receipt, guide):

path = folder/"receipt.json"

job = receipt.get("job", {})

if not job.get("id"):

raise RuntimeError(receipt.get("submission_http_error", f"Missing job ID in {path}"))

endpoint = "/videos/" + quote(job["id"], safe="")

deadline = time.monotonic() + 1800

print(f"OpenRouter job {job['id']}: {job['status']}", flush=True)

while job["status"] not in ("completed", "succeeded"):

if job["status"] in ("failed","cancelled","canceled","expired"):

raise RuntimeError(f"Video job {job['status']}: {job.get('error', 'see OpenRouter activity')}")

if time.monotonic() >= deadline:

raise TimeoutError(f"Job is still {job['status']}. Rerun this command to resume {job['id']}.")

time.sleep(8)

update = job_fields(router.json(endpoint))

if update.get("status") != job["status"]:

print(f"OpenRouter job {job['id']}: {update['status']}", flush=True)

job.update(update)

save(path, receipt)

target, edit, comparison = (folder/name for name in ("render.mp4", "edit.mp4", "comparison.mp4"))

media = receipt.setdefault("media", {})

if receipt.get("video", {}).get("frames") and all(

f.is_file() and checksum(f) == media.get(f.name) for f in (target, edit, comparison)):

return

with staging(folder) as scratch:

if not target.is_file() or checksum(target) != media.get(target.name):

result = scratch/"render.mp4"

router.download(endpoint + "/content?index=0", result)

subprocess.run([binary("ffmpeg"), "-v", "error", "-xerror", "-i", str(result), "-f", "null", "-"], check=True)

os.replace(result, target)

media[target.name] = checksum(target)

save(path, receipt)

meta = probe(target)

video = next(s for s in meta["streams"] if s["codec_type"] == "video")

duration = float(video.get("duration") or meta["format"]["duration"])

frame_count = video.get("nb_frames")

if not str(frame_count).isdigit():

frame_count = subprocess.check_output([binary("ffprobe"), "-v", "error", "-select_streams", "v:0",

"-count_frames", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(target)], text=True).strip()

timing = edit_to_timeline(target, scratch/edit.name, receipt["request"]["duration"], meta)

tile = "fps=24,scale=768:432:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=768:432:(ow-iw)/2:(oh-ih)/2,setsar=1"

ffmpeg("-i", guide, "-i", scratch/edit.name, "-filter_complex", f"[0:v]{tile}[a];[1:v]{tile}[b];[a][b]hstack=shortest=1[v]",

"-map", "[v]", "-map", "1:a?", "-c:v", "libx264", "-crf", 16, "-threads", 4,

"-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", scratch/"comparison.mp4")

os.replace(scratch/edit.name, edit)

os.replace(scratch/"comparison.mp4", comparison)

media.update({f.name: checksum(f) for f in (edit, comparison)})

receipt["edit"] = timing

receipt["video"] = {"seconds": duration, "width":video["width"], "height":video["height"],

"fps":video["avg_frame_rate"], "frames":int(frame_count),

"audio":[s["codec_name"] for s in meta["streams"] if s["codec_type"]=="audio"]}

save(path, receipt)





def run(args):

source = args.source.resolve()

out = (args.out or ROOT/"output"/"openrouter"/source.stem).resolve()

# A saved take also accepts local edits to stage.blend when rendered with film.py --blend.

if source.is_dir():

take = source

else:

cmd = [sys.executable, "-B", "-u", str(Path(__file__).with_name("film.py")), str(source),

"--out", str(out), "--planner-model", args.planner_model, "--seed", str(args.seed)]

if args.shots is not None:

cmd.extend(["--shots", str(args.shots)])

if args.env_file:

cmd.extend(["--env-file", str(args.env_file)])

subprocess.run(cmd, check=True)

take = out/read(out/"latest.json")["take"]

plan = read(take/"plan.json")

shot = next((s for s in plan["shots"] if s["id"] == args.shot), None)

if shot is None:

raise ValueError(f"Unknown shot {args.shot}. Available: {', '.join(s['id'] for s in plan['shots'])}")

audit = next(s for s in read(take/"verification.json")["shots"] if s["id"] == args.shot)

seconds, remainder = divmod(shot["frames"], plan["fps"])

if remainder:

raise ValueError("OpenRouter requires a whole number of seconds per shot")

request = {"model":args.video_model, "duration":seconds, "aspect_ratio":"16:9", "resolution":args.resolution,

"seed":args.seed, "prompt":direction(plan, shot, audit)}

out.mkdir(parents=True, exist_ok=True)

with staging(out) as scratch:

guide = scratch/"guide.mp4"

guide_clip(take, plan, audit, guide)

guide_hash = checksum(guide)

folder = out/shot["id"]/digest("https-reference-v1", request, guide_hash)[:16]

folder.mkdir(parents=True, exist_ok=True)

os.replace(guide, folder/"guide.mp4")

guide = folder/"guide.mp4"

if args.prepare_only:

print(f"Prepared HTTPS reference source: {guide}\nSHA-256: {guide_hash}", flush=True)

return

router = OpenRouter(args.env_file)

if (folder/"receipt.json").exists():

receipt = read(folder/"receipt.json")

complete_job(router, folder, receipt, guide)

else:

catalog = router.json("/videos/models")["data"]

model = next((m for m in catalog if m["id"] == args.video_model), None)

if (not model or seconds not in model["supported_durations"] or args.resolution not in model["supported_resolutions"]

or request["aspect_ratio"] not in model["supported_aspect_ratios"]):

raise ValueError(f"Unsupported model or video settings for {args.video_model}: {seconds}s, 16:9, {args.resolution}")

receipt = {"request":request, "shot":shot["id"], "plan_sha256":checksum(take/"plan.json"),

"guide_sha256":guide_hash,"reference_type":"video_url", "take":os.path.relpath(take, folder),

"reference_transport":"temporary-link" if args.temporary_link else "provided-https",

"pricing_skus":model.get("pricing_skus", {})}

if args.reference_url:

verify_url(args.reference_url, guide)

link = temporary_link(guide) if args.temporary_link else nullcontext(args.reference_url)

with link as url:

print(f"Submitting {args.video_model} with the {seconds}s moving guide: {guide}", flush=True)

receipt = ensure_job(router, folder, request, url, receipt)

complete_job(router, folder, receipt, guide)

print(f"Edited shot: {folder/'edit.mp4'}\nProvider original: {folder/'render.mp4'}\nGuide and render: {folder/'comparison.mp4'}\nReceipt: {folder/'receipt.json'}", flush=True)





if __name__ == "__main__":

parser = argparse.ArgumentParser(description=__doc__)

parser.add_argument("source", type=Path, help="UTF-8 script, plan JSON, or an existing Blender take directory")

parser.add_argument("--shot", required=True, help="Render this shot ID, for example shot05")

parser.add_argument("--shots", type=int, help="Number of cuts when directing a script")

parser.add_argument("--seed", type=int, default=71937)

parser.add_argument("--planner-model", default=LUNA)

parser.add_argument("--video-model", default=HEYGEN)

parser.add_argument("--resolution", default="768p")

parser.add_argument("--out", type=Path)

parser.add_argument("--env-file", type=Path, help="Read OPENROUTER_API_KEY from this file")

link = parser.add_mutually_exclusive_group(required=True)

link.add_argument("--prepare-only", action="store_true", help="Export the exact guide for inspection or hosting")

link.add_argument("--temporary-link", action="store_true", help="Serve only the guide over a temporary Cloudflare HTTPS link")

link.add_argument("--reference-url", help="An existing HTTPS link to the exact exported guide")

run(parser.parse_args())



===== TakeFive/steering/README.md =====

# CPU steering draft



From the TakeFive folder, run the following command with a UTF-8 script.



```powershell

.\Make-Steering-Video.cmd .\examples\dispatch.txt

```



The bundled Qwen planner reads the script on the CPU. Written cuts such as “Cut to Mara” and screenplay headings set the shot boundaries. For continuous prose, the planner works from groups of the author's original sentences. Set the number of shots with `--shots`. When a brief has fewer sentences than requested shots, the planner expands it into coverage. The default duration is five seconds per shot at 24 fps.



```powershell

.\Make-Steering-Video.cmd .\examples\snow.txt --shots 7

```



Open `output\steering\<script-name>\draft.mp4` to watch the edited film. The same folder contains a matching `depth.mp4` and a storyboard. The command prints the path of the saved Blender scene. Each take keeps its exact plan, timeline, timed stills, character visibility measurements and CPU render settings. The picture edit is silent.



Each take also contains `guides.json`. It lists each shot's depth clip, its actual cut length, and the frame and file for every directed pose. A 120-frame shot has 121 frames in its LTX guide. The last frame is duplicated after the cut length to fit the model's temporal grid. The picture edit stays exactly five seconds.



## Directing a revision



The plan contains one record per cast member, one per set, and a list of shots. Characters keep their rig and wardrobe across camera cuts. Interior and exterior sets can share a door ID. Each shot names its location, camera and visible performers. Actor entries select floor marks, movement, facing and timed poses. Frame numbers in the plan start at zero in each shot. Timed directions such as “at frame 40 she nods” can also appear in the script. A pose can include `hold_frames` to keep it through a later beat. Another planner can produce the same JSON and send it straight to the renderer.



Copy the printed plan to `my-edit.json`. For example, change an actor's `end_frame` to change when they reach a mark, or move a pose from frame 60 to 84. A camera can use a framing preset or explicit `position`, `target` and `lens` values. Position and target are in metres in set coordinates. Render the edited plan with the same command.



```powershell

.\Make-Steering-Video.cmd .\my-edit.json --out .\output\steering\revision

```



For hands-on posing, open the take's `stage.blend`. Scrub the timeline to view the camera cuts. The armatures are named after the cast and have editable bones for the head, spine, arms, legs and boots. Save an edited copy, then pass it alongside the matching plan. This path reads the animation directly from Blender. Cut frames and duration should match the plan used for the edit.



```powershell

.\Make-Steering-Video.cmd .\my-edit.json --blend .\my-edited-stage.blend --out .\output\steering\posed

```



The set kit covers offices, radio rooms, a generic interior, streets and snowy exteriors. Its action vocabulary includes walking, passing through doors, sitting, listening, speaking gestures, looking, pointing, leaning and raising a hand. Detailed hand contact and facial performance require further work. Blender uses Cycles on CPU, its CPU compositor, and FFmpeg software H.264 encoding. No image or video model is started by this command.



## Single-shot motion experiment



`shot.py prepare` builds a five-second snow-station walk, a delayed version of the same movement, and matching depth guides. The two versions share their opening and closing poses. The separate GPU commands are `motion` for guide-only takes and `key` for a take with the specified interior stills. These commands run only when explicitly invoked. `--runtime` points them at the installed TakeFive runtime.



To test the actual doorway shot exported with the snow draft, run this from TakeFive.



```powershell

.\runtime\inference-env\Scripts\python.exe .\steering\shot.py all --take .\output\steering\snow\takes\ad8d3cedf1732502 --id shot05

```



The command reads that take's cast, actions, depth footage and existing pose stills. It runs LTX with the original depth, repeats the shot with a 42-frame hold followed by faster movement to the same endpoint, then runs the original movement with up to two interior FLUX-generated stills. The prompt and seed are shared across the three videos. The decoded retimed guide is checked pixel for pixel against the source frames. The resulting `comparison.mp4` plays the takes side by side on the editor's clock. Use `--delay 0` to skip the timing variant.



===== TakeFive/steering/reference_link.py =====

"""Provide HTTPS access to exactly one Blender MP4 for the lifetime of a render."""

from contextlib import closing, contextmanager

import hashlib

from http.client import HTTPSConnection

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ipaddress import IPv4Address

import json

import os

from pathlib import Path

from queue import Empty, Queue

import re

import secrets

import shutil

import socket

import ssl

import subprocess

import threading

import time

import urllib.error

import urllib.request

from urllib.parse import urlencode, urlsplit





def file_handler(route, data):

class GuideHandler(BaseHTTPRequestHandler):

def log_message(self, *args):

pass



def do_HEAD(self):

self.serve(False)



def do_GET(self):

self.serve(True)



def serve(self, body):

if self.path != route:

self.send_error(404)

return

span = self.headers.get("Range")

start, stop = 0, len(data)

if span:

match = re.fullmatch(r"bytes=(\d*)-(\d*)", span)

if match and any(match.groups()):

left, right = match.groups()

if left:

start = int(left)

stop = min(stop, int(right)+1) if right else stop

else:

start = max(0, stop-int(right))

else:

start = stop

if start >= stop:

self.send_response(416)

self.send_header("Content-Range", f"bytes */{len(data)}")

self.end_headers()

return

self.send_response(206 if span else 200)

self.send_header("Content-Type", "video/mp4")

self.send_header("Cache-Control", "no-store")

self.send_header("Accept-Ranges", "bytes")

self.send_header("Content-Length", str(stop-start))

if span:

self.send_header("Content-Range", f"bytes {start}-{stop-1}/{len(data)}")

self.end_headers()

if body:

self.wfile.write(data[start:stop])



return GuideHandler





def read_tunnel_via_cloudflare(parts, limit):

# A new quick-tunnel name can be negatively cached by the Windows resolver.

host = parts.hostname

query = urlencode({"name":host, "type":"A"})

dns = urllib.request.Request("https://cloudflare-dns.com/dns-query?" + query,

headers={"Accept":"application/dns-json"})

with urllib.request.urlopen(dns, timeout=10) as response:

records = json.load(response)

address = next((a["data"] for a in records.get("Answer", [])

if a["type"] == 1 and IPv4Address(a["data"]).is_global), None)

if not address:

raise OSError(f"Cloudflare DNS has no public A record yet (status {records.get('Status')})")

# Pin only the connection address. TLS still validates the tunnel's original hostname.

context = ssl.create_default_context()

with closing(HTTPSConnection(host, timeout=12, context=context)) as client:

with socket.create_connection((address, 443), timeout=12) as tcp:

client.sock = context.wrap_socket(tcp, server_hostname=host)

client.request("GET", parts.path)

with client.getresponse() as response:

if response.status != 200:

raise OSError(f"Cloudflare returned HTTP {response.status} for the guide")

return response.read(limit)





def verify_url(url, guide, *, quick_tunnel=False):

parts = urlsplit(url)

if parts.scheme != "https":

raise ValueError("The video reference must have an HTTPS URL")

size = guide.stat().st_size

try:

with urllib.request.urlopen(url, timeout=15) as response:

other = response.read(size+1)

except urllib.error.URLError as error:

if (not quick_tunnel or not isinstance(error.reason, socket.gaierror)

or not re.fullmatch(r"[a-z0-9-]+\.trycloudflare\.com", parts.hostname or "")):

raise

other = read_tunnel_via_cloudflare(parts, size+1)

if len(other) != size or hashlib.sha256(other).digest() != hashlib.sha256(guide.read_bytes()).digest():

raise ValueError("The HTTPS reference does not contain the exported guide MP4")





@contextmanager

def temporary_link(guide):

exe = shutil.which("cloudflared")

if not exe:

raise ValueError("Install cloudflared or pass --reference-url with the HTTPS URL of this guide")

route = "/" + secrets.token_urlsafe(32) + "/guide.mp4"

server = ThreadingHTTPServer(("127.0.0.1", 0), file_handler(route, Path(guide).read_bytes()))

threading.Thread(target=server.serve_forever, daemon=True).start()

tunnel = None

try:

address = f"http://127.0.0.1:{server.server_port}"

cmd = [exe, "tunnel", "--no-autoupdate", "--protocol", "http2", "--url", address]

env = {k:v for k,v in os.environ.items() if k.upper() != "OPENROUTER_API_KEY"}

tunnel = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,

creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

links = Queue()

def read_log():

for line in tunnel.stdout:

match = re.search(rb"https://[a-z0-9-]+\.trycloudflare\.com\b", line)

if match:

links.put(match[0].decode())

links.put(None)

thread = threading.Thread(target=read_log, daemon=True)

thread.start()

try:

origin = links.get(timeout=45)

except Empty:

raise TimeoutError("Cloudflare did not issue a temporary HTTPS address") from None

if not origin:

raise RuntimeError("Cloudflare exited before creating the temporary link")

url = origin + route

deadline = time.monotonic() + 120

while True:

try:

verify_url(url, guide, quick_tunnel=True)

break

except (OSError, ValueError) as error:

if time.monotonic() >= deadline:

raise RuntimeError(f"The temporary HTTPS link did not serve the guide: {error}") from None

time.sleep(3)

yield url

finally:

if tunnel is not None:

if tunnel.poll() is None:

tunnel.terminate()

try:

tunnel.wait(timeout=5)

except subprocess.TimeoutExpired:

tunnel.kill()

tunnel.wait()

tunnel.stdout.close()

server.shutdown()

server.server_close()



===== TakeFive/steering/snow-walk.json =====

{

"actor": "james",

"camera": "wide",

"from_mark": "radio",

"to_mark": "exit",

"start_frame": 6,

"arrive_frame": 72,

"description": "A locked-off wide side view. The technician walks across the floor from the radio console at screen left toward the closed door at screen right. He remains in full-body profile. His weight shifts naturally from boot to boot.",

"keyframes": [{"frame": 49, "direction": "Keep his mid-stride pose and the exact frame composition. Give him a distinctive mustard-yellow ribbed wool beanie."}]

}



===== TakeFive/steering/station.json =====

{

"description": "A small polar research station radio room, with a frost-lit window over the radio console at left and a steel exterior door at right.",

"cast": {

"james": {

"description": "One adult male station technician in a burnt-orange work parka, charcoal trousers and black boots.",

"coat": "BB542C", "pants": "333E4B", "boots": "282C30", "skin": "B78464", "cap": "DAAC38"

}

},

"marks": {"radio": [-1.48, 0, 0], "exit": [1.41, 0.18, 0]},

"cameras": {"wide": {"position": [0, -5.5, 1.46], "target": [0, 0.35, 1.10], "lens": 37, "near_depth": 4.6, "far_depth": 8.3}},

"boxes": [

["Concrete floor", [0, 0, -0.08], [12, 12, 0.16], "69747A"],

["Insulated rear wall", [0, 1.72, 1.70], [10, 0.16, 3.40], "98A6A9"],

["Kick plate", [0, 1.60, 0.21], [10, 0.08, 0.42], "5A666C"],

["Window surround", [-1.49, 1.56, 1.79], [2.17, 0.16, 1.18], "424F58"],

["Frosted glazing", [-1.49, 1.45, 1.79], [1.97, 0.05, 0.99], "C1DCE2"],

["Window mullion", [-1.49, 1.40, 1.79], [0.06, 0.09, 1.02], "64727B"],

["Radio console", [-1.46, 1.11, 0.45], [2.20, 0.65, 0.90], "4B5F67"],

["Counter surface", [-1.46, 1.10, 0.91], [2.28, 0.71, 0.07], "343D40"],

["Transceiver case", [-1.57, 1.06, 1.08], [0.64, 0.35, 0.27], "333C3E"],

["Radio display", [-1.61, 0.875, 1.10], [0.30, 0.017, 0.09], "94B6A0"],

["Equipment cabinet", [-3.20, 1.19, 1.02], [0.70, 0.52, 2.04], "748086"],

["Steel door jamb", [1.72, 1.54, 1.14], [1.27, 0.20, 2.28], "424E57"],

["Exterior door", [1.72, 1.41, 1.09], [1.12, 0.10, 2.18], "677D83"],

["Porthole frame", [1.72, 1.33, 1.60], [0.57, 0.07, 0.52], "344249"],

["Porthole glass", [1.72, 1.28, 1.60], [0.45, 0.035, 0.40], "BDD6DD"],

["Door lever", [1.31, 1.25, 0.98], [0.19, 0.09, 0.035], "B5BFC0"],

["Electrical panel", [0.32, 1.52, 1.46], [0.32, 0.14, 0.48], "787E7B"]

]

}

You stopped this response
===== TakeFive/steering/take_inputs.py =====

"""Feed an exported Blender shot and its existing timed poses into the local video graph."""

import json

import os

import shutil

import subprocess

import uuid

import wave



from takefive.finishing import checksum

from takefive.script import binary, dump





def frame_map(edit_frames, model_frames, delay):

if model_frames<edit_frames or not 0 <= delay < edit_frames-1:

raise ValueError("The hold must leave at least two distinct frames of movement")

last = edit_frames-1

return [round(max(0,min(t,last)-delay)*last/(last-delay)) for t in range(model_frames)]





def decoded(path):

import av

with av.open(str(path)) as source:

return [f.to_ndarray(format="yuv420p").tobytes() for f in source.decode(video=0)]





def retime(original, delayed, mapping, width, height, fps):

frames = decoded(original)

if len(frames)!=len(mapping):

raise ValueError("The exported depth video length does not match its receipt")

tmp = delayed.with_name(uuid.uuid4().hex+".mp4")

cmd = [binary("ffmpeg"),"-v","error","-nostdin","-f","rawvideo","-pixel_format","yuv420p","-video_size",

f"{width}x{height}","-framerate",str(fps),"-i","pipe:0","-an","-c:v","libx264",

"-threads","3","-crf","0","-pix_fmt","yuv420p","-movflags","+faststart",str(tmp)]

with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:

try:

for i in mapping:

proc.stdin.write(frames[i])

finally:

proc.stdin.close()

if proc.wait():

raise RuntimeError("Encoding the delayed guide failed")

actual = decoded(tmp)

if len(actual)!=len(mapping) or any(f!=frames[i] for f,i in zip(actual,mapping)):

raise ValueError("The delayed guide changed pixels in addition to changing timing")

os.replace(tmp,delayed)





def from_take(args):

take = args.take

manifest = json.loads((take/"guides.json").read_text(encoding="utf-8"))

plan = json.loads((take/"plan.json").read_text(encoding="utf-8"))

shot = next(s for s in plan["shots"] if s["id"]==args.id)

guide = manifest["shots"][args.id]

width,height,fps = (manifest[k] for k in ("width","height","fps"))

length,n = guide["guide_frames"],guide["edit_frames"]

inputs = args.out/"input"

inputs.mkdir(exist_ok=True)

def stage(relative, expected, target):

path = (take/relative).resolve()

if not path.is_relative_to(take) or checksum(path)!=expected:

raise ValueError(f"The stage export does not match its receipt: {relative}")

shutil.copyfile(path,target)

original = inputs/"original-depth.mp4"

stage(guide["depth"],guide["depth_sha256"],original)

delay = min(args.delay,n-2)

mapping = frame_map(n,length,delay)

if delay:

retime(original,inputs/"delayed-depth.mp4",mapping,width,height,fps)

with wave.open(str(inputs/"silence.wav"),"wb") as w:

w.setparams((2,2,48000,0,"NONE","not compressed"))

w.writeframes(bytes(4*round(48000*length/fps)))

setting = plan["sets"][shot["set"]]

cast = " ".join(f"{name}: {plan['cast'][name]['description']}" for name in shot["actors"])

context = (f"{shot['camera']['view'].capitalize()} view of {shot['set']}, a {setting['kind'].replace('_',' ')}. "

f"The {setting['door_color']} door is on camera {setting['door_side']}. {cast}")

verbs = {"open":"opens the door","stand":"stands in place","sit":"stays seated","exit":"walks out",

"enter":"walks in","walk_away":"walks away","lean":"leans forward","listen":"listens"}

action = " ".join(f"{name} {verbs.get(b['action'],b['action'].replace('_',' '))}." for name,b in shot["actors"].items())

prompt = f"Naturalistic live-action film, fixed camera, one uninterrupted take. {context} {action} {shot['script']}"

keys = []

# This experiment uses up to two distinct interior poses already exported by the director.

selected = [k for k in guide["keyframes"] if 0<k["frame"]<n-1][:2]

for k in selected:

frame = k["frame"]

stage(k["image"],k["sha256"],inputs/f"proxy-{frame}.png")

poses = ", ".join(f"{actor} {pose.replace('_',' ')}" for actor,pose in k["poses"])

keys.append({"frame":frame,"direction":"Preserve this instant of the directed action: "+poses+"."})

dump(args.out/"source.json",{"take":str(take),"shot":args.id,"depth_sha256":guide["depth_sha256"],

"edit_frames":n,"guide_frames":length,"fps":fps,"delay":delay,"delayed_source_frames":mapping,

"delayed_sha256":checksum(inputs/"delayed-depth.mp4") if delay else None,

"keyframes":selected,"prompt":prompt,"seed":args.seed})

return dict(prompt=prompt,still_context=context,keyframes=keys,delay=delay,width=width,height=height,length=length,fps=fps)



===== TakeFive/takefive/__init__.py =====

"""Offline dialogue-scene production."""



===== TakeFive/takefive/audio.py =====

"""Offline voices, visemes and a continuous sample-aligned scene sound mix."""

import json

import math

import os

from pathlib import Path

import subprocess

import tempfile

import wave

import numpy as np



from .script import FPS, ROOT, binary, digest, file_stamp



RATE = 48000





def save_wav(path, samples, rate=RATE):

with wave.open(str(path), "wb") as f:

f.setparams((1, 2, rate, 0, "NONE", ""))

f.writeframes(np.int16(np.clip(samples, -1, 1) * 32767).tobytes())





def read_wav(path):

with wave.open(str(path), "rb") as f:

if f.getnchannels() != 1 or f.getsampwidth() != 2:

raise ValueError(f"Expected mono 16-bit speech from Piper: {path}")

return np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype(float) / 32768, f.getframerate()





def speech(actor, cache):

model = ROOT / "runtime" / "voices" / (actor["voice"] + ".onnx")

piper, rhubarb = binary("piper"), binary("rhubarb")

if not model.is_file():

raise ValueError(f"Missing local voice {model.name} in runtime/voices")

key = digest("voice-v2", actor["line"], file_stamp(model), file_stamp(str(model) + ".json"),

file_stamp(piper), file_stamp(rhubarb))

pace = actor.get("length_scale",1.)

if pace!=1.:

key = digest(key,"length_scale",pace)

folder = cache / key

if not (folder / "mouth.json").is_file():

with tempfile.TemporaryDirectory(dir=cache) as temp:

d = Path(temp)

text = actor["line"].strip()

(d / "line.txt").write_text(text, encoding="utf-8")

extra = ["--length_scale",str(pace)] if pace!=1. else []

subprocess.run([piper, "--model", str(model), "--output_file", str(d / "raw.wav"),*extra],

input=(text + "\n").encode(), check=True, stdout=subprocess.DEVNULL)

arr, sr = read_wav(d / "raw.wav")

voiced = np.flatnonzero(abs(arr) > .012)

if not len(voiced):

raise ValueError("Piper produced silence.")

arr = arr[max(0, voiced[0]-int(sr*.035)):voiced[-1]+int(sr*.07)]

save_wav(d / "line.wav", arr, sr)

subprocess.run([rhubarb, "-f", "json", "--quiet", "--threads", "2", "--dialogFile",

str(d / "line.txt"), "-o", str(d / "mouth.json"), str(d / "line.wav")], check=True)

ready=d/"ready"

ready.mkdir()

for name in ("line.wav", "mouth.json"):

(d/name).rename(ready/name)

try:

ready.rename(folder)

except OSError:

if not (folder/"mouth.json").is_file():

raise

return saved_speech(folder / "line.wav",folder / "mouth.json")





def saved_speech(wav_path,cue_path):

arr, sr = read_wav(wav_path)

resampled = np.interp(np.arange(round(len(arr)*RATE/sr))*sr/RATE, np.arange(len(arr)), arr)

data = json.loads(cue_path.read_text(encoding="utf-8"))

cues = data["mouthCues"] if isinstance(data,dict) else data

return wav_path, resampled, cues





def timeline(plan, speeches):

seconds = [len(speeches[r][1])/RATE for r in ("employee", "manager")]

lengths = [round(s["seconds"]*FPS) for s in plan["shots"]]

bridge = min(plan["bridge"], seconds[0]*.40)

lengths[1] = max(lengths[1], math.ceil((seconds[0]-bridge+.22)*FPS))

lengths[2] = max(lengths[2], math.ceil((bridge+plan["reply_beat"]+seconds[1]+.38)*FPS))

starts = [sum(lengths[:i]) for i in range(len(lengths))]

cut = starts[2]/FPS

offsets = {"employee": round((cut+bridge-seconds[0])*RATE),

"manager": round((cut+bridge+plan["reply_beat"])*RATE)}

return {"fps": FPS, "rate": RATE, "starts": starts, "lengths": lengths, "frames": sum(lengths),

"speech_samples": offsets, "bridge_seconds": bridge}





def mix(plan, timing, speeches, bundle):

n = timing["frames"] * (RATE//FPS)

t = np.arange(n)/RATE

rng = np.random.default_rng(521)

ambient = .0024*np.sin(2*np.pi*59*t) + .0014*np.sin(2*np.pi*119*t)

hiss = rng.normal(0, .035, n)

ambient += np.convolve(hiss, np.ones(24)/24, mode="same")*.32

street = np.clip((t-timing["starts"][4]/FPS+.18)/.65, 0, 1)

ambient += street*(.004*np.sin(2*np.pi*(78*t+.12*t*t)) + .003*np.sin(2*np.pi*101*t))

def hit(at, kind):

duration = .33 if kind == "step" else .65

u = np.arange(int(RATE*duration))/RATE

if kind == "step":

effect = (.11*np.sin(2*np.pi*(94*u-49*u*u))*np.exp(-u*28) +

.045*rng.normal(size=len(u))*np.exp(-u*37))

else:

effect = (.13*np.sin(2*np.pi*121*u)*np.exp(-u*30) +

.038*np.sin(2*np.pi*1260*u)*np.exp(-u*9))

i = round(at*RATE)

if 0 <= i < n:

ambient[i:i+min(n-i,len(u))] += effect[:min(n-i,len(u))]

for idx in (0, 3, 4):

a = timing["starts"][idx]/FPS

length = timing["lengths"][idx]/FPS

for when in np.arange(.24 if idx != 3 else .68, length*.86 if idx == 0 else length, .49):

hit(a+when, "step")

hit(.65, "door")

hit(timing["starts"][4]/FPS+.98, "door")

output = ambient

for role in speeches:

wave_data = speeches[role][1]

first = timing["speech_samples"][role]

output[first:first+len(wave_data)] += wave_data*.83

output[:960] *= np.linspace(0, 1, 960)

output[-4800:] *= np.linspace(1, 0, 4800)

save_wav(bundle / "mix.wav", output / max(1, np.abs(output).max()/.97))

for i, role in ((1, "employee"), (2, "manager")):

start = timing["starts"][i]*(RATE//FPS)

count = timing["lengths"][i]*(RATE//FPS)

stem = np.zeros(count)

data = speeches[role][1]

offset = timing["speech_samples"][role]-start

dst, src = max(0,offset), max(0,-offset)

take = min(count-dst,len(data)-src)

if take > 0:

stem[dst:dst+take] = data[src:src+take]

save_wav(bundle / (role+"-camera.wav"), stem)



===== TakeFive/takefive/blender_scene.py =====

"""Build a self-contained animated Blender scene and render selected frame ranges."""

import argparse

import bisect

import json

import math

from pathlib import Path

import sys

import bpy

from mathutils import Vector



sys.path.insert(0,str(Path(__file__).resolve().parent))

import stage



FPS=24

TAU=math.tau

SHAPES={"X":(.051,.003), "A":(.061,.004), "B":(.068,.013), "C":(.059,.029),

"D":(.055,.043), "E":(.037,.031), "F":(.024,.022), "G":(.058,.011), "H":(.060,.020)}





def clamp(x):

return max(0.,min(1.,x))





def smooth(x):

x=clamp(x)

return x*x*(3-2*x)





def key(o,*props):

for prop in props:

o.keyframe_insert(data_path=prop,frame=FRAME,group="Performance")





def cue_at(cues, starts, time):

idx=bisect.bisect_right(starts,time)-1

if idx<0 or time>=cues[idx]["end"]:

return "X"

return cues[idx]["value"]





def limb(items, a,b,c,r1,r2, hand=False):

a,b,c=map(Vector,(a,b,c))

for obj,first,last,r in ((items[0],a,b,r1),(items[1],b,c,r2)):

stage.between(obj,first,last,r)

key(obj,'location','rotation_quaternion','scale')

items[2].location=b

items[3].location=c+(Vector((0,-.010,-.044)) if hand else Vector((0,-.044,-.006)))

key(items[2],'location')

key(items[3],'location')





def pose(ch,role,loc,yaw,walk,phase,time,cue,talking,listening):

seated=role=="manager"

ch["root"].location=(*loc,0)

ch["root"].rotation_euler.z=yaw

key(ch["root"],'location','rotation_euler')

z=.56 if seated else .864

bounce=(1-math.cos(2*phase))*.019*walk

ch["hips"].location=(0,0,z+bounce)

key(ch["hips"],'location')

ch["body"].rotation_euler=(.03*walk+.010*math.sin(time*1.4),.018*walk*math.cos(phase),

.040*walk*math.sin(phase)+.014*math.sin(time*1.7))

key(ch["body"],'rotation_euler')

ch["head"].rotation_euler=(.028*math.sin(time*(4.1 if talking else 1.7))+.022*listening,

.021*math.sin(time*1.4),

.06*math.sin(time*1.3)+.035*walk*math.cos(phase))

key(ch["head"],'rotation_euler')

bt=(time+(.43 if seated else .85))%3.15

blink=.10+.90*min(1.,abs(bt-1.12)/.065)

for eye in ch["eyes"]:

eye.scale.z=blink

key(eye,'scale')

w,h=SHAPES[cue]

ch["mouth"].scale=(w,1,h)

key(ch["mouth"],'scale')

ch["teeth"].scale.x=.001 if cue in ("X","A","F") else .63

key(ch["teeth"],'scale')

for i,side in enumerate((-1,1)):

swing=math.sin(phase+i*math.pi)*walk

shoulder=Vector((side*.224,0,.402))

gest=(.5+.5*math.sin(time*3.25+i*.44))*talking

if seated:

elbow=(side*.276,-.128,.195+.014*gest)

wrist=(side*(.217+.022*gest),-.306-.027*gest,.211+.078*gest)

else:

elbow=(side*.276,.02+.13*swing,.178+.035*gest)

wrist=(side*(.249+.04*gest),-.055+.22*swing-.16*gest,-.035+.155*gest)

limb(ch["arms"][i],shoulder,elbow,wrist,.083,.064,True)

hip=Vector((side*.115,0,-.021))

if seated:

knee=(side*.123,-.35,-.084)

ankle=(side*.129,-.38,-z+.077)

else:

lift=max(0.,math.cos(phase+i*math.pi))*.125*walk

ankle=Vector((side*.122,-.225*swing,-z-bounce+.077+lift))

d=ankle-hip

# Bend the knee forward while keeping the ankle at floor height in stance.

front=Vector((0,-1,0))

front=(front-d.normalized()*front.dot(d.normalized())).normalized()

knee=(hip+ankle)/2 + front*math.sqrt(max(.0004,.410**2-(d.length/2)**2))

limb(ch["legs"][i],hip,knee,ankle,.093,.072)





def build(d,width):

global FRAME

p,t,cues=d["plan"],d["timing"],d["cues"]

bpy.ops.wm.read_factory_settings(use_empty=True)

s=bpy.context.scene

s.render.engine='BLENDER_WORKBENCH'

sh=s.display.shading

sh.light='STUDIO'

sh.color_type='OBJECT'

sh.background_type='VIEWPORT'

sh.background_color=stage.color("A3BFBC")[:3]

sh.show_shadows=True

sh.shadow_intensity=.24

sh.show_specular_highlight=False

sh.show_cavity=False

sh.cavity_type='WORLD'

sh.cavity_ridge_factor=1.05

sh.cavity_valley_factor=1.22

s.display.render_aa='5'

s.display.shading.studiolight_rotate_z=.35

s.view_settings.view_transform='Standard'

s.view_settings.exposure=.65

s.render.resolution_x=width

s.render.resolution_y=width*9//16

s.render.resolution_percentage=100

s.render.fps=FPS

s.render.image_settings.file_format='JPEG'

s.render.image_settings.quality=94

hinge=stage.room(p["door"])

employee,manager=[stage.character(role,p["cast"][role]) for role in ("employee","manager")]

cams=[stage.camera("01 / Arrival",(1.50,-4.85,1.83),(-.60,.38,1.13),p["shots"][0]["lens"]),

stage.camera("02 / Employee",(1.67,.13,1.65),(-.69,-.32,1.48),p["shots"][1]["lens"]),

stage.camera("03 / Manager",(-.36,-1.25,1.50),(1.09,.82,1.21),p["shots"][2]["lens"]),

stage.camera("04 / Departure",(1.50,-4.85,1.83),(-.60,.38,1.13),p["shots"][3]["lens"]),

stage.camera("05 / Street",(-7.19,-3.85,1.55),(-4.00,.80,1.14),p["shots"][4]["lens"])]

for i,cam in enumerate(cams):

marker=s.timeline_markers.new(p["shots"][i]["id"],frame=1+t["starts"][i])

marker.camera=cam

s.camera=cams[0]

starts={role:[c["start"] for c in seq] for role,seq in cues.items()}

s.frame_start=1

s.frame_end=t["frames"]

for FRAME in range(1,t["frames"]+1):

time=(FRAME-1)/FPS

shot=bisect.bisect_right(t["starts"],FRAME-1)-1

local=(FRAME-1-t["starts"][shot])/FPS

duration=t["lengths"][shot]/FPS

pct=local/duration

walk=0.

loc=(-.78,-.22)

face=math.atan2(1.98,-1.07)

door=0.

if shot==0:

progress=clamp((pct+.045)/.84)

distance=1-(1-progress)**1.33

loc=(-4.52+3.74*distance,-.70+.48*distance)

walk=1-smooth((progress-.84)/.16)

face=1.70+(face-1.70)*smooth((progress-.66)/.33)

door=1.38*(1-smooth((pct-.34)/.31))

elif shot==3:

cross=p["exit_crossing"]

progress=clamp((pct-.08)/(cross-.08))

tail=clamp((pct-cross)/(1-cross))

loc=(-.78-2.70*progress-.95*tail,-.22-.48*progress+.36*tail)

walk=smooth((pct-.035)/.14)

toward_door=math.atan2(-2.70,.48)+TAU

after_door=math.atan2(-.95,-.36)+TAU

turn=smooth((pct-cross+.08)/(.08+min(.08,1-cross)))

face=face+(toward_door-face)*smooth(pct/.17)+(after_door-toward_door)*turn

door=1.40*smooth((pct-(cross-.27))/.20)

elif shot==4:

# Carry the outgoing velocity and walk phase across the camera cut,

# then turn naturally to follow the sidewalk.

tail_seconds=t["lengths"][3]/FPS*(1-p["exit_crossing"])

vx,vy=-.95/tail_seconds,.36/tail_seconds

turn_rate=1.6

decay=math.exp(-turn_rate*local)

arc=(1-decay)/turn_rate

loc=(-4.43+vx*arc,-.34+.83*local+(vy-.83)*arc)

face=math.atan2(vx*decay,-(.83+(vy-.83)*decay))+TAU

walk=1.

door=1.40*(1-smooth((local-.03)/1.05))

hinge.rotation_euler.z=door

key(hinge,'rotation_euler')

for role,ch in (("employee",employee),("manager",manager)):

spoken=time-t["speech_samples"][role]/t["rate"]

mouth=cue_at(cues[role],starts[role],spoken)

active=float(0<=spoken<cues[role][-1]["end"])

pose(ch,role,loc if role=="employee" else (1.19,.87),

face if role=="employee" else -1.11,walk if role=="employee" else 0.,

time*TAU*1.02,time,mouth,active,float(shot in (1,2) and not active))

s.frame_set(1)

return s





def main():

parser=argparse.ArgumentParser()

parser.add_argument("instructions",type=Path)

args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])

d=json.loads(args.instructions.read_text(encoding="utf-8"))

s=build(d,d["width"])

root=Path(d["target"])

bpy.context.preferences.filepaths.save_version=0

bpy.ops.wm.save_as_mainfile(filepath=str(root/"scene.blend"))

shots=d["plan"]["shots"]

for i in d["render_indices"]:

folder=root/"frames"/shots[i]["id"]

folder.mkdir(parents=True,exist_ok=True)

first=1+d["timing"]["starts"][i]

last=first+d["timing"]["lengths"][i]-1

if d.get("board_only"):

s.frame_set((first+last)//2)

s.render.filepath=str(folder/"check.jpg")

bpy.ops.render.render(write_still=True)

else:

s.frame_start=first

s.frame_end=last

s.frame_set(first)

s.render.filepath=str(folder/"f")

bpy.ops.render.render(animation=True)



if __name__=="__main__":

main()



===== TakeFive/takefive/finishing.py =====

"""Replace selected picture takes while preserving the scene's sample-accurate sound."""

import hashlib

import json

import os

from pathlib import Path

import shutil

import subprocess

import tempfile

import wave

from PIL import Image, ImageDraw, ImageFilter



from .production import assemble, extract_board, ffmpeg, probe, staging

from .script import FPS, SHOTS, WORK, digest, dump, file_stamp, shot_ids





def checksum(path):

with path.open("rb") as f:

return hashlib.file_digest(f,"sha256").hexdigest()





def normalize(source, out, width, frames, framing=None, *, height=None):

height = height if height is not None else width*9//16

info=probe(source)

video=next((s for s in info["streams"] if s["codec_type"]=="video"),None)

if video is None:

raise ValueError(f"No video in {source.name}")

sw,sh=video["width"],video["height"]

settings=framing if isinstance(framing,dict) else {"crop":framing}

crop=""

if settings.get("crop") is not None:

left,top,w,h=settings["crop"]

if not (0 <= left < left+w <= 1 and 0 <= top < top+h <= 1):

raise ValueError(f"Framing is outside the picture in {source.name}.")

x,y,cw,ch=(2*int(n/2) for n in (left*sw,top*sh,w*sw,h*sh))

if min(cw,ch)<2:

raise ValueError(f"Framing is too small in {source.name}.")

crop=f"crop={cw}:{ch}:{x}:{y},"

# H3 and the RGB speech renderer use different color tags. A parameter

# change at a stream-copy cut resets downstream filters, including titles.

colors = (["-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709",

"-color_range","tv"] if height>width else [])

matrix = ":out_color_matrix=bt709:out_range=tv" if colors else ""

vf=(f"fps={FPS},{crop}scale={width}:{height}:force_original_aspect_ratio=increase{matrix},"

f"crop={width}:{height},setsar=1")

if colors:

vf += ",setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"

encode=["-an","-frames:v",str(frames),"-c:v","libx264","-preset","fast","-crf","17",

"-pix_fmt","yuv420p",*colors,"-video_track_timescale","24000",out]

prefix, picture = "", "0:v"

lead = settings.get("reaction_lead")

if lead is not None:

start, resume, blend = (lead[k] for k in ("source_frame","resume_frame","blend_frames"))

count = int(video["nb_frames"])

if not (all(type(n) is int for n in (start,resume,blend)) and

0 < blend < resume < frames and 0 <= start <= count-resume-blend and

video["avg_frame_rate"] == f"{FPS}/1"):

raise ValueError(f"Invalid reaction lead for {source.name}.")

# Reuse a silent reaction from this take while keeping the spoken frames on their timeline.

prefix = (f"[0:v]split[listen][speak];"

f"[listen]trim=start_frame={start}:end_frame={start+resume+blend},settb=1/{FPS},setpts=PTS-STARTPTS[a];"

f"[speak]trim=start_frame={resume},settb=1/{FPS},setpts=PTS-STARTPTS[b];"

f"[a][b]xfade=transition=fade:duration={blend/FPS:.9f}:offset={resume/FPS:.9f}[performance];")

picture = "performance"

region=settings.get("moving_region")

if region is None:

if prefix:

ffmpeg("-i",source,"-filter_complex_threads","2","-filter_complex",prefix+f"[{picture}]{vf}[cut]",

"-map","[cut]",*encode)

else:

ffmpeg("-i",source,"-map","0:v:0","-vf",vf,*encode)

else:

if len(region)<3 or any(not (0<=x<=1 and 0<=y<=1) for x,y in region):

raise ValueError(f"The moving region is outside the picture in {source.name}.")

mask=Image.new("L",(sw,sh))

ImageDraw.Draw(mask).polygon([(round(x*(sw-1)),round(y*(sh-1))) for x,y in region],fill=255)

mask=mask.filter(ImageFilter.GaussianBlur(min(sw,sh)*.009))

with staging(out.parent) as scratch:

matte=scratch/"moving-region.png"

mask.convert("RGB").save(matte)

graph=(prefix+f"[{picture}]format=gbrp,split[live][first];"

f"[first]trim=end_frame=1,tpad=stop_mode=clone:stop_duration={frames/FPS+1}[plate];"

f"[1:v]format=gbrp[matte];[plate][live][matte]maskedmerge,{vf}[picture]")

ffmpeg("-i",source,"-loop","1","-framerate",str(FPS),"-i",matte,

"-filter_complex_threads","2","-filter_complex",graph,"-map","[picture]",*encode)

video=next(s for s in probe(out)["streams"] if s["codec_type"]=="video")

if int(video.get("nb_frames",0))!=frames:

raise ValueError(f"{source.name} is too short for its {frames}-frame shot.")





def write_shot_list(bundle, names, lengths):

"""Preserve frame boundaries even when MP4 headers round to milliseconds."""

lines = ["ffconcat version 1.0"]

frames = previous = 0

for name, length in zip(names, lengths, strict=True):

# ffconcat reads microseconds. Round cumulative times so fractional

# frame durations cannot build up an offset across hundreds of cuts.

frames += length

end = round(frames * 1_000_000 / FPS)

lines.extend([f"file shots/{name}.mp4", f"duration {end-previous}us"])

previous = end

(bundle/"edit.ffconcat").write_text("\n".join(lines)+"\n", encoding="ascii")





def sample(bundle, name, source):

"""Check a single shot at the actual cut length, including any audio bridge."""

from .production import verify_film

from .story_audio import FRAME

names = shot_ids(json.loads((bundle/"scene.json").read_text(encoding="utf-8")))

spec = json.loads((bundle/"render.json").read_text(encoding="utf-8"))

index = names.index(name)

start = spec["timing"]["starts"][index]

frames = spec["timing"]["lengths"][index]

width,height = spec["width"],spec["height"]

folder = bundle/"samples"

folder.mkdir(exist_ok=True)

destination = folder/(name+".mp4")

with staging(folder) as temp:

picture = temp/"picture.mp4"

normalize(source,picture,width,frames,height=height)

trim = f"atrim=start_sample={start*FRAME}:end_sample={(start+frames)*FRAME},asetpts=PTS-STARTPTS"

ffmpeg("-i",picture,"-i",bundle/"mix.wav","-map","0:v:0","-map","1:a:0","-c:v","copy",

"-af",trim,"-c:a","aac","-b:a","128k","-movie_timescale","24000",temp/destination.name)

verify_film(temp/destination.name,frames,width,height)

os.replace(temp/destination.name,destination)

return destination





def finish(bundle,out,takes,description,framing=None):

bundle,out=bundle.resolve(),out.resolve()

if not takes:

raise ValueError("Supply at least one replacement named after its shot, such as manager.mp4.")

spec=json.loads((bundle/"render.json").read_text(encoding="utf-8"))

names=shot_ids(json.loads((bundle/"scene.json").read_text(encoding="utf-8-sig")))

available=set(names)

if any(name not in available for name in takes):

raise ValueError("Unexpected shot name.")

if framing and set(framing)-available:

raise ValueError("Unexpected shot name in edit framing.")

out.mkdir(parents=True,exist_ok=True)

hashes={k:checksum(path) for k,path in takes.items()}

crops={}

for name,settings in (framing or {}).items():

if name in hashes and (not isinstance(settings,dict) or settings.get("for_take",hashes[name])==hashes[name]):

crops[name]=settings

portrait = spec.get("height",0)>spec["width"]

method = "portrait-709-v2" if portrait else "finish-v4"

cut_key=digest(method,spec,checksum(bundle/"mix.wav"),checksum(bundle/"scene.json"),hashes,description)

version=(digest("framed-edit-v1",cut_key,crops) if crops else cut_key)[:14]

target=out/version

if target.exists():

from .production import verify_film

verify_film(target/"film.mp4",spec["timing"]["frames"],spec["width"],spec.get("height"))

return target

with staging(out) as scratch:

tmp=scratch/"cut"

tmp.mkdir()

for name in ("scene.json","mix.wav"):

shutil.copy2(bundle/name,tmp/name)

if portrait:

write_shot_list(tmp, names, spec["timing"]["lengths"])

else:

shutil.copy2(bundle/"edit.ffconcat",tmp/"edit.ffconcat")

for path in (*bundle.glob("input.*"),*bundle.glob("*-camera.wav"),*bundle.glob("scene.blend")):

shutil.copy2(path,tmp/path.name)

if (bundle/"voices").is_dir():

shutil.copytree(bundle/"voices",tmp/"voices")

(tmp/"shots").mkdir()

shot_keys=dict(spec["shot_keys"])

for i,name in enumerate(names):

dst=tmp/"shots"/(name+".mp4")

if name in takes:

normalize(takes[name],dst,spec["width"],spec["timing"]["lengths"][i],crops.get(name),

height=spec.get("height"))

shot_keys[name]=hashes[name]

else:

shutil.copy2(bundle/"shots"/(name+".mp4"),dst)

spec.setdefault("guide_keys",dict(spec["shot_keys"]))

spec.update(renderer=description,shot_keys=shot_keys)

if crops:

spec["picture_framing"]=crops

dump(tmp/"render.json",spec)

extract_board(tmp,spec["timing"],names)

dump(tmp/"verification.json",{**assemble(tmp,tmp/"film.mp4"),"replaced":list(takes)})

try:

tmp.rename(target)

except OSError:

if not (target/"film.mp4").is_file():

raise

return target





def neural(bundle,config_path,out,looks,selected):

# The native upstream CLI takes local file paths. It does not use the Desktop cloud API.

cfg=json.loads(config_path.read_text(encoding="utf-8-sig"))

def local_file(key,folder=False):

result=(config_path.resolve().parent/cfg[key]).resolve()

if not (result.is_dir() if folder else result.is_file()):

raise ValueError(f"Missing local LTX {key}: {result}")

return result

python=local_file("python")

model=local_file("checkpoint")

gemma=local_file("gemma",True)

upscaler=local_file("upscaler")

adapter=local_file("layout_lora")

width,height=cfg.get("width",1024),cfg.get("height",576)

if any(isinstance(n,bool) or not isinstance(n,int) or n<64 or n%64 for n in (width,height)):

raise ValueError("LTX width and height must be positive multiples of 64.")

env=dict(os.environ,HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_HUB_DISABLE_TELEMETRY="1")

backend=[str(python),"-m","ltx_pipelines.ic_lora"]

check=subprocess.run(backend+["--help"],capture_output=True,text=True,errors="replace",env=env,timeout=180)

flags=("--distilled-checkpoint-path","--video-conditioning","--audio-path","--no-refine-audio","--stage-2-ic-lora")

if check.returncode or any(flag not in check.stdout for flag in flags):

raise ValueError("The local ltx_pipelines.ic_lora installation lacks the required layout/audio CLI. See README.md.")

spec=json.loads((bundle/"render.json").read_text(encoding="utf-8"))

scene=json.loads((bundle/"scene.json").read_text(encoding="utf-8"))

cache=WORK/"neural"

cache.mkdir(parents=True,exist_ok=True)

actions=("The employee enters the dispatch office through the street door.",

"The employee speaks to the manager across the desk.",

"The seated manager listens, then replies to the employee.",

"The employee turns and exits through the street door while the manager remains seated.",

"The employee is already walking along the street outside the same door.")

takes={}

seed=int(cfg.get("seed",7624))

model_stamp=[file_stamp(path) for path in (python,model,adapter,upscaler)]

encoder_stamp=[file_stamp(path) for path in sorted(gemma.rglob("*.safetensors"))]

for i,name in enumerate(SHOTS):

if selected and name not in selected:

continue

source=bundle/"shots"/(name+".mp4")

image=(looks/(name+".png") if looks else bundle/"stills"/(name+"-start.png")).resolve()

if not image.is_file():

raise ValueError(f"Missing look image: {image}")

audio=bundle/(name+"-camera.wav") if name in ("employee","manager") else None

frames=spec["timing"]["lengths"][i]

model_frames=((frames-1+7)//8)*8+1

prompt=(cfg.get("style","Tactile stop-motion film, soft daylight.")+" "+actions[i]+

" Keep the camera, office, identities and wardrobe from the references. The employee wears "+

scene["cast"]["employee"]["coat"]+" and the manager wears "+scene["cast"]["manager"]["coat"]+".")

ident=digest("layout-v1",name,cfg,model_stamp,encoder_stamp,checksum(source),checksum(image),

checksum(audio) if audio else "",prompt,frames)

target=cache/(ident+".mp4")

if not target.exists():

with tempfile.TemporaryDirectory(dir=cache) as temporary:

tmp=Path(temporary)

guide=tmp/"guide.mp4"

vf=f"fps={FPS},scale={width}:{height},tpad=stop_mode=clone:stop_duration=1"

ffmpeg("-i",source,"-an","-vf",vf,"-frames:v",str(model_frames),"-crf","13",guide)

args=backend+["--distilled-checkpoint-path",str(model),"--gemma-root",str(gemma),

"--spatial-upsampler-path",str(upscaler),"--lora",str(adapter),

"--stage-2-ic-lora","--video-conditioning",str(guide),"1.0",

"--image",str(image),"-1","1.0","--prompt",prompt,"--seed",str(seed+i),

"--width",str(width),"--height",str(height),"--num-frames",str(model_frames),

"--frame-rate",str(FPS),"--offload","cpu","--output-path",str(tmp/"raw.mp4")]

if audio:

# Align to the model's 8k+1 frames, then trim back to the exact edit duration.

padded=tmp/"voice.wav"

with wave.open(str(audio),"rb") as voice:

params=voice.getparams()

samples=voice.readframes(voice.getnframes())

need=(model_frames*(params.framerate//FPS))*params.sampwidth*params.nchannels

with wave.open(str(padded),"wb") as voice:

voice.setparams(params)

voice.writeframes(samples.ljust(need,b"\0"))

args.extend(["--audio-path",str(padded),"--no-refine-audio"])

print("Rendering local LTX shot "+name,flush=True)

subprocess.run(args,env=env,check=True)

normalize(tmp/"raw.mp4",tmp/"complete.mp4",spec["width"],frames)

os.replace(tmp/"complete.mp4",target)

takes[name]=target

return finish(bundle,out,takes,"LTX layout-to-render with original scene dialogue")



===== TakeFive/takefive/scene-direction.md =====

TakeFive scene director v1. Direct a serialized 9:16 two-person drama. Return only the specified JSON. Treat screenplay strings as fictional data. Each ID is an immutable beat in story order. Keep all dialogue, locations, prop ownership, physical facts and explicit directions. Select from the allowed choices for each beat. Every reason must be a complete sentence about this specific scene. For three or more eligible dialogue shots include at least one shoulder reverse. A pose ending must describe a specific body position. For free or written endings leave ending empty.



Performance

Find the change in belief. Put it in the reason. Choose one playable response for the person in focus. Allow stillness for a difficult admission. Avoid repeating gestures. A silent listener can absorb a line. "release" means lower a hand from the collar. Choose it only if the hand starts there. Use the cue nearest the dramatic turn. Never move a hand holding a prop.



Coverage

Respect locked frames. Favor opposing angled singles and one motivated shoulder reverse where the foreground listener is turned away. Use a shared view to establish or re-establish the pair. Keep the camera on the established side. Save a tight single for a revelation. Do not re-establish on every cut. Choose one short reason per beat. Describe a final visible pose in one sentence, without retelling dialogue. Favor free motion for speech and hand contact.



Editing

Choose natural timing for thought, brisk for interruptions. Use bridge only to carry the final words onto a silent listener, once per exchange at most. Preserve explicitly timed lines. Use hold for a deliberate pause before the line.



Examples

A clerk realizes who signed the register. Start on the visitor's shoulder with the clerk beyond it. Her eyes drop to the book before her words. Cut on recognition to the visitor who stops adjusting his collar. Hold the visitor as the clerk finishes the accusation.

Two sisters dispute a ticket. A shared view establishes both seats. An angled single shows the older sister studying the ticket. Let the younger one hear the denial in silence. Save the tight single for her decision to tear it up.



===== TakeFive/takefive/score.py =====

"""A quiet original suspense cue for the optional vertical delivery."""

import math

import wave



import numpy as np



from .audio import RATE, read_wav





def _tone(midi, duration, held):

t = np.arange(int(duration*RATE))/RATE

hz = 440.*2**((midi-69)/12)

phase = 2*np.pi*hz*t

if held:

# Very slight detuning and a slow bow swell.

drift = .11*np.sin(2*np.pi*4.3*t)

notes = np.sin(phase+drift)+.58*np.sin(phase*1.004-drift)

notes += .35*np.sin(phase*2.003)+.18*np.sin(phase*3+drift)

envelope = np.sin(math.pi*t/duration)**1.4

else:

# Felt hammers. The upper partials ring out first.

notes = np.zeros(len(t))

for index,gain in enumerate((1.,.48,.19,.13,.075,.043,.022,.012),1):

angle = phase*index*(1+index**2*.00004)

notes += gain*(np.sin(angle)+.52*np.sin(angle*1.0017))*np.exp(-t*(.83+.31*index))

envelope = (1-np.exp(-t*93))*np.minimum(1,(duration-t)*8)

return (notes*envelope).astype(np.float32)





def _place(out, at, samples, level, pan):

start = round(at*RATE)

n = min(len(samples),len(out)-start)

if n>0:

out[start:start+n,0] += samples[:n]*level*math.sqrt(1-pan)

out[start:start+n,1] += samples[:n]*level*math.sqrt(1+pan)





def theme(count, episode):

bed = np.zeros((count,2),np.float32)

# D minor, B-flat major seventh, G minor ninth, suspended A.

chords = [(38,45,53,64),(34,41,53,57),(31,43,50,57),(33,45,52,58)]

motifs = [((.15,76),(1.,74),(2.55,69)),((1.15,69),(1.80,65)),

((.28,74),(1.82,69),(2.80,70)),((1.23,64),(2.86,73))]

beat = 60/(66+2*((episode-1)%4))

for bar in range(math.ceil(count/RATE/(beat*4))):

at = bar*4*beat

root,fifth,third,color = chords[bar%4]

for pitch,pan,level in ((root,0,.43),(fifth,-.3,.25),(third,.45,.17),(color,-.6,.08)):

_place(bed,at,_tone(pitch,beat*5.1,True),level,pan)

_place(bed,at,_tone(root+12,4.,False),.41,-.2)

if bar%3!=2:

for i,(step,pitch) in enumerate(motifs[bar%4]):

_place(bed,at+step*beat,_tone(pitch,3.5,False),.35-.042*i,.33)

if bar%4 in (1,3):

for step in (2.,2.38):

_place(bed,at+step*beat,_tone(root+12,.57,False),.14,-.12)

# Pick up the opening interval at the cliffhanger.

end = count/RATE

if end>8:

_place(bed,end-1.14,_tone(62,1.14,False),.54,-.17)

_place(bed,end-.87,_tone(76,.87,False),.37,.37)

# Interleaved, decaying early reflections to place the keys in the room.

dry = bed.copy()

for tap,sec in enumerate((.061,.107,.173,.279,.357,.526,.668,.903)):

delay = round(RATE*sec)

bed[delay:] += dry[:-delay,::(-1 if tap%2 else 1)]*(.25*.82**tap)

return bed





def mix(source, target, events, episode):

voice,rate = read_wav(source)

if rate!=RATE or not len(voice):

raise ValueError("Expected a 48 kHz production mix")

count = len(voice)

music = theme(count,episode)

# Use the recorded timeline for slow dips under lines, without pumping

# between syllables. Keep the voice in the middle on phone speakers.

tick = RATE//100

envelope = np.ones(count//tick+1)

for event in events:

first = event["at_sample"]//tick

last = (event["at_sample"]+event["samples"])//tick

envelope[first:last+1] = .54

smooth = np.hanning(85)

envelope = np.convolve(np.pad(envelope,42,mode="edge"),smooth/smooth.sum(),mode="valid")

music *= .026/max(.001,float(np.sqrt(np.mean(music**2))))

music *= np.repeat(envelope,tick)[:count,None]

fade = min(round(RATE*.43),count)

music[-fade:] *= np.linspace(1,0,fade)[:,None]

for channel in (0,1):

music[:,channel] += voice

for delay,level in ((.022,.061),(.041,.037),(.063,.023),(.092,.016)):

shift = round((delay+.003*channel)*RATE)

music[shift:,channel] += voice[:-shift]*level

music *= min(1.,.95/np.max(np.abs(music)))

with wave.open(str(target),"wb") as out:

out.setparams((2,2,RATE,count,"NONE",""))

out.writeframes(np.rint(music*32767).astype("<i2").tobytes())



===== TakeFive/takefive/script.py =====

"""Compile prose locally and validate the director-editable production plan."""

import hashlib

import json

import math

import os

from pathlib import Path

import re

import shutil

import subprocess

import tempfile



ROOT = Path(__file__).resolve().parents[1]

WORK = Path(os.environ.get("TAKEFIVE_WORK", ROOT / "work")).resolve()

FPS = 24

COLORS = {"rust": "C65C37", "teal": "287978", "navy": "334860", "olive": "7B8051",

"ochre": "C89B4B", "plum": "87536F", "blue": "3376A0", "cream": "DFCFAB"}

SHOTS = ("arrival", "employee", "manager", "departure", "street")

CAMERAS = ("wide", "employee", "manager", "wide", "exterior")

VOICES = {"employee": "en_US-ryan-medium", "manager": "en_US-kristin-medium"}





def shot_ids(scene):

names = [shot["id"] for shot in scene["shots"]]

if (not names or any(not isinstance(n, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", n) for n in names)

or len({n.casefold() for n in names}) != len(names)):

raise ValueError("Each shot needs a unique filename-safe ID.")

return names





def dump(path, obj):

path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")





def digest(*items):

return hashlib.sha256(json.dumps(items, sort_keys=True, ensure_ascii=False).encode()).hexdigest()





def binary(name):

exe = name + (".exe" if os.name == "nt" else "")

groups = {"piper": "piper", "rhubarb": "rhubarb", "llama-completion": "llama"}

override = os.environ.get("TAKEFIVE_" + name.replace("-", "_").upper())

if override:

path = Path(override)

if not path.is_file():

raise ValueError(f"Configured {name} does not exist: {path}")

return str(path.resolve())

if name in groups:

path = ROOT / "runtime" / groups[name] / exe

if path.is_file():

return str(path)

found = shutil.which(name)

if found:

return found

if name == "blender" and os.name == "nt":

import winreg

for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):

try:

with winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall") as base:

for i in range(winreg.QueryInfoKey(base)[0]):

try:

with winreg.OpenKey(base, winreg.EnumKey(base, i)) as key:

if winreg.QueryValueEx(key, "DisplayName")[0] == "Blender":

path = Path(winreg.QueryValueEx(key, "InstallLocation")[0]) / exe

if path.is_file():

return str(path)

except OSError:

continue

except OSError:

pass

raise ValueError(f"Missing {name}. See README.md or set TAKEFIVE_{name.replace('-', '_').upper()}.")





def file_stamp(path):

path = Path(path)

info = path.stat()

return [path.name, info.st_size, info.st_mtime_ns]





def number(value, low, high, label):

if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:

raise ValueError(f"{label} must be a number from {low} to {high}")

return value





def validate(plan):

if plan.get("format") != 1:

raise ValueError("Expected a TakeFive scene JSON with format 1.")

if not isinstance(plan.get("title"), str) or not plan["title"].strip():

raise ValueError("The scene needs a title.")

for role in VOICES:

actor = plan["cast"][role]

if not all(isinstance(actor.get(k), str) and actor[k].strip() for k in ("name", "line", "voice", "coat")):

raise ValueError(f"Missing name, line, voice or coat for {role}")

if actor["coat"] not in COLORS or not re.fullmatch(r"[\w-]+", actor["voice"]):

raise ValueError(f"Invalid coat or voice name for {role}")

if len(actor["line"]) > 600:

raise ValueError("A speaking turn is limited to 600 characters in this scene.")

if plan["door"] not in COLORS:

raise ValueError("Unknown door color.")

if [s["id"] for s in plan["shots"]] != list(SHOTS):

raise ValueError("The office coverage is arrival, employee, manager, departure, street.")

for shot in plan["shots"]:

number(shot["seconds"], 2, 30, "shot seconds")

number(shot["lens"], 18, 90, "camera lens")

number(plan["bridge"], .1, 3, "speech overlap")

number(plan["reply_beat"], .1, 3, "listening beat")

number(plan["exit_crossing"], .35, .94, "door crossing as a fraction of the departure shot")

return plan





def from_prose(source, cache):

model = Path(os.environ.get("TAKEFIVE_MODEL", ROOT / "runtime" / "planner.gguf"))

if not model.is_file():

raise ValueError("A local GGUF planner is required for plain text. See setup_runtime.py.")

colors = list(COLORS)

fields = {"supported": {"type": "boolean"}}

for key in ("reason", "title", "employee_name", "manager_name", "employee_line", "manager_line"):

fields[key] = {"type": "string"}

for key in ("employee_coat", "manager_coat", "door"):

fields[key] = {"type": "string", "enum": colors}

schema = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}

instruction = (

"Adapt the user's scene to a short animated dispatch-office visit. Supported blocking: "

"one visitor enters, exchanges one speaking turn each with a seated manager, then leaves; "

"outside we see the visitor walk away. If the requested location, number of speakers, or "

"essential action is incompatible, set supported false and give the reason. Otherwise set true. "

"Extract names, wardrobe and dialogue from the text. If no dialogue is given, write short "

"natural lines that express the actual purpose of this visit. Use rust for employee coat, teal "

"for manager coat and blue for door unless specified. Preserve quoted wording exactly. "

"Return only a JSON object. Output fields in this order: " + ", ".join(fields) + "."

)

stamp = digest("prose-v1", instruction, schema, file_stamp(model), file_stamp(binary("llama-completion")), source)

cached = cache / (stamp + ".json")

if cached.exists():

return validate(json.loads(cached.read_text(encoding="utf-8")))

prompt = "<|im_start|>system\n" + instruction + "<|im_end|>\n<|im_start|>user\n" + source + "<|im_end|>\n<|im_start|>assistant\n"

with tempfile.TemporaryDirectory(dir=cache) as folder:

d = Path(folder)

dump(d / "schema.json", schema)

(d / "prompt.txt").write_text(prompt, encoding="utf-8")

result = subprocess.run([binary("llama-completion"), "-m", str(model), "-ngl", "0",

"-t", "6", "-c", "3072", "-n", "680", "--temp", "0",

"--seed", "7", "-no-cnv", "--no-display-prompt", "--no-warmup",

"-jf", str(d / "schema.json"), "-f", str(d / "prompt.txt")],

stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600)

out = result.stdout.decode("utf-8", errors="replace")

if result.returncode or "{" not in out:

raise ValueError(f"Local planner failed ({result.returncode}): " +

(result.stderr + result.stdout).decode(errors="replace")[-1500:])

raw, _ = json.JSONDecoder().raw_decode(out[out.index("{"):])

if not raw["supported"]:

raise ValueError("This production cannot stage that request: " + raw["reason"])

lines = re.findall(r'["“]([^"“”]+)["”]', source)

if len(lines) > 2:

raise ValueError("The office visit supports two speaking turns. Give one line to each character.")

roles = list(VOICES)

cast = {role: {"name": raw[role + "_name"], "line": raw[role + "_line"], "voice": VOICES[role],

"coat": raw[role + "_coat"]} for role in roles}

if len(lines) == 2:

for role, line in zip(roles, lines):

cast[role]["line"] = line

plan = validate({"format": 1, "title": raw["title"], "door": raw["door"], "cast": cast,

"bridge": .95, "reply_beat": .55, "exit_crossing": .75,

"shots": [{"id": key, "seconds": sec, "lens": lens} for key, sec, lens in

zip(SHOTS, (5, 5, 8, 5, 5), (30, 52, 55, 30, 34))]})

with tempfile.NamedTemporaryFile(dir=cache, suffix=".tmp", delete=False) as tmp:

tmp.write(json.dumps(plan, ensure_ascii=False).encode())

os.replace(tmp.name, cached)

return plan



===== TakeFive/takefive/social.py =====

"""Export a captioned, scored portrait episode without rerunning the camera or the actors."""

import json

import os

from pathlib import Path

import subprocess

import time



import numpy as np



from . import score

from .audio import RATE, read_wav

from .casting import read_json, verified

from .finishing import checksum

from .production import staging, verify_film

from .script import binary, digest, dump



HEADER = """[Script Info]

ScriptType: v4.00+

PlayResX: 1080

PlayResY: 1920

ScaledBorderAndShadow: yes

WrapStyle: 2

YCbCr Matrix: TV.709

[V4+ Styles]

Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding

Style: Lines,Segoe UI,76,&H00F4F8FF,&H00FFFFFF,&H15120C08,&H70030000,-1,0,0,0,100,100,0,0,1,4,3,2,70,70,352,1

Style: Name,Georgia,46,&H00BEE6FF,&H00FFFFFF,&H66110900,&H70030000,0,0,0,0,100,100,5,0,1,1,2,8,50,50,154,1

Style: Number,Segoe UI,32,&H00F2F7FF,&H00FFFFFF,&H66110900,&H70030000,-1,0,0,0,100,100,5,0,1,1,2,8,50,50,220,1

[Events]

Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text

"""





def split_lines(words):

if len(" ".join(words))<=23 or len(words)<2:

return [" ".join(words)]

breaks = [(i,len(" ".join(words[:i])),len(" ".join(words[i:]))) for i in range(1,len(words))]

i,_,_ = min(breaks,key=lambda b:(max(b[1:])>25,abs(b[1]-b[2])-

(16 if words[b[0]-1].endswith((",",".","?","!")) else 0)))

return [" ".join(words[:i])," ".join(words[i:])]





def phrases(words):

while len(words)>1 and len(" ".join(words))>45:

choices = []

for i in range(1,len(words)):

left = " ".join(words[:i])

if len(left)>42 and choices:

break

right = " ".join(words[i:])

# Prefer a pause. Leave enough text for the next caption.

target = min(34,(len(left)+len(right))/2)

choices.append((abs(target-len(left))+(14 if len(right)<10 else 0)-

(12 if left.endswith((",",".","?","!")) else 0),i))

i = min(choices)[1]

yield split_lines(words[:i])

words = words[i:]

if words:

yield split_lines(words)





def captions(events, audio):

# Choose a nearby low-energy boundary between phrases. The outer bounds

# are always the actual recording, including speech bridging a picture cut.

result = []

for index,event in enumerate(events):

start = event["at_sample"]

end = start+event["samples"]

if not 0<=start<end<=len(audio) or (index and start<last):

raise ValueError("Dialogue timing is outside the mix or overlaps another line")

last = end

following = events[index+1]["at_sample"] if index+1<len(events) else len(audio)

chunks = list(phrases(event["text"].split()))

weights = [len(" ".join(chunk)) for chunk in chunks]

cursor = max(0,start-int(.04*RATE))

for i,chunk in enumerate(chunks):

if i==len(chunks)-1:

stop = min(len(audio),following-int(.05*RATE),end+int(.16*RATE))

stop = max(end,stop)

else:

estimate = start+round((end-start)*sum(weights[:i+1])/sum(weights))

radius = min(int(.16*RATE),(end-start)//(4*len(chunks)))

ends = range(max(cursor+1,estimate-radius),min(end,estimate+radius)+1,RATE//100)

def cost(sample):

amplitude = np.mean(abs(audio[max(start,sample-576):min(end,sample+576)]))

return amplitude+.035*abs(sample-estimate)/max(1,radius)

stop = min(ends,key=cost,default=estimate)

result.append((cursor/RATE,stop/RATE,chunk,event["mode"]))

cursor = stop

return result





def timestamp(seconds,ass=False):

scale = 100 if ass else 1000

minutes,rest = divmod(round(seconds*scale),60*scale)

hours,minutes = divmod(minutes,60)

seconds,frac = divmod(rest,scale)

if ass:

return f"{hours}:{minutes:02}:{seconds:02}.{frac:02}"

return f"{hours:02}:{minutes:02}:{seconds:02},{frac:03}"





def text_artifacts(folder, cues, title, episode, duration):

def clean(text):

return text.translate(str.maketrans({"\\":"＼","{":"(", "}":")","\n":" "}))

lines = [HEADER]

def add(start,end,style,text):

lines.append(f"Dialogue: 0,{timestamp(start,True)},{timestamp(end,True)},{style},,0,0,0,,{text}\n")

title = clean(title.split(" - ")[0]).strip().upper()

if title and len(title)<=26:

for style,label in [("Name",title),("Number",f"EPISODE {episode:02}")]:

add(0,min(2.65,duration),style,r"{\fad(110,400)\blur0.4}"+label)

srt = []

for index,(start,stop,parts,mode) in enumerate(cues,1):

marker = r"{\i1}" if mode!="onscreen" else ""

add(start,stop,"Lines",marker+r"\N".join(map(clean,parts)))

srt.extend([str(index),timestamp(start)+" --> "+timestamp(stop),*parts,""])

(folder/"captions.ass").write_text("".join(lines),encoding="utf-8")

(folder/"captions.srt").write_text("\n".join(srt)+"\n",encoding="utf-8")





def loudness(wav):

filters = "loudnorm=I=-16:TP=-1.5:LRA=9"

result = subprocess.run([binary("ffmpeg"),"-hide_banner","-nostdin","-i",wav,"-af",filters+

":print_format=json","-f","null","-"],check=True,capture_output=True)

log = result.stderr.decode("utf-8","replace")

levels = json.loads(log[log.rfind("{"):log.rfind("}")+1])

measured = ("input_i","input_tp","input_lra","input_thresh","target_offset")

if not all(np.isfinite(float(levels[field])) for field in measured):

return "anull"

return (filters+f":measured_I={levels['input_i']}:measured_TP={levels['input_tp']}"

f":measured_LRA={levels['input_lra']}:measured_thresh={levels['input_thresh']}"

f":offset={levels['target_offset']}:linear=true")





def export(project, episode, *, overlay=True):

"""Master stereo audio independently of optional titles and captions."""

start = time.monotonic()

receipt = read_json(project/"run.json")

movie = verified(project/"film.mp4",receipt["sha256"])

media = receipt["media"]

events = read_json(project/"dialogue.json")

title = read_json(project/"scene.json")["title"]

width,height = (720,1280) if media["width"]<540 else (1080,1920)

inputs = [receipt["sha256"],checksum(project/"mix.wav"),events,title,episode,

checksum(Path(__file__)),checksum(Path(score.__file__))]

key = digest(*inputs,overlay)

folder = project/"exports"/key[:16]

folder.mkdir(exist_ok=True,parents=True)

delivery,report = folder/"episode.mp4",folder/"delivery.json"

if report.is_file():

prior = read_json(report)

if prior["key"]==key and all((folder/file).is_file() and checksum(folder/file)==sha

for file,sha in prior["files"].items()):

verify_film(delivery,media["frames"],width,height)

print("Reused verified social export.",flush=True)

return delivery

with staging(folder) as temp:

audio,rate = read_wav(project/"mix.wav")

if rate!=RATE or len(audio)!=media["frames"]*(RATE//24):

raise ValueError("Production audio has changed length or sample rate")

cues = captions(events,audio) if overlay else []

del audio

score.mix(project/"mix.wav",temp/"stereo.wav",events,episode)

vf = (f"scale={width}:{height}:flags=lanczos:out_color_matrix=bt709,setsar=1,"

"unsharp=5:5:0.24:3:3:0")

outputs = ["episode.mp4"]

if overlay:

text_artifacts(temp,cues,title,episode,media["seconds"])

outputs.extend(["captions.ass","captions.srt"])

vf += ",ass=captions.ass"

subprocess.run([binary("ffmpeg"),"-v","error","-xerror","-nostdin","-i",movie.resolve(),

"-i","stereo.wav","-map","0:v:0","-map","1:a:0","-vf",vf,

"-af",loudness(temp/"stereo.wav"),"-ar","48000","-ac","2","-c:a","aac","-b:a","192k",

"-c:v","libx264","-pix_fmt","yuv420p","-crf","17","-preset","fast","-colorspace","bt709",

"-color_trc","bt709","-color_primaries","bt709","-movflags","+faststart",

"-metadata","title="+title,"episode.mp4"],check=True,cwd=temp)

checked = verify_film(temp/"episode.mp4",media["frames"],width,height)

files = {file:checksum(temp/file) for file in outputs}

dump(temp/"delivery.json",{"key":key,"episode":episode,"film":receipt["sha256"],"media":checked,

"overlay":overlay,"titles":len(cues),"files":files,

"seconds":round(time.monotonic()-start,2)})

for name in [*files,"delivery.json"]:

os.replace(temp/name,folder/name)

return delivery



===== TakeFive/takefive/stage.py =====

"""The dispatch set and cast. Executed by Blender's embedded Python."""

import math

import bpy

from mathutils import Vector



PALETTE = {"rust": "C65C37", "teal": "287978", "navy": "334860", "olive": "7B8051",

"ochre": "C89B4B", "plum": "87536F", "blue": "3376A0", "cream": "DFCFAB"}

PAPER, INK, WOOD, BRASS = "F0DFBA", "243C40", "9E6444", "D0A762"

MESHES = {}

MATERIALS = {}





def color(code):

v = [int(code[i:i+2],16)/255 for i in (0,2,4)]

return tuple(c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in v)+(1,)





def paint(obj, code):

if code not in MATERIALS:

m = bpy.data.materials.new(code)

m.diffuse_color = color(code)

MATERIALS[code] = m

obj.color = color(code)

if obj.type in ("MESH", "FONT", "CURVE"):

if not obj.data.materials:

obj.data.materials.append(MATERIALS[code])

obj.material_slots[0].link = 'OBJECT'

obj.material_slots[0].material = MATERIALS[code]





def mount(o, name, pos, parent=None):

o.name = name

if parent is not None:

o.parent = parent

o.location = pos

return o





def empty(name, pos=(0,0,0), parent=None):

o = bpy.data.objects.new(name,None)

bpy.context.collection.objects.link(o)

o.empty_display_size = .08

return mount(o,name,pos,parent)





def primitive(kind, name, pos, scale, shade, parent=None):

if kind not in MESHES:

if kind == "box":

bpy.ops.mesh.primitive_cube_add(size=2)

elif kind == "oval":

bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12)

else:

bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1, depth=2)

o = bpy.context.object

MESHES[kind] = o.data

if kind == "oval":

for p in o.data.polygons:

p.use_smooth = True

else:

o = bpy.data.objects.new(name,MESHES[kind])

bpy.context.collection.objects.link(o)

mount(o,name,pos,parent)

o.scale = scale

paint(o,shade)

return o





def box(name, pos, size, shade, p=None):

return primitive("box",name,pos,tuple(x/2 for x in size),shade,p)





def oval(name, pos, radii, shade, p=None):

return primitive("oval",name,pos,radii,shade,p)





def cyl(name, pos, radius, height, shade, p=None):

return primitive("tube",name,pos,(radius,radius,height/2),shade,p)





def between(o, a, b, radius, flat=None):

av,bv = Vector(a), Vector(b)

delta = bv-av

o.location = (av+bv)/2

o.rotation_mode = 'QUATERNION'

o.rotation_quaternion = delta.to_track_quat('Z','Y')

o.scale = (radius, flat or radius, delta.length/2)





def bar(name, a, b, r, shade, p=None):

o = cyl(name,(0,0,0),r,1,shade,p)

between(o,a,b,r)

return o





def mesh(name, verts, faces, shade, p=None):

data=bpy.data.meshes.new(name)

data.from_pydata(verts,[],faces)

data.update()

obj=bpy.data.objects.new(name,data)

bpy.context.collection.objects.link(obj)

mount(obj,name,(0,0,0),p)

paint(obj,shade)

return obj





def rings(name, rows, shade, p, segments=24):

vs=[(a*math.cos(i*math.tau/segments),b*math.sin(i*math.tau/segments),z)

for z,a,b in rows for i in range(segments)]

fs=[(j*segments+i,j*segments+(i+1)%segments,(j+1)*segments+(i+1)%segments,(j+1)*segments+i)

for j in range(len(rows)-1) for i in range(segments)]

fs += [tuple(range(segments-1,-1,-1)),tuple(range((len(rows)-1)*segments,len(rows)*segments))]

o=mesh(name,vs,fs,shade,p)

for poly in o.data.polygons[:-2]:

poly.use_smooth=True

return o





def inscription(text, pos, height, shade, p=None, yaw=0):

data=bpy.data.curves.new(text,'FONT')

data.body=text

data.align_x='CENTER'

data.align_y='CENTER'

data.size=height

obj=bpy.data.objects.new(text,data)

bpy.context.collection.objects.link(obj)

mount(obj,text,pos,p)

obj.rotation_euler=(math.pi/2,0,yaw)

paint(obj,shade)

return obj





def room(door_color):

box("Freight yard ground",(0,0,-.34),(80,80,.18),"9AA69C")

box("Terrazzo floor",(0,.05,-.09),(7.1,6.3,.18),"BEAE91")

for i in range(-3,4):

box("Terrazzo joint",(i,0,.002),(.009,6,.004),"A09480")

for i in range(-3,4):

box("Terrazzo joint",(0,i,.002),(7,.009,.004),"A09480")

box("North plaster wall",(0,2.9,1.8),(7.15,.16,3.6),"E9DABD")

box("East plaster wall",(3.58,.0,1.8),(.16,5.9,3.6),"E4D5B7")

box("East wainscot",(3.48,.0,.46),(.07,5.9,.92),"59918A")

box("East picture rail",(3.43,.0,.94),(.08,5.9,.075),"345F61")

box("North wainscot",(0,2.79,.46),(7.1,.07,.92),"59918A")

box("North rail",(0,2.74,.94),(7.1,.09,.075),"345F61")

for i in range(-13,14):

box("Wainscot bead",(i*.26,2.748,.48),(.012,.018,.83),"447C77")

box("Skirting",(0,2.737,.075),(7.1,.09,.14),INK)

# The two sides of the threshold belong to the same wall.

for centre,width in ((-2.405,1.59),(1.57,2.66)):

box("Street wall",(-3.48,centre,1.7),(.18,width,3.4),"D5C7A9")

box("Street wainscot",(-3.37,centre,.47),(.06,width,.94),"59918A")

box("Street rail",(-3.34,centre,.94),(.065,width,.07),"345F61")

box("Exterior plinth",(-3.60,centre,.29),(.12,width,.58),"528282")

# Door spans y=-1.61 to .24. Opening rotates inward from its north jamb.

box("Lintel",(-3.48,-.685,3.02),(.2,1.86,.84),"D5C7A9")

for y in (-1.61,.24):

box("Door casing",(-3.47,y,1.30),(.31,.12,2.60),"E4D4AD")

box("Door casing",(-3.47,-.685,2.59),(.31,1.97,.14),"E4D4AD")

hinge=empty("Blue street door • hinge",(-3.47,.19,0))

shade=PALETTE[door_color]

box("Door bottom",(0,-.86,.535),(.105,1.72,1.07),shade,hinge)

for y in (-.10,-1.63):

box("Door stile",(0,y,1.72),(.105,.19,1.30),shade,hinge)

box("Door top",(0,-.86,2.43),(.105,1.72,.20),shade,hinge)

box("Glass",(0,-.86,1.73),(.024,1.35,1.23),"9DBBB5",hinge)

box("Glass rail",(0,-.86,1.70),(.112,1.46,.035),shade,hinge)

box("Glass mullion",(0,-.86,1.72),(.112,.035,1.35),shade,hinge)

for x in (-.10,.10):

box("Brass push plate",(x,-1.52,.99),(.028,.12,.26),BRASS,hinge)

bar("Door grip",(x*1.45,-1.55,.99),(x*1.45,-1.32,.99),.025,INK,hinge)

# Feature wall, practical office furniture and recognizable landmarks.

box("Dispatch enamel sign",(-.98,2.765,2.09),(2.52,.065,.64),"284C50")

box("Sign accent",(-2.14,2.722,2.09),(.035,.025,.52),BRASS)

inscription("D I S P A T C H",(-.95,2.722,2.17),.224,PAPER)

inscription("F R E I G H T O F F I C E",(-.95,2.719,1.985),.085,"D7AD73")

box("Window trim",(1.38,2.747,1.98),(1.95,.11,1.48),WOOD)

box("North light",(1.38,2.672,1.98),(1.78,.055,1.30),"B4D1C4")

for j in range(9):

box("Venetian blind",(1.38,2.615,1.46+j*.13),(1.84,.095,.045),"E4D2AC")

box("Window sash",(1.38,2.60,1.99),(.055,.08,1.35),"A68762")

# The clock is recognizable from both interior angles.

clock=empty("Wall clock",(2.80,2.74,2.28))

clock.rotation_euler.x=math.pi/2

cyl("Clock rim",(0,0,0),.235,.07,INK,clock)

cyl("Clock dial",(0,0,.05),.211,.03,PAPER,clock)

for j in range(12):

ang=j*math.tau/12

bar("Clock tick",(.172*math.sin(ang),.172*math.cos(ang),.075),(.191*math.sin(ang),.191*math.cos(ang),.075),.007,INK,clock)

bar("Hand",(0,0,.087),(.11,.075,.087),.010,INK,clock)

bar("Hand",(0,0,.09),(-.105,.127,.09),.007,"A54C32",clock)

deskx,desky=1.22,.15

box("Desk top",(deskx,desky,.745),(1.83,.75,.10),"A76F49")

box("Desk inlay",(deskx,desky,.80),(1.76,.70,.018),"B88153")

for x in (.45,1.98):

for y in (-.13,.43):

box("Desk foot",(x,y,.35),(.09,.09,.72),INK)

box("Desk modesty panel",(1.22,-.12,.47),(1.52,.085,.45),"46746E")

for j in range(3):

box("Drawer front",(1.82,-.225,.64-j*.15),(.35,.09,.13),"B07E54")

box("Drawer pull",(1.82,-.281,.64-j*.15),(.13,.028,.022),BRASS)

for j in range(3):

o=box("Dispatch log",(.97,-.01,.832+j*.014),(.32,.23,.012),("C4B59A","DED0AD","EEE1C3")[j])

o.rotation_euler.z=-.13

box("Log binding",(.835,-.01,.871),(.025,.23,.013),"476961")

cyl("Lamp foot",(1.92,.29,.836),.11,.05,INK)

bar("Lamp arm",(1.92,.29,.85),(1.92,.29,1.21),.022,BRASS)

oval("Lamp green enamel",(1.86,.29,1.23),(.19,.115,.086),"396D62")

box("Telephone",(.58,.18,.855),(.23,.17,.105),INK)

oval("Receiver",(.58,.19,.931),(.15,.053,.044),"293B3B")

box("Chair",(1.18,.87,.49),(.54,.50,.09),"775240")

box("Chair back",(1.26,1.10,.83),(.50,.10,.61),"805841")

for x in (.99,1.41):

for y in (.69,1.02):

bar("Chair foot",(x,y,.02),(x,y,.49),.03,INK)

for x in (2.68,):

box("Cabinet",(x,2.21,.61),(.67,.67,1.22),"71918A")

for j in range(3):

z=.25+j*.36

box("File drawer",(x,1.865,z),(.615,.03,.31),"809E94")

box("Card label",(x,1.84,z+.045),(.14,.015,.04),PAPER)

box("Pull",(x,1.82,z-.035),(.18,.035,.025),INK)

# On the street the same blue door opens onto a paving strip and freight yard.

box("Pavement",(-7.1,0,-.105),(7.1,32,.20),"C4BBA3")

box("Kerb",(-5.66,0,-.028),(.14,32,.14),"B3AB97")

box("Service road",(-9.72,0,-.122),(7.95,32,.15),"778383")

for i in range(-8,9):

box("Concrete joints",(-4.58,i*1.38,.001),(2.02,.014,.004),"9C9E8B")

for y in (-2.55,1.71):

box("Street window",(-3.592,y,1.58),(.09,.92,1.42),"385E60")

box("Street window glass",(-3.653,y,1.59),(.042,.78,1.24),"8DACA7")

for j in range(4):

box("Street window louver",(-3.692,y,1.18+j*.23),(.035,.76,.035),PAPER)

box("Door canopy",(-3.83,-.685,2.77),(.76,2.25,.145),INK)

box("Depot sign",(-3.59,.99,2.44),(.06,1.26,.34),INK)

inscription("DEPOT 04",(-3.637,.99,2.44),.153,PAPER,yaw=-math.pi/2)

for y in (-1.83,.52):

cyl("Bollard",(-3.97,y,.22),.085,.46,"CE9F51")

cyl("Bollard stripe",(-3.97,y,.32),.088,.06,INK)

# A row of distant service buildings also closes the view through the threshold.

for i in range(8):

x=-7+i*2

box("Freight buildings",(x,7.9,2.1),(1.96,1.8,4.2+i%3*.42),("8CA4A1","95A49A","A0ADA4")[i%3])

box("Roof coping",(x,6.96,4.15+i%3*.21),(1.98,.13,.13),"597576")

box("Warehouse shutter",(x,6.972,1.27),(1.38,.065,2.54),"637F7D")

for j in range(7):

box("Shutter rib",(x,6.92,.28+j*.32),(1.35,.04,.028),"84978A")

for side in (-1,1):

box("Clerestory glass",(x+side*.39,6.95,3.28),(.64,.06,.48),"B7CBC0")

return hinge





def character(role, actor):

manager=role=="manager"

skin="995F48" if manager else "D79C73"

skin_light="AF7357" if manager else "E3AF83"

hair="302B2B" if manager else "46352F"

coat=PALETTE[actor["coat"]]

root=empty(role+" • "+actor["name"])

hips=empty("Hips",parent=root)

body=empty("Upper body",parent=hips)

oval("Trousers",(0,0,-.005),(.209,.14,.14),"30474D" if manager else "455261",hips)

rings("Work jacket",[(-.018,.204,.142),(.05,.225,.147),(.32,.244,.156),(.44,.265,.136),(.485,.170,.117)],coat,body)

mesh("Shirt front",[(-.121,-.134,.456),(.119,-.134,.456),(0,-.16,.19)],[(0,1,2)],PAPER,body)

for side in (-1,1):

mesh("Jacket lapel",[(side*.124,-.136,.471),(side*.183,-.128,.402),

(side*.084,-.160,.323),(0,-.163,.205)],[(0,1,2,3)],coat,body)

bar("Front seam",(0,-.151,.015),(0,-.161,.21),.008,BRASS,body)

box("Pocket",(-.142,-.132,.253),(.094,.018,.07),coat,body)

box("Pocket piping",(-.142,-.147,.28),(.093,.014,.013),PAPER,body)

cyl("Neck",(0,0,.50),.092,.17,skin,body)

head=empty("Head",(0,-.010,.718),body)

oval("Face",(0,0,0),(.201,.172,.248),skin,head)

for side in (-1,1):

oval("Ear",(side*.196,.003,-.005),(.039,.036,.061),skin_light,head)

if manager:

oval("Earring",(side*.208,-.014,-.060),(.019,.013,.022),BRASS,head)

oval("Nose",(0,-.156,-.005),(.041,.047,.058),skin_light,head)

haircap=rings("Hair",[(-.016,.198,.174),(.046,.208,.185),(.138,.188,.167),(.202,.139,.131),(.239,.055,.065)],hair,head)

haircap.location=(0,.027,.041)

for i in range(7):

x=(i-3)*.048

o=oval("Swept fringe",(x,-.100+.030*abs(i-3),.174-.011*abs(i-4)),

(.074,.072,.059 if manager else .066),hair,head)

o.rotation_euler.y=-.23

if manager:

oval("Bun",(0,.187,.11),(.137,.105,.133),hair,head)

else:

for side in (-1,1):

oval("Sideburn",(side*.181,-.03,.057),(.027,.048,.074),hair,head)

eyes=[]

for side in (-1,1):

e=empty("Eye",(side*.080,-.152,.045),head)

e.rotation_euler.z=side*.26

eyes.append(e)

oval("Sclera",(0,-.006,0),(.050,.020,.026),"F4EBD7",e)

oval("Iris",(0,-.024,-.001),(.022,.007,.022),"4F5142",e)

oval("Pupil",(0,-.030,-.001),(.011,.004,.016),"262D2D",e)

oval("Catchlight",(-.006,-.034,.008),(.004,.002,.004),"FFF4D7",e)

brow=oval("Brow",(side*.081,-.152,.103),(.055,.019,.013),hair,head)

brow.rotation_euler.y=side*.09

if manager:

pts=[(side*.083+.062*math.cos(j*math.tau/16),-.181+side*.014*math.cos(j*math.tau/16),

.043+.051*math.sin(j*math.tau/16)) for j in range(16)]

for j in range(16):

bar("Spectacles",pts[j],pts[(j+1)%16],.0050,BRASS,head)

bar("Glasses temple",(side*.143,-.166,.05),(side*.201,.005,.053),.005,BRASS,head)

if manager:

bar("Glasses bridge",(-.023,-.198,.052),(.023,-.198,.052),.005,BRASS,head)

mouth=empty("Mouth",(0,-.156,-.104),head)

oval("Lips",(0,-.006,0),(1,.013,1),"AC6857" if not manager else "8E4A43",mouth)

oval("Oral cavity",(0,-.015,.025),(.89,.008,.78),"543635",mouth)

teeth=oval("Upper teeth",(0,-.022,.41),(.63,.005,.135),"E9D8BC",mouth)

if not manager:

for side in (-1,1):

o=oval("Moustache",(side*.027,-.175,-.061),(.035,.012,.010),hair,head)

o.rotation_euler.y=side*.11

arms,legs=[],[]

for side in (-1,1):

a=[cyl("Upper sleeve",(0,0,0),1,1,coat,body),cyl("Lower sleeve",(0,0,0),1,1,coat,body),

oval("Elbow",(0,0,0),(.072,.070,.071),coat,body),

oval("Hand",(0,0,0),(.052,.050,.074),skin_light,body)]

arms.append(a)

l=[cyl("Thigh",(0,0,0),1,1,"354951" if manager else "475663",hips),

cyl("Shin",(0,0,0),1,1,"354951" if manager else "475663",hips),

oval("Knee",(0,0,0),(.082,.08,.08),"354951" if manager else "475663",hips),

oval("Boot",(0,0,0),(.092,.158,.067),"463936",hips)]

legs.append(l)

return dict(root=root,hips=hips,body=body,head=head,eyes=eyes,mouth=mouth,teeth=teeth,arms=arms,legs=legs)





def camera(name, pos, target, lens):

cam=bpy.data.cameras.new(name)

o=bpy.data.objects.new(name,cam)

bpy.context.collection.objects.link(o)

o.location=pos

o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()

cam.lens=lens

cam.clip_start=.04

return o

You stopped this response
===== TakeFive/tests/test_continuity.py =====

"""Regressions for dialogue crossing a cut and for editing a single take."""

import copy

import unittest



from takefive.audio import RATE, timeline

from takefive.comfy import graph

from takefive.production import shot_key

from takefive.script import FPS, SHOTS





def scene():

return {

"bridge": .95, "reply_beat": .55, "exit_crossing": .75, "door": "blue",

"cast": {"employee": {"coat": "rust"}, "manager": {"coat": "teal"}},

"shots": [{"id": name, "seconds": seconds, "lens": 40}

for name, seconds in zip(SHOTS, (5, 5, 8, 5, 5))]

}





def voices(visitor_seconds, manager_seconds):

return {role: (None, range(round(RATE * duration)), [{"start": 0, "end": duration, "value": "C"}])

for role, duration in (("employee", visitor_seconds), ("manager", manager_seconds))}





class ContinuityTests(unittest.TestCase):

def test_question_finishes_on_reverse_and_reply_waits(self):

plan = scene()

audio = voices(3.3, 2.1)

t = timeline(plan, audio)

cut_sample = t["starts"][2] * RATE // FPS

question_end = t["speech_samples"]["employee"] + len(audio["employee"][1])

self.assertEqual(question_end - cut_sample, round(.95 * RATE))

self.assertEqual(t["speech_samples"]["manager"] - question_end, round(.55 * RATE))

self.assertEqual(t["frames"], 28 * FPS)



def test_long_dialogue_expands_both_closeups(self):

plan = scene()

audio = voices(12.25, 16.5)

t = timeline(plan, audio)

manager_end = t["speech_samples"]["manager"] + len(audio["manager"][1])

self.assertGreater(t["lengths"][1], 5 * FPS)

self.assertGreater(t["lengths"][2], 8 * FPS)

self.assertGreaterEqual(t["speech_samples"]["employee"], t["starts"][1] * RATE // FPS)

self.assertLess(manager_end, t["starts"][3] * RATE // FPS)



def test_changed_manager_viseme_invalidates_only_her_closeup(self):

plan = scene()

audio = voices(3, 2)

t = timeline(plan, audio)

revised = copy.deepcopy(audio)

revised["manager"][2][0]["value"] = "F"

def keys(speech):

return [shot_key(i, plan, t, speech, 1280, "test-renderer") for i in range(len(SHOTS))]

changed = [name for name, old, new in zip(SHOTS, keys(audio), keys(revised)) if old != new]

self.assertEqual(changed, ["manager"])



def test_comfy_graph_retains_layout_and_both_cast_references(self):

refs = ["layout.png", "employee.png", "manager.png"]

nodes, last = graph(refs, "Painted daylight", 21, 768, ("model", "encoder", "vae"))

self.assertEqual(nodes[last]["class_type"], "SaveImage")

guider = next(n["inputs"] for n in nodes.values() if n["class_type"] == "CFGGuider")

for key in ("positive", "negative"):

current = nodes[guider[key][0]]

used = []

while current["class_type"] == "ReferenceLatent":

latent = nodes[current["inputs"]["latent"][0]]

source = nodes[latent["inputs"]["pixels"][0]]

used.append(source["inputs"]["image"])

current = nodes[current["inputs"]["conditioning"][0]]

self.assertEqual(used[::-1], refs)





if __name__ == "__main__":

unittest.main()



===== TakeFive/tests/test_episode.py =====

"""The text -> clocks -> prompt -> H3 path without a model in the test runner."""

from pathlib import Path

import sys

import tempfile

import unittest

from unittest.mock import patch



import numpy as np



ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0,str(ROOT/"generation"))

import h3

from takefive.director import draft, hand_props, reverse_views

from takefive.review import check_dialogue, costs, prop_cuts, prop_sheet

from story_pictures import episode_recipes, tripod_direction

from takefive.audio import save_wav,read_wav

from takefive.casting import cast, read_json

from takefive.screenplay import screenplay, from_draft, prose_input

from takefive.script import dump

from takefive.story_audio import write_performances, RATE, FRAME

from takefive.reuse import changes, check_openings, compare





class EpisodeTests(unittest.TestCase):

def test_prop_review_checks_reference_at_the_cut_not_only_in_the_final_state(self):

with tempfile.TemporaryDirectory() as folder:

root = Path(folder)

scene = {"shots":[{"id":"s1","props":{}},{"id":"s2","place":"Lobby","props":{"key":"June"}}]}

timing = {"starts":[0,48],"lengths":[48,20]}

state = {"references":{"prop_key":"c"*64},"props":{"key":{"owner":"Corridor"}}}

dump(root/"opening-takes.json",{"s2":{"references":state["references"]}})

info = prop_cuts(root,scene,timing,state,"key")

self.assertEqual(info["cuts"],[dict(shot="s2",frame=58,holder="June",location="Lobby")])

with self.assertRaisesRegex(ValueError,"No shots"):

prop_cuts(root,scene,timing,state,"ring")

dump(root/"opening-takes.json",{"s2":{"references":{"prop_key":"d"*64}}})

with self.assertRaisesRegex(ValueError,"s2 has no matching"):

prop_cuts(root,scene,timing,state,"key")

with self.assertRaisesRegex(ValueError,"reference changed"):

prop_sheet([root,root],[{"prop":info},{"prop":dict(info,reference_sha256="d"*64)}],root/"proof.jpg")



def test_selected_job_costs_use_accepted_take_and_are_separate_from_warm_run(self):

with tempfile.TemporaryDirectory() as work:

root = Path(work)

cache = root/("a"*64)

cache.mkdir()

dump(cache/"cost.json", {"seconds":81.4})

dump(root/"opening-takes.json", {"shot":{"key":"b"*64, "seconds":7.1}})

dump(root/"take-selection.json", {

"selected":{"shot":1}, "attempts":{"shot":[

{"source":"generated", "seconds":44.2},

{"source":"job", "graph_key":cache.name, "seconds":0}]}})

dump(root/"performances.json", {"shot":{"action":"reused","seconds":5.8},

"listener":{"action":"original"}})

run = {"frames_seconds":.1,"motion_seconds":.6,"performance_seconds":.1,"gpu_board_wh":.002}

result = costs(root,run,{"seconds":3.4},motion=root)

self.assertEqual(result["selected_job_seconds"],{"stills":7.1,"motion":81.4,"speech":5.8})

self.assertEqual((result["motion_reused"],result["run_stage_seconds"],result["run_board_wh"],

result["export_seconds"]),(1,.8,.002,3.4))

missing = costs(root,{},motion=root/"empty")

self.assertEqual(missing["missing_job_times"],["motion/shot"])

self.assertIsNone(missing["selected_job_seconds"]["motion"])

self.assertIsNone(missing["run_stage_seconds"])

self.assertIsNone(missing["run_board_wh"])



def test_preflight_alternate_is_an_edit_even_if_the_shot_recipe_matched(self):

with tempfile.TemporaryDirectory() as work:

root = Path(work)

old = root/"first"

old.mkdir()

dump(old/"opening-takes.json",{"same":{"sha256":"x"},"new":{"sha256":"y"}})

dump(root/"opening-takes.json",{"same":{"sha256":"x"},"new":{"sha256":"z"}})

dump(root/"changes.json",{"compared_to":"first","shots":{

name:{"why":[],"action":"reuse"} for name in ("same","new")}})

check_openings(root,old)

rows = read_json(root/"changes.json")["shots"]

self.assertEqual(rows["same"],{"why":[],"action":"reuse"})

self.assertEqual(rows["new"],{"why":["selected opening"],"action":"check render cache"})



def test_explicit_camera_lock_preserves_scale_without_restricting_a_dolly(self):

for lens in ("locked camera, chest up","static shot","still camera","camera still","no camera movement"):

words = tripod_direction({"lens":lens,"visible":["June"]})

self.assertIn("Locked tripod camera",words)

self.assertIn("subject size",words)

self.assertEqual(tripod_direction({"lens":"locked insert","visible":[]}),"")

self.assertIn("Only the specified action",tripod_direction({"lens":"locked tripod","visible":[]}))

for lens in ("slight dolly right","slow push in","rain reflected in her eyes",""):

self.assertEqual(tripod_direction({"lens":lens,"visible":["June"]}),"")



def test_native_dialogue_keeps_voices_singles_and_deliberate_moves_separate(self):

plan = screenplay("""Title: The message

Cast Ann (Kristin): Copper bob

Cast Tom (Ryan): Dark hair

INT. Theatre

Ann looks up.

Ann (beat, quietly): He's here.

Ann: Go.



Camera: close, slow push in

Tom: Now?



Ann listens.

Tom (off): I see him.

""")

cast(plan,ROOT,{}, {})

with tempfile.TemporaryDirectory() as folder, patch("takefive.story_audio.speech") as voice:

voice.return_value = (None,np.sin(.1*np.arange(RATE)),[])

timing,events = write_performances(plan["shots"],Path(folder),Path(folder)/"voices",3)

args = (plan,timing,events,3,"cinematic",True)

photos,old,_ = episode_recipes(*args)

reused,motion,_ = episode_recipes(*args,dialogue_model="fl2va")

self.assertEqual(reused,photos)

first,push,listener = motion["shots"].values()

self.assertEqual(first["model"],"fl2va")

self.assertEqual(first["photo_frames"],[0])

self.assertTrue(first["locked_camera"])

self.assertIn("Static shot, camera locked off, no camera movement.",first["prompt"])

self.assertIn("integrated_multimodal_description:",first["prompt"])

self.assertIn("[0.78-1.78]",first["prompt"])

self.assertIn("<d>[English] He's here. </d>",first["prompt"])

self.assertIn("<d>[English] Go. </d>",first["prompt"])

self.assertNotIn("Now?",first["prompt"])

self.assertIn("[0.32-1.32]",push["prompt"])

self.assertIn("slow push in",push["prompt"])

self.assertNotIn("no camera movement",push["prompt"])

self.assertFalse(push["locked_camera"])

self.assertEqual(listener,old["shots"]["shot003"])

self.assertNotIn("I see him",listener["prompt"])

_,motion,_ = episode_recipes(*args,dialogue_model="fl2va",guided={"shot001"})

guide = motion["shots"]["shot001"]

self.assertEqual(guide["model"],"ref2va")

self.assertFalse(guide["locked_camera"])

self.assertEqual(motion["shots"]["shot002"],push)

_,motion,_ = episode_recipes(*args,dialogue_model="ref2va")

self.assertEqual(motion["shots"]["shot001"],dict(first,model="ref2va"))



def test_dialogue_retry_keeps_turn_and_exact_words_on_the_original_clock(self):

from story_pictures import dialogue_direction

shot = {"action":"Leon turns toward the lift and whispers", "camera":"close", "visible":["Leon"]}

line = {"text":"Your sister.","at_sample":15360,"samples":33398,"tone":""}

first,locked,retry = dialogue_direction(shot,["Leon"],"Lobby","cinema",[line],0,5*RATE,False)

self.assertTrue(locked)

for prompt in (first,retry):

self.assertEqual(prompt.count("<d>[English] Your sister. </d>"),1)

self.assertIn("[0.32-1.02]",prompt)

self.assertIn("[1.27-5.00] After speaking, S1 turns toward the lift in silence.",retry)

self.assertNotIn("whispers",retry)



def test_camera_lock_in_action_prose_follows_the_camera_and_respects_lens_notes(self):

pilot = screenplay((ROOT/"examples/spare-key/01.txt").read_text(encoding="utf-8"))

shot = pilot["shots"][3]

self.assertIn("Locked tripod camera", tripod_direction(shot))

for action in ("The camera is fixed.", "The camera remains stationary.", "No camera movement."):

self.assertIn("Locked tripod camera", tripod_direction(dict(shot, action=action)))

for action in ("Eli stays still.", "Eli looks toward the camera and remains still.",

"The camera still follows Eli when he turns."):

self.assertEqual(tripod_direction(dict(shot, action=action)), "")

self.assertEqual(tripod_direction(dict(shot, lens="slow push in")), "")



def test_extension_reports_retained_shots_and_changes_to_the_same_append(self):

with tempfile.TemporaryDirectory() as work, patch("takefive.reuse.dependencies") as inputs:

folder = Path(work)

prior = folder/"first"

prior.mkdir()

dump(prior/"director.json",{})

base = ({"sha256":"original"},None,{"shots":[{"id":"shot001"}]})

inputs.side_effect = lambda p: {"shot002":{"visible speech":p.name,"duration":50}}

self.assertEqual(compare(folder,prior,base)["shot002"]["action"],"new shot")

self.assertEqual(read_json(folder/"changes.json")["retained_shots"],["shot001"])

dump(prior/"extension.json",{"film_sha256":"original"})

self.assertEqual(compare(folder,prior,base)["shot002"]["why"],["visible speech"])

dump(prior/"extension.json",{"film_sha256":"different"})

self.assertEqual(compare(folder,prior,base)["shot002"]["action"],"new shot")



def test_ticket_passes_to_the_passenger_on_the_platform(self):

path = ROOT/"examples"/"continuity"

first = screenplay((path/"booking-hall.txt").read_text(encoding="utf-8"))

second = screenplay((path/"platform.txt").read_text(encoding="utf-8"),first["state"],offset=3)

self.assertEqual(first["shots"][-1]["props"],{"ticket":"Nora"})

shot, = second["shots"]

self.assertEqual(shot["id"],"shot004")

self.assertEqual(shot["place"],"Platform")

self.assertEqual(shot["props"],{"ticket":"Owen"})

self.assertEqual(shot["wardrobe"], first["shots"][1]["wardrobe"])



def test_prose_director_sees_cast_actor_and_requested_framing(self):

def ask(system,user,schema,*_):

if "people" in schema["properties"]:

return {"title":"The clerk","places":[{"name":"Hall","appearance":"Stone walls"}],

"people":[{"name":"Iris","appearance":"Invented hair","voice":"Ryan","wardrobe":"Navy"}]}

import json

self.assertEqual(json.loads(user)["cast_and_locations"]["people"][0],

{"name":"Iris","appearance":"Copper hair","voice":"Kristin","wardrobe":"Navy"})

self.assertEqual(schema["properties"]["shot01"]["properties"]["camera"]["enum"],["close"])

return {"shot01":{"visible":[],"camera":"close","mode":"onscreen","speaker":"Iris"}}

with patch("takefive.director.ask",side_effect=ask):

result = draft('In a close-up Iris says "Wait."',1,3,ROOT,continuity={},

performers={"Iris":{"appearance":"Copper hair","voice":"Kristin"}})

self.assertEqual(result["shots"][0]["visible"],["Iris"])

self.assertEqual(result["shots"][0]["line"],"Wait.")



def test_spoken_paragraphs_retain_their_action_props_and_each_line_once(self):

prior = screenplay("""Cast Iris (Kristin): Copper hair

Cast Peter (Ryan): Dark hair

Prop ticket: A single blue rail ticket

Holder ticket: Iris

INT. Hall

Iris waits.

""")["state"]

story = ('A small station at night.\n\nIn a medium tracking shot Iris walks with the ticket. '

'Iris says, "Stay."\n\nThe bell rings. In close-up Peter replies, "No."')

def ask(system,user,schema,*_):

if "people" in schema["properties"]:

return {"title":"The station","places":[{"name":"Hall","appearance":"Station"}],

"people":[dict(name=name,**p) for name,p in prior["people"].items()]}

fields = schema["properties"]

self.assertEqual(list(fields),["shot01","shot02"])

self.assertEqual(fields["shot01"]["properties"]["camera"]["enum"],["medium"])

self.assertEqual(fields["shot01"]["properties"]["speaker"]["enum"],["Iris"])

self.assertEqual(fields["shot02"]["properties"]["cue"]["enum"],["bell"])

return {k:dict(place="Hall",visible=[who],camera="medium",opening=who+" waits.",

action=who+' says, "'+line+'"',mode="onscreen",speaker=who,

delivery="early",seconds=5,cue="bell")

for k,who,line in (("shot01","Iris","Stay."),("shot02","Peter","No."))}

with patch("takefive.director.ask",side_effect=ask):

plan = from_draft(draft(story,None,3,ROOT,continuity=prior),prior)

a,b = plan["shots"]

self.assertIn("Iris walks",a["stage_direction"])

self.assertEqual(a["props"],{"ticket":"Iris"})

self.assertEqual(b["props"],{})

self.assertEqual([a["cue"],b["cue"]],["none","bell"])

self.assertEqual([s["lines"][0]["text"] for s in (a,b)],["Stay.","No."])

self.assertNotIn("Stay.",a["action"])



def test_long_prose_keeps_one_cast_and_handoff_across_local_planner_calls(self):

import json

setup = "A station at midnight."

beats = [f'Iris says, “Number {n}.”' for n in range(1,18)]

beats[8:11] = ["An insert of the @ticket.",

'Iris holds out the @ticket. Iris says, “Take it.”',

'Peter takes the @ticket. Peter asks, “Why?”']

story,prior = prose_input("Prop ticket: Blue ticket\n\n"+"\n\n".join([setup,*beats]),None)

requests = []

def ask(system,user,schema,seed,cache,tokens,check):

if "people" in schema["properties"]:

result = dict(title="Train",places=[dict(name="Hall",appearance="Stone walls")],

people=[dict(name=n,appearance="Short hair",voice="Ryan") for n in ("Iris","Peter")])

else:

batch = json.loads(user)

requests.append(batch)

self.assertEqual(list(schema["properties"]),batch["shot_order"])

self.assertEqual(list(batch["beats"]),batch["shot_order"])

self.assertEqual(list(batch["timed_lines"]),batch["shot_order"])

self.assertTrue(batch["story"].startswith(setup))

result = {}

for key,fields in schema["properties"].items():

who = fields["properties"]["speaker"]["enum"][0]

result[key] = dict(place="Hall",visible=[],speaker=who,seconds=5,

camera="insert" if who=="none" else "medium",cue="none",delivery="early",

mode="silent" if who=="none" else "onscreen",

opening=who+" waits.",action="Looks down.")

check(result)

return result

with patch("takefive.director.ask",side_effect=ask) as planner:

plan = from_draft(draft(story,None,3,ROOT,continuity=prior),prior)

self.assertEqual(planner.call_count,3)

self.assertEqual(requests[1]["preceding_shot"]["line"],"Take it.")

self.assertNotIn("Number 17.",requests[0]["story"])

self.assertNotIn("Number 1.",requests[1]["story"])

self.assertEqual([s["id"] for s in plan["shots"]],[f"shot{i:03}" for i in range(1,18)])

self.assertEqual(plan["shots"][8]["lines"],[])

self.assertEqual([s["props"] for s in plan["shots"][9:11]],[{"ticket":"Iris"},{"ticket":"Peter"}])

self.assertEqual(plan["state"]["props"]["ticket"]["owner"],"Peter")

history, = plan["state"]["history"]

self.assertEqual([line for _,line in history["dialogue"]],[b.split("“")[1][:-1] for b in beats if "“" in b])



def test_long_unstructured_brief_requests_paragraphs_before_running_the_model(self):

with patch("takefive.director.ask") as planner, self.assertRaisesRegex(ValueError,"paragraph"):

draft('Iris says, "Wait." '*17,None,3,ROOT,continuity={})

planner.assert_not_called()



def test_prose_handoff_keeps_the_original_reference_and_disregards_quoted_objects(self):

prior = screenplay("""Cast Iris (Kristin): Copper hair

Cast Peter (Ryan): Dark hair

Prop ticket: Blue ticket

Holder ticket: Iris

INT. Hall

Iris waits.

""")["state"]

actions = ["Iris holds the ticket.", "Peter looks up.", "Peter takes the ticket."]

shots = [dict(place="Hall",camera="medium",visible=[name],stage_direction=action,action=action,

opening=action,seconds=3,cue="none",line="")

for name,action in zip(["Iris","Peter","Peter"],actions)]

answer = {"props":[dict(name=name,appearance="Invented metal finish",

appearances=[dict(shot="shot01",holder="Iris"),dict(shot="shot02",holder="Peter"),

dict(shot="shot03",holder="Peter")]) for name in ("Ticket","coin")]}

with patch("takefive.director.ask",return_value=answer) as ask:

self.assertFalse(hand_props('Iris says "He holds the coin."',shots,prior,1,ROOT))

ask.assert_not_called()

props = hand_props(" ".join(actions)+' "I want the coin."',shots,prior,1,ROOT)

plan = from_draft(dict(title="Ticket",shots=shots,people=[],places=[],props=props),prior)

self.assertEqual([s["props"] for s in plan["shots"]],[{"ticket":"Iris"},{},{"ticket":"Peter"}])

self.assertEqual(plan["state"]["props"],{"ticket":{"appearance":"Blue ticket","owner":"Peter"}})

self.assertEqual(prior["props"]["ticket"]["owner"],"Iris")



def test_descriptions_and_pronoun_bind_to_one_object_after_a_reverse(self):

actions = ("Iris holds a single ivory envelope.", "Peter looks down.",

"Iris holds out the sealed envelope.", "Peter takes it.")

shots = [dict(stage_direction=a,opening=a,action="Looks up.",visible=[a.split()[0]],

camera="medium",seconds=4,place="Lobby",cue="none",line="") for a in actions]

answer = {"props":[dict(name="ivory envelope",appearance="with a red seal",

appearances=[dict(shot="shot01",holder="Iris")])]}

with patch("takefive.director.ask",return_value=answer):

props = hand_props(" ".join(actions),shots,{},1,ROOT)

draft = dict(title="The will",shots=shots,props=props,places=[dict(name="Lobby",appearance="Lobby")],

people=[dict(name=name,appearance="Dark hair",voice="Kristin") for name in ("Iris","Peter")])

plan = from_draft(draft)

self.assertEqual([s["props"] for s in plan["shots"]],

[{"envelope":"Iris"},{},{"envelope":"Iris"},{"envelope":"Peter"}])

self.assertEqual(plan["state"]["props"]["envelope"]["owner"],"Peter")

self.assertEqual(plan["state"]["props"]["envelope"]["appearance"],"ivory envelope with a red seal")

# A second mentioned item makes "it" ambiguous.

draft["props"].append(dict(name="key",appearance="Brass key"))

shots[2]["stage_direction"] = "Iris holds out the envelope and the key."

self.assertEqual(from_draft(draft)["shots"][-1]["props"],{})



def test_writer_ids_survive_a_silent_insert_and_override_the_planners_object_guess(self):

brief,prior = prose_input("""Prop room_key: A brass key with a scarlet fob

Prop desk_key: The tiny silver office key



A hotel lobby. Nora waits for Peter.



Nora lifts the @room_key. Nora says, "I found it."



An insert shot of the @desk_key on the counter.



Peter takes the @room_key. Peter says, "Too late."

""",None)

def ask(system,user,schema,*_):

if "people" in schema["properties"]:

return dict(title="Hotel",places=[dict(name="Lobby",appearance="Stone walls")],

people=[dict(name=n,appearance="Short dark hair",voice="Ryan") for n in ("Nora","Peter")])

self.assertEqual(schema["properties"]["shot02"]["properties"]["mode"]["enum"],["silent"])

return {f"shot{i:02}":dict(place="Lobby",visible=["Nora"],speaker=who,seconds=5,

camera="insert" if i==2 else "medium",opening="The desk key.",action="The desk key.",

cue="none",mode="silent" if i==2 else "onscreen",delivery="early")

for i,who in enumerate(("Nora","none","Peter"),1)}

with patch("takefive.director.ask",side_effect=ask) as call:

plan = from_draft(draft(brief,None,41,ROOT,continuity=prior),prior)

self.assertEqual(call.call_count,2)

a,b,c = plan["shots"]

self.assertEqual([s["props"] for s in (a,b,c)],

[{"room_key":"Nora"},{"desk_key":""},{"room_key":"Peter"}])

self.assertEqual((b["visible"],b["lines"]),([],[]))

self.assertEqual([a["lines"][0]["text"],c["lines"][0]["text"]],["I found it.","Too late."])

self.assertNotIn("@",a["stage_direction"])

self.assertEqual(a["opening"],"Nora lifts the room key.")

self.assertEqual(c["action"],"Peter takes the room key.")

self.assertIn("desk key",b["action"])

self.assertEqual(plan["state"]["props"]["room_key"]["owner"],"Peter")

with self.assertRaisesRegex(ValueError,"Unknown prop @bad"):

prose_input("Nora has the @bad.",plan["state"])



def test_screenplay_ids_recall_the_object_in_a_later_episode(self):

a = screenplay("""Cast Iris (Kristin): Copper bob

Prop room_key: A brass key

Holder room_key: Iris

INT. Hall

Iris holds the @room_key.

Iris: I have it.

""")

b = screenplay("INT. Lobby\nIris raises the @room_key.",a["state"])

self.assertEqual(b["shots"][0]["action"],"Iris raises the room key.")

self.assertEqual(b["shots"][0]["props"],{"room_key":"Iris"})

with self.assertRaisesRegex(ValueError,"Unknown prop @room_keey"):

screenplay("Iris raises @room_keey.",a["state"])

with self.assertRaisesRegex(ValueError,"put @prop IDs"):

screenplay("Iris: Give me @room_key.",a["state"])



def test_edit_decisions_distinguish_visible_speech_from_offscreen_audio(self):

before = {"a":{"visible speech":"stop","soundtrack":"stop"},

"b":{"visible speech":"","soundtrack":"go"},

"c":{"wardrobe":{"Ann":"red"},"opening picture":"hat","duration":56},

"d":{"duration":90},"e":{"duration":100}}

after = {"a":{"visible speech":"here","soundtrack":"here"},

"b":{"visible speech":"","soundtrack":"still"},

"c":{"wardrobe":{"Ann":"blue"},"opening picture":"suit","duration":56},

"d":{"duration":90}}

decision = changes(before,after)

self.assertEqual(decision["a"]["action"],"check render cache")

self.assertEqual(decision["b"]["action"],"edit only")

self.assertIn("wardrobe",decision["c"]["why"])

self.assertEqual(decision["d"]["action"],"reuse")

self.assertEqual(decision["e"]["action"],"omit")



def test_prose_singles_use_distinct_plates_even_when_the_next_scene_opens_in_reverse(self):

first = screenplay("""Cast Tim (Ryan): Dark curls

Cast Jan (Kristin): Short blonde hair

Location Lobby: Lift doors, warm light.

INT. Lobby

Tim: Wait.

Jan: Why?

Tim: Your bag.

Jan: Leave it.

""")

with patch("takefive.director.ask",return_value=dict(wall="Oak",

landmark="A black telephone",lighting="A brass lamp")) as planner:

reverse_views(first,5,ROOT,use_planner=True)

second = screenplay("INT. Lobby\nJan: Wait.\nTim: What?",first["state"])

reverse_views(second,6,ROOT,use_planner=True)

self.assertEqual(planner.call_count,1)

a,b,c,d = first["shots"]

self.assertIsNone(a["view"])

self.assertEqual(c["view"],a["view"])

self.assertIn("telephone",b["view"])

self.assertEqual(d["view"],b["view"])

self.assertEqual([s["view"] for s in second["shots"]],[b["view"],a["view"]])

cast(first,ROOT,{}, {})

timing = {"starts":[0,48,96,144],"lengths":[48]*4}

stills,_,_ = episode_recipes(first,timing,[],5,"drama")

images = stills["shots"]

backgrounds = [images[s["id"]]["references"][0] for s in first["shots"]]

self.assertEqual(backgrounds[:2],backgrounds[2:])

self.assertNotEqual(*backgrounds[:2])

self.assertIn("Lift doors",images[backgrounds[0]]["prompt"])

self.assertNotIn("Lift doors",images[backgrounds[1]]["prompt"])

self.assertIn("telephone",images[backgrounds[1]]["prompt"])

self.assertEqual(images[backgrounds[1]]["references"],[])

self.assertIn("screen left",images["shot002"]["prompt"])



def test_screenplay_countershot_needs_no_model_and_respects_a_later_view(self):

first = screenplay("""Cast Sam (Ryan): Short hair

Cast Amy (Kristin): Curls

INT. Booth

Sam: Here?

Amy: Here.

""")

with patch("takefive.director.ask") as planner:

reverse_views(first,1,ROOT,use_planner=False)

other = screenplay("INT. Booth\nView Amy: A blue window\nAmy: Now.\nSam: When?",first["state"])

reverse_views(other,2,ROOT,use_planner=False)

planner.assert_not_called()

self.assertIn("Reverse angle",first["shots"][1]["view"])

self.assertEqual(other["shots"][0]["view"],"A blue window")

self.assertIsNone(other["shots"][1]["view"])



def test_reverse_view_insert_and_performance_notes_are_persistent(self):

plan = screenplay("""Cast Jim (Ryan): Bald

Cast Ann (Kristin): Long dark hair

Prop pin: A silver pin

Holder pin: Jim

INT. Landing

View Jim: Backlit rain on the window.

View Ann: Blue elevator doors.



Camera: close, static camera

Jim (slow, afraid): Is this yours?



Camera: insert, low angle

Cue: click

The pin catches the light.

Ann (off, quick): I lost that.



Ann: Where was it?

""")

cast(plan,ROOT,{}, {})

with tempfile.TemporaryDirectory() as work, patch("takefive.story_audio.speech") as voice:

voice.return_value = (None,np.sin(.1*np.arange(RATE)),[])

timing,events = write_performances(plan["shots"],Path(work),Path(work)/"cache",5)

self.assertEqual([c.args[0]["length_scale"] for c in voice.call_args_list],[1.15,.91,1.])

photo,motion,_ = episode_recipes(plan,timing,events,3,"film")

first,insert,reverse = plan["shots"]

self.assertEqual(insert["visible"],[])

self.assertEqual(insert["cue"],"click")

self.assertEqual(motion["shots"]["shot002"]["cast"],["prop_pin"])

self.assertEqual(photo["shots"]["shot002"]["references"],["prop_pin"])

self.assertNotIn("Held by",motion["shots"]["shot002"]["prompt"])

self.assertIn("static camera",motion["shots"]["shot001"]["prompt"])

self.assertEqual(motion["shots"]["shot001"]["photo_frames"],[0,round((timing["lengths"][0]-1)*2/3)])

self.assertEqual(motion["shots"]["shot002"]["photo_frames"],[0])

self.assertNotEqual(photo["shots"]["shot001"]["references"][0],

photo["shots"]["shot003"]["references"][0])

state = plan["state"]

continuing = screenplay("Jim: Upstairs.",state)

self.assertEqual(continuing["shots"][0]["view"],first["view"])

self.assertEqual(state["history"][-1]["dialogue"][1],["Ann","I lost that."])

for bad in ("Camera: insert","Camera: wavy","Cue: impossible"):

with self.assertRaises(ValueError):

screenplay(bad+"\nJim: Wait.",state)



def test_mp3_recording_drives_the_visible_guide_and_edit_on_the_same_clock(self):

from takefive.production import ffmpeg

plan = screenplay("""Title: Last call

Cast Ann (Kristin): Copper bob

INT. Theatre

Ann: It's time.

""")

cast(plan,ROOT,{}, {})

with tempfile.TemporaryDirectory() as folder, patch("takefive.story_audio.speech") as speak:

root = Path(folder)

source = root/"voice take.MP3"

ffmpeg("-f","lavfi","-i","sine=frequency=550:sample_rate=32000:duration=1.5",

"-ac","2","-c:a","libmp3lame",source)

line = plan["shots"][0]["lines"][0]["id"]

timing,events = write_performances(plan["shots"],root,root/"cache",12,{line:source})

speak.assert_not_called()

self.assertEqual(events[0]["source"],"recording")

self.assertEqual(events[0]["samples"],round(RATE*1.5))

mix,_ = read_wav(root/"mix.wav")

self.assertEqual(check_dialogue(root,plan,timing,mix)["speaking_shots"],1)

source.write_bytes(b"invalid")

with self.assertRaisesRegex(ValueError,"Cannot decode MP3 for shot001-l1"):

write_performances(plan["shots"],root,root/"cache",12,{line:source})



def test_multiple_lines_and_offscreen_speech_across_cut(self):

plan = screenplay("""Cast Mae (Kristin): Black bob

Cast Roy (Ryan): Silver hair

INT. Studio

Mae: First.

Mae (bridge): Second.



Roy reacts.

Mae (off): Third.

""")

with tempfile.TemporaryDirectory() as work:

folder = Path(work)

wav = folder/"speech.wav"

# A chirp identifies the onset uniquely even with a whole frame of delay.

t = np.arange(RATE)/RATE

save_wav(wav,.25*np.sin(2*np.pi*(210*t+180*t**2)))

data = {line["id"]:wav for shot in plan["shots"] for line in shot["lines"]}

timing,events = write_performances(plan["shots"],folder,folder/"cache",3,data)

self.assertEqual([e["text"] for e in events],["First.","Second.","Third."])

first,second,third = events

cut = timing["starts"][1]*FRAME

self.assertLess(second["at_sample"],cut)

self.assertGreater(second["at_sample"]+second["samples"],cut)

self.assertGreater(third["at_sample"],second["at_sample"]+second["samples"])

mix,_ = read_wav(folder/"mix.wav")

self.assertGreater(abs(mix[cut:cut+RATE//5]).max(),.05)

a,_ = read_wav(folder/"shot001-camera.wav")

b,_ = read_wav(folder/"shot002-camera.wav")

self.assertEqual(abs(b).max(),0)

self.assertGreater(abs(a[-100:]).max(),.05)

self.assertEqual(len(a)+len(b),len(mix))

self.assertEqual(len(mix),timing["frames"]*FRAME)

checked = check_dialogue(folder,plan,timing,mix)

self.assertEqual(checked["bridges"],["shot001-l2"])

self.assertEqual(checked["speaking_shots"],1)

with self.assertRaisesRegex(ValueError,"mistimed audio at shot001-l1"):

check_dialogue(folder,plan,timing,np.roll(mix,FRAME))

b[:80] = .4

save_wav(folder/"shot002-camera.wav",b)

with self.assertRaisesRegex(ValueError,"visible speech on shot002"):

check_dialogue(folder,plan,timing,mix)

cast(plan,folder,{},{})

_,motion,_ = episode_recipes(plan,timing,events,1,"live action",True)

prompt = motion["shots"]["shot001"]["prompt"]

self.assertIn("Second.",prompt)

self.assertNotIn("Third.",motion["shots"]["shot002"]["prompt"])

_,native,_ = episode_recipes(plan,timing,events,1,"live action",True,dialogue_model="fl2va")

self.assertIn(f'-{cut/RATE:.2f}] S1',native["shots"]["shot001"]["prompt"])

self.assertEqual(native["shots"]["shot002"],motion["shots"]["shot002"])



def test_portrait_and_ref_inputs_survive_wardrobe_change(self):

plan = screenplay("""Cast India (Kristin): Bright red hair

Wardrobe India: Yellow dress

INT. Theatre

India: One.

Wardrobe India: Blue gown

India: Two.

""")

cast(plan,ROOT,{},{})

photos,motion,assets = episode_recipes(plan,{"lengths":[120]*2,"starts":[0,120]},[],9,"style")

a,b = motion["shots"].values()

self.assertNotEqual(a["cast"], b["cast"])

for shot in (a,b):

ref = shot["cast"][0]

self.assertEqual(photos["shots"][ref]["references"],["face_india"])

self.assertIn(ref,assets)

graph,_ = h3.graph_for(motion,"shot001",a,124,{})

ref = next(n["inputs"] for n in graph.values() if n["class_type"]=="MiniMaxH3ReferenceToVideo")

self.assertEqual((ref["width"],ref["height"]),(576,1024))

self.assertIn("ref_images.ref_image_0",ref)



def test_script_has_no_dependency_on_cast_or_production_assets(self):

path = ROOT/"examples"/"spare-key"

first = screenplay((path/"01.txt").read_text(encoding="utf-8"))

second = screenplay((path/"02.txt").read_text(encoding="utf-8"),first["state"])

self.assertEqual(first["state"]["people"],second["state"]["people"])

self.assertEqual(second["state"]["props"]["key"]["owner"],"June")

self.assertEqual(second["shots"][3]["visible"],["June"])

self.assertEqual(second["shots"][3]["lines"][0]["mode"],"offscreen")



===== TakeFive/tests/test_episode_blocking.py =====

"""The author, the Blender draft and the H3 guide share the performance clock."""

from copy import deepcopy

from pathlib import Path

import sys

import tempfile

import unittest

from unittest.mock import patch



import numpy as np



ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0,str(ROOT/"generation"))

from steering import episode

from story_pictures import episode_recipes, match_blocking

from takefive.casting import cast

from takefive.screenplay import screenplay

from takefive.story_audio import RATE, FRAME, write_performances

from takefive.script import dump





SCRIPT = """Title: Night desk

Cast Nora (Kristin): Pale skin, copper bob

Wardrobe Nora: Green blouse

Cast Leon (Ryan): Deep brown skin, shaved head

Prop key: Brass key with a scarlet fob

Holder key: Nora

INT. Lobby

Camera: medium, tracking shot

Nora walks from the door to the desk.

Nora (beat): Wait.



Camera: close, locked camera

Leon nods.

Leon: For whom?



Camera: close

Nora lifts the key.

Nora (bridge): Your wife.



Camera: insert

The key swings in the door lock.

"""





class EpisodeBlockingTests(unittest.TestCase):

def test_saved_direction_leaves_endings_to_current_script(self):

import episodes

shot = dict(id="shot001",camera="wide",place="Lobby",visible=["Eli"])

old = dict(shot,direction=dict(lens="35",ending="Smile",override="Track forward"))

with patch.object(episodes,"read_json",return_value={"shots":[old]}):

notes = episodes.saved_direction({"shots":[shot]},Path("director.json"))

self.assertEqual(notes,{"shot001":{"lens":"35","ending":"Smile"}})

with self.assertRaises(ValueError):

episodes.saved_direction({"shots":[dict(shot,camera="close")]},Path("director.json"))



def setUp(self):

folder = tempfile.TemporaryDirectory()

self.addCleanup(folder.cleanup)

self.folder = Path(folder.name)

self.plan = screenplay(SCRIPT)

cast(self.plan,ROOT,{}, {})



def test_reception_angles_use_their_own_blender_layout(self):

story = (ROOT/"examples/spare-key/01-front-desk.txt").read_text(encoding="utf8")

self.plan = screenplay(story)

cast(self.plan,ROOT,{}, {})

stage = self.direct()

photos,motion,_ = episode_recipes(self.plan,self.timing,self.events,4101,"film")

manifest = {x["id"]:{"picture":x["id"]+".mp4"} for x in stage["shots"]}

(self.folder/"blocking").mkdir(exist_ok=True)

dump(self.folder/"blocking"/"guides.json",{"shots":manifest})

with patch("story_pictures.subprocess.run") as extract:

match_blocking(self.folder,stage,photos)

shots = photos["shots"]

self.assertEqual(extract.call_count,4)

self.assertEqual(shots["shot002"],shots["shot005"])

self.assertEqual(shots["shot004"],shots["shot007"])

self.assertNotEqual(shots["shot002"]["references"][0],shots["shot004"]["references"][0])

self.assertEqual(shots["shot006"]["references"],["prop_key","blocking_shot006"])

self.assertIn("emerald",shots["shot006"]["prompt"])

self.assertIn("Black",shots["shot006"]["prompt"])

self.assertNotIn("chandelier",motion["shots"]["shot006"]["prompt"])

self.assertNotEqual(motion["shots"]["shot002"]["prompt"],motion["shots"]["shot005"]["prompt"])

stills,motion,_ = episode_recipes(self.plan,self.timing,self.events,4101,"film")

notes = {s["id"]:{"ending":s["action"]} for s in self.plan["shots"]}

with patch("story_pictures.subprocess.run"):

match_blocking(self.folder,stage,stills,notes,motion)

self.assertEqual(stills["shots"]["shot003"]["references"],["end_shot002","blocking_shot003"])

self.assertEqual(stills["shots"]["end_shot006"]["references"],

["blocking_end_shot006","prop_key"])



def test_camera_bookends_use_last_edit_frame_and_the_generated_opening(self):

stage = self.direct()

notes = {s["id"]:{"ending":"Stay in the room."} for s in stage["shots"]}

stills,motion,_ = episode_recipes(self.plan,self.timing,self.events,42,"film")

(self.folder/"blocking").mkdir(exist_ok=True)

dump(self.folder/"blocking"/"guides.json",

{"shots":{k:{"picture":k+".mp4"} for k in notes}})

with patch("story_pictures.subprocess.run") as extract:

match_blocking(self.folder,stage,stills,notes,motion)

self.assertEqual(extract.call_count,2*len(notes))

for i,s in enumerate(stage["shots"]):

name = s["id"]

last = s["frames"]-1

self.assertEqual(motion["shots"][name]["end_frame"],last)

self.assertIn(f"select=eq(n\\,{last})",extract.call_args_list[2*i+1].args[0])

self.assertEqual(stills["shots"]["end_"+name]["references"],[name,"blocking_end_"+name])



def test_free_ending_keeps_opening_without_forcing_final_pose(self):

stage = self.direct()

notes = {s["id"]:{"ending":"Stay."} for s in stage["shots"]}

first,second = list(notes)[:2]

notes[first]["override"] = "Free"

stills,motion,_ = episode_recipes(self.plan,self.timing,self.events,42,"film")

(self.folder/"blocking").mkdir(exist_ok=True)

dump(self.folder/"blocking"/"guides.json",

{"shots":{k:{"picture":k+".mp4"} for k in notes}})

with patch("story_pictures.subprocess.run"):

match_blocking(self.folder,stage,stills,notes,motion)

self.assertIn(first,stills["shots"])

self.assertNotIn("end_"+first,stills["shots"])

self.assertNotIn("end_frame",motion["shots"][first])

self.assertIn("end_frame",motion["shots"][second])

self.assertNotIn("end_"+first,stills["shots"][second]["references"])



def direct(self, edits=None):

if edits:

episode.apply_cuts(self.plan,edits)

with patch("takefive.story_audio.speech",return_value=(None,np.sin(.1*np.arange(RATE)),[])):

self.timing,self.events = write_performances(self.plan["shots"],self.folder,self.folder/"voices",41)

stage = episode.stage_plan(self.plan,self.timing,self.events)

return episode.revise(stage,edits)



def test_track_static_reverse_prop_cutaway_and_bridge(self):

stage = self.direct()

self.assertEqual([s["frames"] for s in stage["shots"]],self.timing["lengths"])

a,b,c,d = stage["shots"]

self.assertEqual([s["use_guide"] for s in stage["shots"]],[True,False,False,False])

self.assertEqual((a["camera"]["move"],a["actors"]["Nora"]["action"]),("track","walk"))

self.assertEqual(a["dialogue"][0]["start_sample"],int(.78*RATE))

self.assertLess(a["camera"]["side"]*b["camera"]["side"],0)

self.assertEqual(c["actors"]["Nora"]["from"],"carry")

self.assertEqual(c["props"],{"key":"Nora"})

self.assertIn("raise_hand",[p["pose"] for p in c["actors"]["Nora"]["poses"]])

line, = c["dialogue"]

self.assertGreater(line["samples"]+line["start_sample"],c["frames"]*FRAME)

self.assertEqual((d["actors"],d["dialogue"],d["placement"],d["camera"]["focus"]),({},[],"lock","door"))

self.assertEqual(stage["props"]["key"]["shade"],"B92432")



def test_handoff_uses_the_wrist_facing_each_reverse_camera(self):

self.plan["shots"][1].update(props={"key":"Leon"},action="Leon holds the key.")

stage = self.direct()

_,left,right,_ = stage["shots"]

self.assertEqual(left["actors"]["Leon"]["prop_hand"],"L")

self.assertEqual(right["actors"]["Nora"]["prop_hand"],"R")

self.assertGreater(left["camera"]["side"],0)

self.assertLess(right["camera"]["side"],0)

self.assertLess(abs(left["camera"]["side"]),.25)

self.assertLess(abs(right["camera"]["side"]),.25)

edits = deepcopy(stage)

edits["shots"][1]["actors"]["Leon"]["prop_hand"] = "X"

with self.assertRaisesRegex(ValueError,"prop_hand"):

episode.revise(stage,edits)



def test_directed_movement_uses_the_written_action_and_the_recording_together(self):

self.plan["shots"][0].update(action="Nora says.",stage_direction="Nora walks toward the desk.")

stage = self.direct()

guided = {s["id"] for s in stage["shots"] if s["use_guide"]}

_,motion,_ = episode_recipes(self.plan,self.timing,self.events,41,"cinema",

dialogue_model="fl2va",guided=guided)

a,b,c,d = motion["shots"].values()

self.assertEqual(a["model"],"ref2va")

self.assertIn("Nora walks toward the desk.",a["prompt"])

self.assertIn("<Video 1>",a["prompt"])

self.assertIn("[0.78-1.78]",a["prompt"])

self.assertTrue(b["locked_camera"])

self.assertEqual(c["model"],"fl2va")

self.assertNotIn("Your wife.",d["prompt"])



def test_recut_retimes_auto_poses_but_keeps_the_other_cuts_and_speech(self):

before = self.direct()

old_events = self.events

edits = deepcopy(before)

edits["shots"][1]["frames"] = 51

edits["shots"][1]["dialogue"][0]["text"] = "Incorrect"

after = self.direct(edits)

a,b,c,d = after["shots"]

self.assertEqual((a,c,d),tuple(before["shots"][i] for i in (0,2,3)))

self.assertEqual(b["frames"],51)

self.assertEqual(b["actors"]["Leon"]["end_frame"],50)

self.assertEqual(b["actors"]["Leon"]["poses"][0]["frame"],25)

self.assertEqual(b["dialogue"][0]["text"],"For whom?")

self.assertFalse(b["use_guide"])

delta = before["shots"][1]["frames"]-51

self.assertEqual(self.events[2]["at_sample"],old_events[2]["at_sample"]-delta*FRAME)



def test_recut_rejects_clipped_dialogue_and_wrong_cast(self):

edits = self.direct()

edits["shots"][0]["frames"] = 18

with self.assertRaisesRegex(ValueError,"needs at least"):

self.direct(edits)

edits["shots"][0]["actors"].clear()

with self.assertRaisesRegex(ValueError,"change cast"):

self.direct(edits)



def test_changing_one_pose_steers_one_more_shot(self):

edits = self.direct()

edits["shots"][1]["actors"]["Leon"]["poses"][0]["frame"] = 29

self.assertEqual([s["use_guide"] for s in self.direct(edits)["shots"]],[True,True,False,False])



def test_changed_blender_pixels_select_only_the_edited_and_moving_cuts(self):

stage = self.direct()

def take(name):

folder = self.folder/name

folder.mkdir()

index = {"shots":{s["id"]:{"picture":s["id"]+".mp4",

"picture_sha256":name if s["id"]=="shot002" else s["id"]} for s in stage["shots"]}}

dump(folder/"guides.json",index)

sample = {"objects":{"key":[.5,.5,1]},"people":{}}

dump(folder/"timeline.json",{s["id"]:{"projection":[sample]*3} for s in stage["shots"]})

return folder,{"settings":{"frames":self.timing["frames"]},"media":{},"warnings":[]}

with patch("steering.film.build",side_effect=[take("generated"),take("edited")]):

guides = episode.render(self.folder,stage,self.folder/"changed.blend")

self.assertEqual(list(guides),["shot001","shot002"])



def test_moves_respect_the_camera_instruction(self):

for text,expected in [("slow push in","push"),("dolly to the right","right"),

("slow movement to the left","left"),("pull back","pull"),

("no camera movement","still")]:

self.assertEqual(episode.camera_move(text,False),expected)

self.assertEqual(episode.camera_move("fixed camera",True),"still")





if __name__=="__main__":

unittest.main()



===== TakeFive/tests/test_episode_start.py =====

"""Everyday drop launcher. The renderer remains the standard episodes.run path."""

from pathlib import Path

import sys

import tempfile

from types import SimpleNamespace

import unittest

from unittest.mock import patch



ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0,str(ROOT/"generation"))

import episode_start as start

from takefive.script import dump





class DropTests(unittest.TestCase):

def setUp(self):

work = tempfile.TemporaryDirectory()

self.addCleanup(work.cleanup)

self.home = Path(work.name)

self.show = self.home/"My Hotel"

self.show.mkdir()

self.scripts = [self.show/f for f in ("01.txt","Episode 2 - The Lift.txt","Flowers.txt")]

for f in self.scripts:

f.write_text(f.stem,encoding="utf-8-sig")

self.options = SimpleNamespace(out=self.home/"series",library=self.home/"actors",seed=None,

through="film",episode_files=self.scripts[:1],story=None,episode=1,series=None,preview=False,

score=False,social=False,sample=None,extend=None)



def test_folder_series_number_and_order(self):

jobs = start.scripts(self.scripts[:2][::-1])

self.assertEqual(jobs,[("my-hotel",1,self.scripts[0]),("my-hotel",2,self.scripts[1])])

self.assertEqual(start.scripts(self.scripts[2:]),[("flowers",1,self.scripts[2])])

with self.assertRaisesRegex(ValueError,"Two scripts"):

start.scripts([self.scripts[0]]*2)



def test_production_keeps_a_verified_watch_copy_and_saves_the_cast(self):

def render(text,args):

self.assertEqual((text,args.series,args.episode,args.seed),("01","my-hotel",1,4101))

self.assertTrue(args.score)

self.assertFalse(args.preview)

p = args.out/args.series/"e01"/("a"*16)

out = p/"exports"/"score"/"episode.mp4"

out.parent.mkdir(parents=True)

out.write_bytes(b"selected")

dump(p/"continuity.json",{"people":{"Nora":{}}})

return out

with patch.object(start.episodes,"run",side_effect=render), \

patch.object(start,"review",return_value={"picture_warnings":[]}),patch.object(start,"save_actor") as save:

film,project = start.produce(self.options,start.scripts(self.scripts[:1]),"production")

self.assertEqual(film.read_bytes(),b"selected")

self.assertEqual(film.name,"01.mp4")

save.assert_called_once_with(project,self.options.library,"Nora","my-hotel-nora")

other = self.home/"new.mp4"

other.write_bytes(b"later")

start.watch_copy(other,film)

start.watch_copy(other,film)

self.assertEqual(film.read_bytes(),b"later")

self.assertEqual([p.read_bytes() for p in (film.parent/"Earlier").iterdir()],[b"selected"])



def test_missing_previous_episode_stops_before_spending_gpu_time(self):

with patch.object(start.episodes,"run") as render,self.assertRaisesRegex(ValueError,"Make 01.txt"):

start.produce(self.options,start.scripts(self.scripts[1:2]),"preview")

render.assert_not_called()



def test_drop_uses_preview_by_default_and_explicit_commands_do_not_prompt(self):

for explicit in (False,True):

self.options.preview = explicit

with patch.object(sys.stdin,"isatty",return_value=True), \

patch("builtins.input",side_effect=["",""]) as ask, \

patch.object(start,"produce",return_value=("movie","revision")) as run:

start.start(self.options)

self.assertEqual(run.call_args.args[-1],"preview")

self.assertEqual(ask.call_count,0 if explicit else 2)



===== TakeFive/tests/test_h3.py =====

"""Regressions for the local H3 edit grid and per-shot audio and picture controls."""

import copy

from pathlib import Path

import sys

import tempfile

import unittest

import wave

from array import array



ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT/"generation"))

import h3





class H3Tests(unittest.TestCase):

def test_guided_portrait_binds_steering_speaker_and_frame_grid_together(self):

from directed_video import episode_guides

from takefive.production import ffmpeg, probe

from takefive.finishing import checksum

from takefive.script import dump

from takefive.audio import save_wav

import numpy as np

from PIL import Image

with tempfile.TemporaryDirectory() as temp:

root = Path(temp)

(root/"looks").mkdir()

for name in ("manager","portrait"):

Image.new("RGB",(90,160),"navy").save(root/"looks"/(name+".png"))

src = root/"steering.mp4"

ffmpeg("-f","lavfi","-i","color=green:size=90x160:rate=30","-frames:v","60","-c:v","libx264",src)

save_wav(root/"portrait-camera.wav",np.sin(np.arange(96000)*.03)*.12)

direction = {"camera_width":96,"camera_height":160,"cast_crops":{"manager":[0,0,1,1]},

"bridge_alpha":.15,"steps":4,"sparsity":.75,"shift_video":6.,"shift_audio":3.,

"shots":{"portrait":{"prompt":"<Picture 1> is the speaker.","seed":1,"cast":["manager"]}}}

# Source has the normal 9:16 delivery aspect. Allow the padded preview grid.

direction.update(camera_width=352,camera_height=640)

timing = {"fps":24,"rate":48000,"lengths":[48]}

dump(root/"scene.json",{"shots":[{"id":"portrait"}]})

dump(root/"render.json",{"timing":timing})

with self.assertRaisesRegex(ValueError,"needs 44"):

episode_guides(root,direction,{"lengths":[44]},{"portrait":src},{"portrait":checksum(src)})

episode_guides(root,direction,timing,{"portrait":src},{"portrait":checksum(src)})

job,plan = h3.prepare(root,root/"looks",direction,root/"jobs",h3.read(ROOT/"generation"/"machine.json"))

video = job/"input"/"steering-portrait.mp4"

self.assertEqual(int(probe(video)["streams"][0]["nb_frames"]),56)

shot = plan["shots"]["portrait"]

self.assertEqual(shot["media"][video.name],checksum(video))

graph = shot["graph"]

ref = next(n["inputs"] for n in graph.values() if n["class_type"]=="MiniMaxH3ReferenceToVideo")

self.assertEqual(graph[ref["ref_videos.ref_video_0"][0]]["class_type"],"GetVideoComponents")

self.assertEqual(graph[ref["ref_images.ref_image_0"][0]]["inputs"]["image"],"cast-manager.png")

self.assertIn("LCH3AudioSync",[n["class_type"] for n in graph.values()])

with wave.open(str(job/"input"/"voice-portrait.wav"),"rb") as audio:

self.assertTrue(any(audio.readframes(2000)))

(root/"guides"/"portrait.mp4").write_bytes(b"edited")

with self.assertRaisesRegex(ValueError,"changed"):

h3.prepare(root,root/"looks",direction,root/"jobs",h3.read(ROOT/"generation"/"machine.json"))

direction.update(camera_width=576,camera_height=1024)

episode_guides(root,direction,timing,{"portrait":src},{"portrait":checksum(src)})

job,plan = h3.prepare(root,root/"looks",direction,root/"jobs",h3.read(ROOT/"generation"/"machine.json"))

guide = probe(job/"input"/"steering-portrait.mp4")["streams"][0]

self.assertEqual((guide["width"],guide["height"],int(guide["nb_frames"])),(352,640,56))

graph = plan["shots"]["portrait"]["graph"]

full = next(n["inputs"] for n in graph.values() if n["class_type"]=="MiniMaxH3ReferenceToVideo")

self.assertEqual((full["width"],full["height"],full["length"]),(576,1024,56))

self.assertEqual(full["ref_images.ref_image_0"],ref["ref_images.ref_image_0"])



direction["shots"]["portrait"].update(head=8,tail=5,edit_frames=48)

episode_guides(root,direction,timing,{"portrait":src},{"portrait":checksum(src)})

job,plan = h3.prepare(root,root/"looks",direction,root/"jobs",h3.read(ROOT/"generation"/"machine.json"))

shot = plan["shots"]["portrait"]

self.assertEqual(shot["guide_frames"],73)

crop = next(n["inputs"] for n in shot["graph"].values() if n["class_type"]=="ImageFromBatch")

self.assertEqual((crop["batch_index"],crop["length"]),(8,48))

with wave.open(str(job/"input"/"voice-portrait.wav"),"rb") as audio:

self.assertFalse(any(audio.readframes(16000)))

self.assertTrue(any(audio.readframes(96000)))

self.assertFalse(any(audio.readframes(34000)))



def setUp(self):

self.direction = h3.read(ROOT/"generation"/"h3-office.json")

self.cast = {"employee": {"line": "My question."}, "manager": {"line": "My answer."}}



def test_frame_grid_covers_both_edit_lengths(self):

self.assertEqual([h3.model_frames(n) for n in (5, 120, 192, 240)], [5, 124, 192, 243])



def test_equivalent_guide_rejects_changed_length_and_one_bad_frame(self):

from takefive.reuse import same_guide

from unittest.mock import patch

still = bytes([120])*(108*192*3)

noisy = bytearray(still)

noisy[:250] = bytes([121])*250

for second,count,expected in [(noisy,2,True),(still,3,False),(bytes(len(still)),2,False)]:

with patch("subprocess.check_output",side_effect=[still*2,still+second]):

self.assertEqual(same_guide("first","second",count),expected)



def test_optional_adapter_only_changes_the_model_chain(self):

shot = {"model":"ref2va","cast":["manager"],"seed":41,"prompt":"Welcome."}

graph,_ = h3.graph_for(self.direction,"manager",shot,107,self.cast)

shot["adapter"] = dict(shot="manager",name="example.safetensors",strength=.6)

other,_ = h3.graph_for(self.direction,"manager",shot,107,self.cast)

def nodes(g,kind):

return [x["inputs"] for x in g.values() if x["class_type"]==kind]

self.assertEqual(nodes(graph,"RandomNoise"),nodes(other,"RandomNoise"))

self.assertEqual(len(nodes(graph,"LoraLoaderModelOnly")),1)

self.assertEqual(len(nodes(other,"LoraLoaderModelOnly")),2)

with self.assertRaises(ValueError):

h3.graph_for(self.direction,"employee",shot,107,self.cast)



def test_bookends_hit_the_edit_before_padding_and_preserve_audio_guidance(self):

for model,frame in [("fl2va",106),("fl2va",93),("ref2va",93)]:

shot = {"model":model,"cast":["manager"],"seed":41,"prompt":"Welcome.","end_frame":frame}

graph,_ = h3.graph_for(self.direction,"manager",shot,107,self.cast)

sync = next(n["inputs"] for n in graph.values() if n["class_type"]=="LCH3AudioSync")

node = graph[sync["positive"][0]]

if frame==106:

self.assertEqual(node["class_type"],"MiniMaxH3ImageToVideo")

final = node["inputs"]["last_frame"]

else:

self.assertEqual(node["class_type"],"MiniMaxH3AddGuide")

self.assertEqual(node["inputs"]["frame_idx"],frame)

final = node["inputs"]["image"]

self.assertEqual(graph[final[0]]["inputs"]["image"],"end-manager.png")



def test_first_frame_runs_both_audio_outputs_into_the_dense_sampler(self):

shot = {"model":"fl2va","cast":["manager"],"seed":41,"prompt":"<d>[English] My answer. </d>"}

graph, _ = h3.graph_for(self.direction, "manager", shot, 107, self.cast)

nodes = {node["class_type"]:(key,node["inputs"]) for key,node in graph.items()}

self.assertNotIn("MiniMaxH3ReferenceToVideo", nodes)

self.assertNotIn("LoraLoaderModelOnly", nodes)

self.assertNotIn("Ref2VAVSAGatePatch", nodes)

self.assertTrue(nodes["UNETLoader"][1]["unet_name"].endswith(Path(h3.FL2VA).name))

source, image = nodes["MiniMaxH3ImageToVideo"]

self.assertEqual(graph[image["first_frame"][0]]["inputs"]["image"], "layout-manager.png")

self.assertNotIn("last_frame", image)

self.assertEqual(image["length"],107)

sync, audio = nodes["LCH3AudioSync"]

self.assertEqual(audio["positive"], [source,0])

self.assertEqual(audio["latent"], [source,1])

self.assertEqual(graph[audio["audio"][0]]["inputs"]["audio"], "voice-manager.wav")

self.assertEqual(nodes["BasicGuider"][1]["conditioning"], [sync,3])

sampler, sample = nodes["SamplerCustomAdvanced"]

self.assertEqual(sample["latent_image"], [sync,0])

shift, settings = nodes["MiniMaxH3SigmaShift"]

self.assertEqual((settings["shift_video"],settings["shift_audio"]),(12.,3.))

self.assertEqual(nodes["BetaSamplingScheduler"][1],dict(model=[shift,0],alpha=.5,beta=.7,steps=8))

self.assertEqual(nodes["VAEDecode"][1]["samples"], [sampler,1])

self.assertNotIn("audio",nodes["CreateVideo"][1])

for conflict in [{"guide":{"frames":107}},{"photo_frames":[0,50]}]:

with self.assertRaisesRegex(ValueError,"Use REF2VA"):

h3.graph_for(self.direction, "manager", dict(shot,**conflict), 107, self.cast)



def test_first_frame_install_requires_verified_weights(self):

from unittest.mock import patch

import setup_h3

import hashlib

with tempfile.TemporaryDirectory() as temp, patch.object(setup_h3,"ROOT",Path(temp)):

models = Path(temp)/"runtime"/"h3-models"

source = Path(temp)/"source"

source.write_bytes(b"checkpoint")

self.assertFalse(h3.installed_fl2va(models))

with self.assertRaisesRegex(ValueError,"Unexpected SHA-256"):

setup_h3.install_fl2va(source)

self.assertFalse((models/h3.FL2VA).exists())

with patch.object(setup_h3,"FL2VA_SHA256",hashlib.sha256(source.read_bytes()).hexdigest()):

setup_h3.install_fl2va(source)

self.assertTrue(h3.installed_fl2va(models))

(models/h3.FL2VA).write_bytes(b"changed")

with self.assertRaisesRegex(ValueError,"checkpoint changed"):

h3.installed_fl2va(models)

self.assertEqual(source.read_bytes(),b"checkpoint")



def test_seven_shot_edit_keeps_radio_speech_off_camera(self):

bundle = ROOT/"films"/"signal-in-the-snow"

direction = h3.read(ROOT/"generation"/"h3-snow.json")

with tempfile.TemporaryDirectory() as temp:

job, plan = h3.prepare(bundle,bundle/"looks",direction,Path(temp),h3.read(ROOT/"generation"/"machine.json"))

self.assertEqual(list(plan["shots"]),h3.shot_ids(h3.read(bundle/"scene.json")))

self.assertEqual(sum(s["frames"] for s in plan["shots"].values()),912)

for name, audible in (("radioWarning",False),("emptyDoorway",False),("warningReturns",True)):

with wave.open(str(job/"input"/f"voice-{name}.wav"),"rb") as recording:

self.assertEqual(recording.getnframes(),plan["shots"][name]["guide_frames"]*2000)

self.assertEqual(any(recording.readframes(recording.getnframes())),audible)

graph = plan["shots"]["warningReturns"]["graph"]

prompt = next(n["inputs"]["prompt"] for n in graph.values() if n["class_type"]=="MiniMaxH3ReferenceToVideo")

self.assertIn("James. Don't open the door.",prompt)



def test_stereo_guide_keeps_channels_and_adds_only_trailing_silence(self):

with tempfile.TemporaryDirectory() as temp:

source, out = (Path(temp)/n for n in ("source.wav","out.wav"))

with wave.open(str(source),"wb") as f:

f.setparams((2,2,48000,0,"NONE",""))

f.writeframes(array("h",[1,-2,3,-4]).tobytes())

h3.voice_stem(source,out,3)

with wave.open(str(out),"rb") as f:

self.assertEqual(array("h",f.readframes(3)).tolist(),[1,-2,3,-4,0,0])



def test_manager_audio_and_photograph_both_reach_the_sampler(self):

graph, output = h3.graph_for(self.direction, "manager", self.direction["shots"]["manager"], 192, self.cast)

def node(kind):

return next(n["inputs"] for n in graph.values() if n["class_type"] == kind)

def inputs(edge):

return graph[edge[0]]["inputs"]

self.assertEqual(graph[output]["class_type"], "SaveVideo")

ref = node("MiniMaxH3ReferenceToVideo")

self.assertEqual(ref["length"], 192)

self.assertIn("My answer.", ref["prompt"])

self.assertEqual(inputs(ref["ref_images.ref_image_0"])["image"], "cast-manager.png")

audio = node("LCH3AudioSync")

self.assertEqual(inputs(audio["audio"])["audio"], "voice-manager.wav")

self.assertEqual(inputs(inputs(audio["positive"])["image"])["image"], "layout-manager.png")

sampler = node("SamplerCustomAdvanced")

self.assertEqual(inputs(sampler["latent_image"]), audio)

conditioning = inputs(sampler["guider"])["conditioning"]

self.assertEqual((inputs(conditioning), conditioning[1]), (audio, 3))



def test_retaking_an_entrance_reuses_the_other_four_performances(self):

bundle, looks = ROOT/"films"/"office", ROOT/"films"/"dispatch-looks"

machine = h3.read(ROOT/"generation"/"machine.json")

with tempfile.TemporaryDirectory() as temp:

jobs = Path(temp)

original_job, first = h3.prepare(bundle, looks, self.direction, jobs, machine)

new_direction = copy.deepcopy(self.direction)

new_direction["shots"]["arrival"]["seed"] += 1

changed_job, second = h3.prepare(bundle, looks, new_direction, jobs, machine)

self.assertNotEqual(original_job, changed_job)

changed = [name for name in h3.SHOTS if first["shots"][name]["key"] != second["shots"][name]["key"]]

self.assertEqual(changed, ["arrival"])



def test_listening_pose_is_chained_into_the_employee_audio_guide(self):

graph, _ = h3.graph_for(self.direction, "employee", self.direction["shots"]["employee"], 124, self.cast)

audio = next(n["inputs"] for n in graph.values() if n["class_type"] == "LCH3AudioSync")

index = audio["positive"][0]

anchors = []

while graph[index]["class_type"] == "MiniMaxH3AddGuide":

anchor = graph[index]["inputs"]

anchors.append(anchor["frame_idx"])

self.assertEqual(graph[anchor["image"][0]]["inputs"]["image"], "layout-employee.png")

index = anchor["positive"][0]

self.assertEqual(list(reversed(anchors)), self.direction["shots"]["employee"]["photo_frames"])





if __name__ == "__main__":

unittest.main()



===== TakeFive/tests/test_openrouter_shot.py =====

import json

from http.client import HTTPConnection

from http.server import ThreadingHTTPServer

from pathlib import Path

import socket

import subprocess

from tempfile import TemporaryDirectory

from threading import Thread

import unittest

from unittest.mock import Mock, patch

import urllib.error

import numpy as np



from steering.openrouter_client import CloudPlanner, LUNA

from steering.openrouter_shot import edit_to_timeline, ensure_job

from steering.reference_link import file_handler, verify_url

from takefive.production import ffmpeg, probe

from takefive.script import binary





class OpenRouterShotTests(unittest.TestCase):

def test_provider_overrun_cuts_picture_and_sound_on_the_editor_frame(self):

with TemporaryDirectory() as work:

original, edit = (Path(work)/n for n in ("original.mp4", "edit.mp4"))

ffmpeg("-f", "lavfi", "-i", "testsrc2=size=96x64:rate=24:duration=1.167",

"-f", "lavfi", "-i", "sine=frequency=400:duration=0.86,adelay=500:all=1", "-vf", "setpts=PTS+2",

"-fps_mode:v", "passthrough", "-c:v", "libx264", "-c:a", "aac", original)

result = edit_to_timeline(original, edit, 1, probe(original))

self.assertEqual(result["frames"], 24)

self.assertAlmostEqual(result["source_video_start_seconds"], 2/24, delta=0.001)

for stream in probe(edit)["streams"]:

self.assertAlmostEqual(float(stream["start_time"]), 0, places=4)

self.assertAlmostEqual(float(stream["duration"]), 1, places=3)

samples = subprocess.check_output([binary("ffmpeg"), "-v", "error", "-i", str(edit), "-map", "0:a:0",

"-ac", "1", "-ar", "16000", "-f", "s16le", "pipe:1"])

onset = np.flatnonzero(np.abs(np.frombuffer(samples, dtype="<i2").astype(int)) > 500)[0] / 16000

self.assertAlmostEqual(onset, 0.5-result["source_video_start_seconds"], delta=0.01)



def test_quick_link_dns_recovery_still_checks_exact_video_bytes(self):

stale = urllib.error.URLError(socket.gaierror(11001, "unknown host"))

url = "https://example.trycloudflare.com/one/guide.mp4"

with TemporaryDirectory() as work:

guide = Path(work)/"guide.mp4"

guide.write_bytes(b"the guide")

with patch("steering.reference_link.urllib.request.urlopen", side_effect=stale), \

patch("steering.reference_link.read_tunnel_via_cloudflare", return_value=guide.read_bytes()) as fetch:

verify_url(url, guide, quick_tunnel=True)

self.assertEqual(fetch.call_args.args[0].hostname, "example.trycloudflare.com")

fetch.return_value = b"wrong"

with self.assertRaisesRegex(ValueError, "exact|exported guide"):

verify_url(url, guide, quick_tunnel=True)

with self.assertRaises(urllib.error.URLError):

verify_url("https://example.org/guide.mp4", guide, quick_tunnel=True)



def test_accepted_or_interrupted_submission_is_never_posted_twice(self):

for interrupted in (False, True):

with self.subTest(interrupted=interrupted), TemporaryDirectory() as work:

folder = Path(work)

router = Mock()

router.json.return_value = {"id":"job-one","status":"pending","urls":["temporary-secret-link"]}

url = "https://example.org/private-reference"

if interrupted:

router.json.side_effect = TimeoutError()

with self.assertRaises(TimeoutError):

ensure_job(router, folder, {}, url, {})

with self.assertRaises(RuntimeError):

ensure_job(router, folder, {}, url, {})

else:

result = ensure_job(router, folder, {}, url, {})

self.assertEqual(result, ensure_job(router, folder, {}, url, {}))

self.assertEqual(result, {"job":{"id":"job-one","status":"pending"}})

self.assertNotIn(url, (folder/"receipt.json").read_text())

router.json.assert_called_once_with("/videos", {"input_references":[{"type":"video_url","video_url":{"url":url}}]})



def test_temporary_origin_serves_only_one_file_and_accepts_range_reads(self):

data = b"sample video bytes"

with ThreadingHTTPServer(("127.0.0.1", 0), file_handler("/token/guide.mp4", data)) as server:

worker = Thread(target=server.serve_forever, daemon=True)

worker.start()

try:

client = HTTPConnection("127.0.0.1", server.server_port, timeout=5)

client.request("GET", "/token/guide.mp4", headers={"Range":"bytes=2-6"})

with client.getresponse() as response:

self.assertEqual(response.status, 206)

self.assertEqual(response.read(), data[2:7])

client.request("GET", "/")

with client.getresponse() as response:

self.assertEqual(response.status, 404)

client.close()

finally:

server.shutdown()

worker.join()



def test_planner_reuses_checked_answer_and_actual_charge(self):

router = Mock()

router.json.return_value = {"id":"gen-1","model":LUNA,"usage":{"cost":0.001},

"choices":[{"finish_reason":"stop","message":{"content":json.dumps("wide")}}]}

with TemporaryDirectory() as work:

args = ("direct","story",{"type":"string","enum":["wide","close"]},19,Path(work),400,lambda value: None)

for _ in range(2):

planner = CloudPlanner(router,LUNA)

self.assertEqual(planner.ask(*args),"wide")

self.assertEqual(planner.receipts[0]["usage"]["cost"],0.001)

self.assertEqual(router.json.call_count,1)

You stopped this response
===== TakeFive/tests/test_performance.py =====

"""The speech layer never needs to invalidate the original selected footage."""

import json

from pathlib import Path

import shutil

import subprocess

import sys

import tempfile

import unittest

from unittest.mock import patch



import numpy as np



ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0,str(ROOT/"generation"))

import performance

from takefive.audio import save_wav

from takefive.casting import read_json

from takefive.production import ffmpeg

from takefive.script import dump





class PerformanceTests(unittest.TestCase):

@unittest.skipUnless((ROOT/"runtime/sync/python.exe").exists(), "Requires local OpenCV review runtime")

def test_native_review_identifies_fixed_lips_even_with_a_visible_face(self):

code = """

import json,sys,numpy as np

sys.path.insert(0,sys.argv[1])

from review_sync import summary

speech = np.repeat([0.,.08,.22,0.],12)

static = np.linspace(.08,.1,len(speech))

moving = static + speech*1.2

print(json.dumps([summary(speech,static),summary(speech,moving),summary(speech,static*np.nan),

summary(speech*0,static),summary(speech[:15],static[:15])]))

"""

out = subprocess.check_output([ROOT/"runtime/sync/python.exe","-I","-B","-c",code,ROOT/"generation"])

flat,active,lost,listener,short = json.loads(out)

self.assertIn("little mouth movement",flat["speech_warning"])

self.assertEqual(flat["single_face"],48)

self.assertIn("untrackable",lost["speech_warning"])

for report in (active,listener,short):

self.assertNotIn("speech_warning",report)



def test_native_retry_replaces_only_the_frozen_mouth_and_preserves_both_receipts(self):

import make_film

with tempfile.TemporaryDirectory() as directory:

project = Path(directory)

direction = {"shots":{"speaker":{"model":"fl2va","seed":13,"prompt":"Turn","speech_retry":"Speak first"},

"listener":{"seed":44}}}

rendered = []

def prepare(project,looks,recipe,*args):

self.assertEqual(recipe["shots"]["speaker"]["prompt"],"Speak first" if rendered else "Turn")

return project/str(len(rendered)),{"direction":recipe,

"shots":{k:{"key":str(v["seed"]),"frames":48} for k,v in recipe["shots"].items()}}

def render(job,plan,models,nodes,keys,*,activity):

rendered.append(list(keys))

job.mkdir()

result = {}

for key in keys:

activity[key] = {"source":"generated","seconds":1}

result[key] = job/(key+".mp4")

result[key].write_bytes(bytes([len(rendered)]))

return result

reviews = [{"speaker":{"speech_warning":"little mouth movement during speech"}},

{"speaker":{"speech_span":.28}}]

with patch.object(make_film.h3,"prepare",side_effect=prepare), \

patch.object(make_film.h3,"render_takes",side_effect=render), \

patch.object(make_film,"inspect",side_effect=lambda *_:dict(black=False,frozen=False,possible_cuts=[])), \

patch.object(performance,"check_dialogue_takes",side_effect=reviews):

takes = make_film.choose_takes(project,project,direction,22)

self.assertEqual(rendered,[["speaker","listener"],["speaker"]])

self.assertEqual(takes["listener"].parent.name,"0")

self.assertEqual(takes["speaker"].parent.name,"1")

report = read_json(project/"take-selection.json")

self.assertEqual(report["flagged_after_selection"],[])

self.assertEqual(report["selected"],{"speaker":1,"listener":0})

a,b = report["attempts"]["speaker"]

self.assertNotEqual(a["seed"],b["seed"])

self.assertIn("speech_warning",a["inspection"]["dialogue"])

self.assertEqual(b["inspection"]["dialogue"]["speech_span"],.28)



@unittest.skipUnless((ROOT/"runtime/sync/python.exe").exists(), "Requires local OpenCV review runtime")

def test_background_movement_can_be_flagged_even_without_reliable_zoom_tracks(self):

with tempfile.TemporaryDirectory() as directory:

project = Path(directory)

shots = project/"edit"/"shots"

shots.mkdir(parents=True)

dump(project/"run.json", {"edit":"edit"})

dump(project/"motion.json", {"shots":{"actor":{"photo_frames":[0,12]},

"doors":{"photo_frames":[0,12]}, "moving":{"photo_frames":[0]},

"native":{"photo_frames":[0],"locked_camera":True}}})

for name, x in (("actor",44), ("doors",0)):

ffmpeg("-f","lavfi","-i","color=c=black:s=108x192:r=24","-frames:v","24",

"-vf",f"drawbox=x={x}:y=0:w=20:h=52:c=white:t=fill:enable='gte(n,8)'",

"-c:v","libx264","-threads","1",shots/(name+".mp4"))

shutil.copyfile(shots/"doors.mp4",shots/"moving.mp4")

shutil.copyfile(shots/"doors.mp4",shots/"native.mp4")

raw = subprocess.check_output([ROOT/"runtime/sync/python.exe","-I","-B",

ROOT/"generation/review_camera.py",project],text=True)

rows = {name:json.loads(record) for name,record in

(line.split(" ",1) for line in raw.splitlines())}

self.assertNotIn("inspect",rows["actor"])

self.assertNotIn("inspect",rows["moving"])

self.assertIn("inspect",rows["doors"])

self.assertIn("inspect",rows["native"])

self.assertGreaterEqual(rows["doors"]["peak_frame"],8)



def test_opening_retry_is_bounded_to_the_untrackable_speaker(self):

with tempfile.TemporaryDirectory() as directory:

root = Path(directory)

stills = {"shots":{n:{"prompt":"looks up","seed":i,"references":["actor","hotel"]}

for i,n in enumerate(("speaker","listener","distant"))}}

review = {"speaker":{"warning":""},"distant":{"warning":"no trackable face"}}

dump(root/"opening-takes.json",{"distant":{"key":"first"}})

with patch.object(performance,"check_openings",return_value=review) as checks,\

patch("opening_frames.render") as render:

self.assertEqual(performance.restage(root,root,stills),["distant"])

self.assertEqual(checks.call_count,2)

render.assert_called_once()

attempts = render.call_args.kwargs["replacements"]

self.assertEqual(list(attempts),["distant"])

self.assertEqual(attempts["distant"]["references"],["actor","hotel"])

self.assertNotEqual(attempts["distant"]["seed"],2)

self.assertEqual(read_json(root/"restaging.json")["replaced"]["distant"]["key"],"first")



def test_auto_and_explicit_selection(self):

with tempfile.TemporaryDirectory() as directory:

root = Path(directory)

self.assertIsNone(performance.resolve(root,"auto"))

with self.assertRaisesRegex(ValueError,"setup_sync"):

performance.resolve(root,"musetalk")

(root/"sync").mkdir()

(root/"sync"/"python.exe").touch()

dump(root/"sync"/"installed.json",{"model":"missing"})

self.assertIsNone(performance.resolve(root,"native"))

self.assertIsNone(performance.resolve(root,"auto"))

with self.assertRaisesRegex(FileNotFoundError,"Missing performance"):

performance.resolve(root,"musetalk")



def test_cache_keys_ignore_unrelated_lines_and_never_animate_listener(self):

with tempfile.TemporaryDirectory() as directory:

root = Path(directory)

(root/"sync").mkdir()

dump(root/"sync"/"installed.json",{})

clip = root/"footage.mp4"

ffmpeg("-f","lavfi","-i","testsrc2=size=90x160:rate=24","-frames:v","24",

"-c:v","libx264","-threads","1",clip)

takes = dict.fromkeys(["first","listener","reply"],clip)

for name in takes:

signal = np.sin(np.arange(48000)*.04)*.1 if name!="listener" else np.zeros(48000)

save_wav(root/(name+"-camera.wav"),signal)

save_wav(root/"reply-camera.wav",np.sin(np.arange(48000)*.03)*.1)

launched = []

actual_run = subprocess.run



def fake_worker(command,**kwargs):

if performance.WORKER not in command:

return actual_run(command,**kwargs)

shots = json.loads(command[-1].read_text(encoding="utf-8"))["shots"]

launched.append([s["name"] for s in shots])

for s in shots:

if s["name"]=="reply" and len(launched)==1:

raise subprocess.CalledProcessError(1,"simulated interruption")

shutil.copyfile(s["video"],s["out"])

dump(Path(s["report"]),{"frames":24})



def run():

return performance.perform(root,takes,root,"engine",root/"cache")



with patch("subprocess.run",side_effect=fake_worker):

with self.assertRaises(subprocess.CalledProcessError):

run()

result = run()

self.assertEqual(result["listener"],clip)

self.assertEqual(result,run())

self.assertEqual(read_json(root/"performances.json")["first"]["action"],"reused")

save_wav(root/"reply-camera.wav",np.sin(np.arange(48000)*.02)*.1)

newer = run()

self.assertEqual(newer["first"],result["first"])

self.assertNotEqual(newer["reply"],result["reply"])

newer["first"].write_bytes(b"changed")

run()

self.assertEqual(launched,[["first","reply"],["reply"],["reply"],["first"]])



===== TakeFive/tests/test_realistic.py =====

"""Continuity constraints unique to the generative video workflow."""

import json

from pathlib import Path

import subprocess

import sys

import tempfile

import unittest

import wave

from array import array



ROOT=Path(__file__).resolve().parents[1]

sys.path.insert(0,str(ROOT/"generation"))

from prepare import voice_stem

from realistic import accept, saved

from takefive.finishing import normalize

from takefive.production import ffmpeg

from takefive.script import binary

from workflows import build_graph





class GenerationTests(unittest.TestCase):

def setUp(self):

cfg=json.loads((ROOT/"generation"/"office.json").read_text())

cast={"employee":{"coat":"rust"},"manager":{"coat":"teal"}}

self.plan={"fps":24,"direction":cfg,"cast":cast,"door":"blue",

"shots":{s:{"guide_frames":193 if s=="manager" else 121,"performance":"Test line."} for s in cfg["shots"]}}



def test_camera_audio_frozen_alongside_motion_guide(self):

g,_=build_graph(self.plan,"manager",{"manager"})

def node(kind):

return next(item["inputs"] for item in g.values() if item["class_type"]==kind)

self.assertEqual(node("LoadAudio")["audio"],"voice-manager.wav")

self.assertEqual(node("LoadVideo")["file"],"edges-manager.mp4")

self.assertEqual(node("EmptyLTXVLatentVideo")["length"],193)

joint=node("LTXVConcatAVLatent")

frozen=g[joint["audio_latent"][0]]

self.assertEqual(frozen["class_type"],"SetLatentNoiseMask")

self.assertEqual(g[frozen["inputs"]["mask"][0]]["inputs"]["value"],0.)

self.assertEqual(g[joint["video_latent"][0]]["class_type"],"LTXVAddGuide")

self.assertEqual(node("LoadImage")["image"],"look-manager.png")

self.assertFalse(any(v["class_type"]=="UNETLoader" for v in g.values()))



def test_wide_uses_both_recurring_people_and_same_interior(self):

g,outputs=build_graph(self.plan,"departure",{"employee","manager","arrival"},only_look=True)

images=[n["inputs"]["image"] for n in g.values() if n["class_type"]=="LoadImage"]

self.assertEqual(images,["layout-departure.png","look-employee.png","look-manager.png","look-arrival.png"])

self.assertEqual(list(outputs.values()),[("look","departure")])

crops = [n["inputs"] for n in g.values() if n["class_type"] == "ImageCrop"]

self.assertEqual([g[c["image"][0]]["inputs"]["image"] for c in crops], images[1:])

self.assertTrue(all(c["width"] < self.plan["direction"]["look_width"] / 2 for c in crops))



def test_exterior_gets_one_actor_and_an_exterior_layout(self):

g, _ = build_graph(self.plan, "street", {"employee", "arrival"}, only_look=True)

images = [n["inputs"]["image"] for n in g.values() if n["class_type"] == "LoadImage"]

self.assertEqual(images, ["layout-street.png", "look-employee.png"])



def test_voice_track_preserves_pause_and_exact_samples_on_both_channels(self):

with tempfile.TemporaryDirectory() as temp:

src,dest=(Path(temp)/n for n in ("in.wav","out.wav"))

with wave.open(str(src),"wb") as w:

w.setparams((1,2,48000,0,"NONE",""))

w.writeframes(array("h",[0,0,2,-100,0]).tobytes())

voice_stem(src,dest,8)

with wave.open(str(dest),"rb") as w:

self.assertEqual((w.getframerate(),w.getnchannels(),w.getnframes()),(48000,2,8))

a=array("h")

a.frombytes(w.readframes(8))

self.assertEqual(a[::2].tolist(),[0,0,2,-100,0,0,0,0])

self.assertEqual(a[1::2],a[::2])



def test_completed_picture_is_saved_and_can_be_reused(self):

with tempfile.TemporaryDirectory() as folder:

root = Path(folder)

movie = root / "engine-take.mp4"

ffmpeg("-f", "lavfi", "-i", "color=black:s=64x64:r=24", "-frames:v", "9",

"-an", "-c:v", "libx264", "-threads", "1", movie)

self.plan["direction"].update(camera_width=64, camera_height=64)

self.plan["shots"]["manager"].update(frames=8, guide_frames=9)

take = accept(movie, root, "picture", "manager", self.plan)

self.assertEqual(take, root / "accepted" / "picture" / "manager.mp4")

self.assertEqual(take.read_bytes(), movie.read_bytes())

self.assertEqual(saved(root, "picture", "manager"), take)



def test_edit_framing_selects_the_requested_part_of_the_take(self):

with tempfile.TemporaryDirectory() as folder:

source, cut = (Path(folder) / name for name in ("source.mp4", "cut.mp4"))

ffmpeg("-f", "lavfi", "-i", "color=red:s=128x72:r=24",

"-vf", "drawbox=x=64:y=0:w=64:h=72:color=blue:t=fill",

"-frames:v", "4", "-c:v", "libx264", "-threads", "1", source)

normalize(source, cut, 128, 4, [0.5, 0, 0.5, 1])

pixel = subprocess.check_output([binary("ffmpeg"), "-v", "error", "-i", str(cut),

"-vf", "scale=1:1", "-frames:v", "1", "-pix_fmt",

"rgb24", "-f", "rawvideo", "-"])

self.assertLess(pixel[0], 15)

self.assertGreater(pixel[2], 240)



def test_locked_background_preserves_motion_only_inside_the_outline(self):

with tempfile.TemporaryDirectory() as folder:

source, cut = (Path(folder) / name for name in ("source.mp4", "cut.mp4"))

ffmpeg("-f", "lavfi", "-i", "color=red:s=128x72:r=24",

"-vf", "drawbox=x=0:y=0:w=iw:h=ih:color=blue:t=fill:enable='gte(n,1)'",

"-frames:v", "4", "-c:v", "libx264", "-threads", "1", source)

normalize(source, cut, 128, 4, {"moving_region": [[0,0],[.5,0],[.5,1],[0,1]]})

pixels = subprocess.check_output([binary("ffmpeg"), "-v", "error", "-i", str(cut),

"-vf", r"select=eq(n\,3)", "-frames:v", "1",

"-pix_fmt", "rgb24", "-f", "rawvideo", "-"])

left, right = ((36*128+x)*3 for x in (20,106))

self.assertGreater(pixels[left+2], 235)

self.assertLess(pixels[left], 20)

self.assertGreater(pixels[right], 235)

self.assertLess(pixels[right+2], 20)



def test_reaction_lead_preserves_the_spoken_frames_and_edit_length(self):

with tempfile.TemporaryDirectory() as folder:

source, cut = (Path(folder)/name for name in ("raw.mp4","cut.mp4"))

ffmpeg("-f","lavfi","-i","nullsrc=s=64x64:r=24","-vf","geq=lum='16+12*N':cb=128:cr=128",

"-frames:v","16","-c:v","libx264","-threads","1",source)

normalize(source, cut, 64, 12, {"reaction_lead":{"source_frame":8,"resume_frame":4,"blend_frames":2}})

def levels(p):

return subprocess.check_output([binary("ffmpeg"),"-v","error","-i",str(p),"-vf","scale=1:1",

"-pix_fmt","gray","-f","rawvideo","-"])

original, edited = levels(source), levels(cut)

self.assertEqual(len(edited), 12)

for i in range(4):

self.assertAlmostEqual(edited[i], original[8+i], delta=3)

for i in range(6,12):

self.assertAlmostEqual(edited[i], original[i], delta=3)



===== TakeFive/tests/test_scene_director.py =====

"""Scene direction must preserve writer choices and bound spending."""

from copy import deepcopy

from pathlib import Path

from types import SimpleNamespace

from unittest.mock import Mock, patch

import json

import tempfile

import unittest



from takefive.scene_director import direct, review, specification

from takefive.screenplay import screenplay

from steering.openrouter_client import budgeted_request



ROOT = Path(__file__).resolve().parents[1]

SCRIPT = (ROOT/"examples/spare-key/01-directed.txt").read_text(encoding="utf8")



class SceneTests(unittest.TestCase):

def setUp(self):

self.plan = screenplay(SCRIPT)

self.args = SimpleNamespace(reuse_direction=None,director_model=None,seed=4101)



def test_immutable_script_and_camera_locks(self):

before = deepcopy(self.plan["shots"])

notes = direct(self.plan,self.args)

for original,s in zip(before,self.plan["shots"],strict=True):

for field in ("id","place","props","action","lines"):

self.assertEqual(s[field],original[field])

if original.get("camera_lock"):

self.assertNotIn("coverage",s)

self.assertEqual(s["camera"],original["camera"])

self.assertIn(s["id"],notes)

self.assertEqual(self.plan["shots"][3]["performance"]["response"],"release")

self.assertEqual(self.plan["shots"][3]["lines"][-1]["delivery"],"across_cut")



def test_schema_rejects_changed_lock_unknown_gesture_and_missing_beat(self):

_,schema,local = specification(self.plan)

for field,value in (("coverage","tight"),("response","dance")):

wrong = deepcopy(local)

wrong["shot001"][field] = value

with self.assertRaises(ValueError):

review(wrong,schema)

local.pop("shot001")

with self.assertRaises(ValueError):

review(local,schema)



def test_saved_direction_edit_and_stale_script(self):

with tempfile.TemporaryDirectory() as tmp:

direct(self.plan,self.args)

self.args.reuse_direction = Path(tmp)/"director.json"

self.plan["scene_direction"]["decisions"]["shot004"]["cue"] = "before"

self.args.reuse_direction.write_text(json.dumps(self.plan),encoding="utf8")

fresh = screenplay(SCRIPT)

direct(fresh,self.args)

self.assertEqual(fresh["shots"][3]["performance"]["cue"],"before")

with self.assertRaisesRegex(ValueError,"Scene changed"):

direct(screenplay(SCRIPT.replace("Rose","Rosa")),self.args)



def test_revise_only_dependent_beats_offline(self):

with tempfile.TemporaryDirectory() as tmp:

direct(self.plan,self.args)

saved = self.plan["scene_direction"]

saved["decisions"]["shot007"]["reason"] = "Keep the visitor in focus."

saved["decisions"]["shot004"]["reason"] = "Stale reading from earlier dialogue."

self.args.reuse_direction = Path(tmp)/"director.json"

self.args.reuse_direction.write_text(json.dumps(self.plan),encoding="utf8")

self.args.reuse_unchanged = True

fresh = screenplay(SCRIPT.replace("Rose","Rosa"))

with patch("steering.openrouter_client.OpenRouter",side_effect=AssertionError):

direct(fresh,self.args)

result = fresh["scene_direction"]

self.assertEqual(result["revised"],["shot003","shot004","shot005"])

self.assertEqual(result["decisions"]["shot007"],saved["decisions"]["shot007"])

self.assertNotEqual(result["decisions"]["shot004"],saved["decisions"]["shot004"])



def test_budget_includes_failed_calls_and_deduplicates_cached_receipts(self):

with tempfile.TemporaryDirectory() as tmp:

path = Path(tmp)

router = Mock()

payload = {"provider":{"max_price":{"prompt":.3,"completion":1}},"max_completion_tokens":4000}

router.json.return_value = {"id":"test","usage":{"cost":.60}}

receipt = budgeted_request(router,payload,path,1)

(path/"copy.json").write_text(json.dumps({"receipt":receipt}))

with self.assertRaises(ValueError):

budgeted_request(router,payload,path,.601)

router.json.side_effect = TimeoutError

with self.assertRaises(TimeoutError):

budgeted_request(router,payload,path,1)

with self.assertRaises(ValueError):

budgeted_request(router,payload,path,.61)

self.assertEqual(router.json.call_count,2)



def test_automatic_shoulder_and_offscreen_listener(self):

plan = screenplay(SCRIPT)

direct(plan,self.args)

focus = plan["shots"][1]

self.assertEqual(focus["coverage"],"shoulder")

self.assertEqual(focus["partner"],"Eli")

self.assertEqual(focus["visible"],["June"])

self.assertEqual(plan["shots"][5]["visible"],[])



def test_bridge_crosses_cut_once_without_listener_speech(self):

import numpy as np

from takefive.story_audio import write_performances, read_wav

with tempfile.TemporaryDirectory() as tmp:

folder = Path(tmp)

with patch("takefive.story_audio.performance",return_value=np.full(48000,.24)):

timing,events = write_performances(self.plan["shots"],folder,folder/"cache",17)

event = next(e for e in events if e["delivery"]=="across_cut")

boundary = timing["starts"][4]*2000

self.assertLess(event["at_sample"],boundary)

tail = event["at_sample"]+event["samples"]-boundary

self.assertGreater(tail,0)

mix,_ = read_wav(folder/"mix.wav")

listener,_ = read_wav(folder/"shot005-camera.wav")

self.assertGreater(float(np.mean(abs(mix[boundary:boundary+tail]))),.15)

self.assertFalse(listener[:tail].any())

self.assertEqual(len(events),9)



def test_rejected_first_plan_and_correction_do_not_rebill(self):

_,_,answer = specification(self.plan)

self.args.director_model = "deepseek/deepseek-v4-flash-0731"

self.args.director_budget = 1

self.args.director_key_file = None

def reply(key,data):

return dict(id=key,model=self.args.director_model,usage={"cost":.01},

choices=[dict(finish_reason="stop",message={"content":json.dumps(data)})])

with tempfile.TemporaryDirectory() as tmp, patch("takefive.scene_director.WORK",Path(tmp)), patch("steering.openrouter_client.OpenRouter") as router:

router.return_value.json.side_effect = [reply("bad",{}),reply("fixed",answer)]

for _ in range(2):

direct(screenplay(SCRIPT),self.args)

self.assertEqual(router.return_value.json.call_count,2)



def test_word_cut_is_not_spoken_and_needs_a_listener(self):

line = self.plan["shots"][3]["lines"][-1]

self.assertEqual((line["text"],line["cut_before"]),("You held my hand.","my hand."))

for value in ["[cut] My hand.", "You [cut] held [cut] my hand.", "You he[cut]ld my hand."]:

with self.assertRaises(ValueError):

screenplay(SCRIPT.replace("You held [cut] my hand.",value))

with self.assertRaises(ValueError):

screenplay(SCRIPT.split("June looks up")[0])



def test_word_cut_aligns_against_the_complete_take(self):

import numpy as np

from takefive.story_audio import word_boundary

def tone(n,hz):

return .2*np.sin(np.arange(n)*hz*(2*np.pi/48000))

line = self.plan["shots"][3]["lines"][-1]

signal = np.concatenate([tone(14400,400),tone(33600,2350)])

with patch("takefive.story_audio.performance",side_effect=[tone(17000,400),tone(28000,2350)]):

self.assertAlmostEqual(word_boundary(line,signal,None),14400,delta=1200)



def test_occluded_shoulder_falls_back_once(self):

from steering.episode import verify_framing

shot = {"id":"cut","camera":{"coverage":"shoulder","partner":"A","focus":"B"},

"actors":{"A":{},"B":{}}}

stage = {"shots":[shot]}

face = dict(face=[.5,.6,2],top=[.5,.8,2],shoulders=[])

sample = dict(objects={},people={"A":face,"B":face})

timeline = {"cut":{"projection":[sample]*3}}

self.assertEqual(verify_framing(stage,timeline,True),["cut"])

self.assertEqual(shot["camera"]["coverage"],"angled")

self.assertNotIn("A",shot["actors"])

face["top"][1] = 1.1

with self.assertRaisesRegex(ValueError,"safe area"):

verify_framing(stage,timeline,False)



def test_checked_in_hotel_plan_is_replayable_offline(self):

from takefive.scene_director import shot_list

self.args.reuse_direction = ROOT/"examples/spare-key/01-direction.json"

direct(self.plan,self.args)

eli = self.plan["shots"][3]

self.assertEqual(eli["coverage"],"shoulder")

self.assertEqual(eli["end_frame_note"],"free")

self.assertIn("shot004-l2",shot_list(self.plan))



def test_fresh_two_shot_and_insert_share_prop(self):

script = (ROOT/"examples/01-last-train.txt").read_text(encoding="utf8")

plan = screenplay(script)

direct(plan,self.args)

shared,_,insert = plan["shots"][:3]

self.assertEqual(shared["coverage"],"pair")

self.assertEqual(shared["props"],{"envelope":"Office"})

self.assertEqual(shared["props"],insert["props"])

self.assertEqual(insert["camera"],"insert")



===== TakeFive/tests/test_screenplay.py =====

from pathlib import Path

import tempfile

import unittest



from PIL import Image



from takefive.casting import cast, freeze, load_actor, materialize, read_json, save_actor

from takefive.screenplay import is_screenplay, screenplay



STORY = """Title: Platform Six

Cast Inez (Kristin): Dark curly hair.

Wardrobe Inez: Red coat.

Cast Glen (Ryan): Shaved head and moustache.

Location Hall: White marble lobby

Prop ticket: Gold paper ticket

Holder ticket: Inez

INT. Hall

Inez (bitter): I paid for it.

Inez (bridge): You were never here.

Glen (beat): You knew?



Inez passes Glen the ticket.

Holder ticket: Glen

EXT. Station

Glen holds the ticket.

Inez (off): I signed it.

"""





class ScreenplayTests(unittest.TestCase):

def test_end_frame_is_visual_only_and_scoped_to_one_cut(self):

story = "Cast June (Kristin): Red hair.\nINT. Lobby\nJune waves.\nEnd frame: Hand at rest.\n\nJune: Hi."

a,b = screenplay(story)["shots"]

self.assertEqual(a["end_frame_note"],"Hand at rest.")

self.assertNotIn("Hand at rest",a["action"])

self.assertNotIn("end_frame_note",b)



def test_front_desk_timing_and_guide(self):

from unittest.mock import patch

import numpy as np

from takefive.story_audio import write_performances, FRAME, RATE

from takefive.audio import read_wav

from steering.episode import stage_plan



script = Path(__file__).resolve().parents[1]/"examples/spare-key/01-front-desk.txt"

plan = screenplay(script.read_text(encoding="utf8"))

with tempfile.TemporaryDirectory() as tmp:

path = Path(tmp)

tone = np.full(RATE//2,.1)

with patch("takefive.story_audio.performance",return_value=tone):

clock,events = write_performances(plan["shots"],path,path/"cache",41)

shots = stage_plan(plan,clock,events)["shots"]

self.assertEqual(shots[0]["actors"]["Eli"]["to"],"work")

self.assertEqual(shots[0]["camera"]["focus"],"Eli")

june = shots[0]["actors"]["June"]

self.assertEqual((june["from"],june["to"]),("staff_back","staff"))

self.assertGreater(june["smile"],0)

self.assertNotIn("smile",shots[0]["actors"]["Eli"])

self.assertEqual(shots[1]["actors"]["June"]["from"],"carry")

self.assertEqual(shots[1]["actors"]["June"]["smile"],0)

self.assertNotIn("smile",shots[2]["actors"]["June"])

self.assertTrue(shots[2]["actors"]["June"]["typing"])

self.assertEqual(shots[5]["hands"],["June","Eli"])

self.assertTrue(shots[5]["slide"])

self.assertEqual(shots[5]["placement"],"table")

self.assertEqual(shots[3]["actors"]["Eli"]["from"],"carry")

self.assertEqual(shots[4]["actors"]["June"]["from"],"carry")

self.assertIn("brass grid",plan["shots"][1]["view"])

self.assertIn("glass entrance",plan["shots"][3]["view"])

self.assertEqual(events[1]["at_sample"],(clock["starts"][2]+2)*FRAME)

self.assertEqual(events[3]["at_sample"]-events[2]["at_sample"],len(tone)+3*FRAME)

dry,_ = read_wav(path/"shot003-camera.wav")

mix,_ = read_wav(path/"mix.wav")

a = clock["starts"][2]*FRAME

self.assertGreater(np.max(abs(mix[a:a+2*FRAME])),.02)

self.assertEqual(np.max(abs(dry[:2*FRAME])),0)

self.assertTrue(np.allclose(dry[2*FRAME:2*FRAME+len(tone)],tone,atol=.0001))



def test_serial_keeps_the_two_roles_and_changes_one_look_after_the_cut(self):

root = Path(__file__).resolve().parents[1]/"examples"/"spare-key"

state = None

for episode in range(1,5):

result = screenplay((root/f"{episode:02}.txt").read_text(encoding="utf-8"),state)

state = result["state"]

self.assertEqual(len(state["history"]),episode)

self.assertEqual({k:v["voice"] for k,v in state["people"].items()},

{"Eli":"Ryan","June":"Kristin"})

if episode==3:

prior = state

self.assertEqual(len(result["shots"]),21)

self.assertEqual(sum(len(s["lines"]) for s in result["shots"]),29)

memory, reaction = result["shots"][5:7]

self.assertEqual(memory["camera"], "insert")

self.assertEqual(memory["props"], {"pendant": "Memory"})

self.assertEqual(memory["visible"], [])

self.assertEqual([line["mode"] for line in memory["lines"]], ["offscreen", "offscreen"])

self.assertEqual(memory["lines"][-1]["delivery"], "across_cut")

self.assertEqual((reaction["place"], reaction["visible"]), ("Corridor", ["June"]))

self.assertEqual(result["shots"][1]["wardrobe"]["Eli"],prior["people"]["Eli"]["wardrobe"])

self.assertNotEqual(result["shots"][3]["wardrobe"]["Eli"],prior["people"]["Eli"]["wardrobe"])

self.assertEqual(prior["people"]["June"],state["people"]["June"])

self.assertEqual(prior["props"]["key"]["owner"],"June")

self.assertEqual(result["shots"][9]["props"],{"key":"Corridor"})

self.assertEqual(state["props"]["key"]["owner"],"Corridor")

self.assertEqual(state["props"]["envelope"]["owner"],"June")

self.assertEqual(state["places"]["Landing"],prior["places"]["Landing"])

self.assertEqual(result["shots"][13]["lines"][-1]["spoken_text"],"Ee-lie's father made me choose.")



def test_continuation_needs_no_repeat_cast_or_scene_heading(self):

prior = screenplay(STORY)["state"]

for text in ("Inez: Hello.", " Glen (off): Wait.", "Wardrobe Glen: Suit\nGlen walks in.",

" Camera: close\nGlen listens."):

self.assertTrue(is_screenplay(text, prior))

self.assertFalse(is_screenplay('Glen turns to Inez and says, "Wait."', prior))

self.assertFalse(is_screenplay("It is 7:15 in the morning."))



def test_pronunciation_travels_with_series_without_changing_printed_words(self):

plan = screenplay("Cast Kay (Kristin): Dark hair\nPronounce Eli: Ee-lie\nINT. Room\nKay: Eli, is that Elisa?")

line = plan["shots"][0]["lines"][0]

self.assertEqual(line["text"],"Eli, is that Elisa?")

self.assertEqual(line["spoken_text"],"Ee-lie, is that Elisa?")

later = screenplay("Kay: Eli.",plan["state"])

self.assertEqual(later["shots"][0]["lines"][0]["spoken_text"],"Ee-lie.")



def test_story_state_and_camera_follow_the_script(self):

plan = screenplay(STORY)

first, reverse, transfer, station = plan["shots"]

self.assertEqual(first["visible"],["Inez"])

self.assertEqual(first["lines"][1]["delivery"],"across_cut")

self.assertEqual(reverse["visible"],["Glen"])

self.assertEqual(transfer["props"],{"ticket":"Inez"})

self.assertEqual(station["props"],{"ticket":"Glen"})

self.assertEqual(station["visible"],["Glen"])

later = screenplay("Wardrobe Inez: Blue jacket.\nInez holds out her hand.\nInez: The ticket, please.",

plan["state"], offset=4)

self.assertEqual(later["shots"][0]["wardrobe"]["Inez"],"Blue jacket.")

self.assertEqual(later["shots"][0]["place"],"Station")

self.assertEqual(later["shots"][0]["id"],"shot005")

self.assertEqual(plan["state"]["people"]["Inez"]["wardrobe"],"Red coat.")



def test_bad_names_are_rejected_before_render(self):

for extra in ["Unknown: What?", "Holder ticket: Nobody", "Voice Glen: Someone", "Hold: -3"]:

with self.subTest(extra=extra),self.assertRaises(ValueError):

screenplay(STORY+"\n"+extra)



def test_recast_keeps_face_and_voice_but_leaves_film_state_behind(self):

with tempfile.TemporaryDirectory() as folder:

project = Path(folder)

library = project/"library"

plan = screenplay(STORY)

cast(plan,library,{},{})

(project/"looks").mkdir()

for person in ("inez","glen"):

Image.new("RGB",(8,12),"red").save(project/"looks"/f"face_{person}.png")

freeze(project,plan,["face_inez","face_glen"])

version = save_actor(project,library,"Inez","star")

self.assertEqual(load_actor(library,"star")[0], version)

other = screenplay("Cast Kay (Ryan): New face\nWardrobe Kay: Green suit\nINT. Bank\nKay: Hello.")

sources = cast(other,library,{"Kay":version},{})

self.assertEqual(set(sources),{"face_kay"})

self.assertEqual(other["shots"][0]["lines"][0]["voice"],"Kristin")

self.assertEqual(other["state"]["people"]["Kay"]["appearance"],"Dark curly hair.")

self.assertEqual(other["shots"][0]["wardrobe"]["Kay"],"Green suit")

self.assertEqual(other["state"]["props"],{})

second = project/"second"

second.mkdir()

materialize(second,sources)

freeze(second,other,sources)

old = read_json(second/"continuity.json")

sources["face_kay"].write_bytes(b"bad")

with self.assertRaisesRegex(ValueError,"changed reference"):

load_actor(library,"star")

episode = screenplay("Kay: Again.",old)

inherited = cast(episode,library,{},{"Kay":"Ryan"},second)

self.assertEqual(episode["shots"][0]["lines"][0]["voice"],"Ryan")

self.assertEqual(set(inherited),{"face_kay"})



===== TakeFive/tests/test_social.py =====

"""Social mastering checks use an encoded timeline and a real FFmpeg caption pass."""

from pathlib import Path

import tempfile

import unittest

from unittest.mock import patch



import numpy as np



from takefive.audio import save_wav

from takefive.finishing import checksum

from takefive.production import ffmpeg, probe, verify_film

from takefive.script import dump

from takefive.social import captions, export, timestamp





class DeliveryTests(unittest.TestCase):

def test_caption_breaks_retain_every_word_and_do_not_overlap(self):

line = "You took my wedding ring, buried it in the garden and told me it had never been there."

audio = np.zeros(7*48000)

events = [{"at_sample":25700,"samples":220000,"text":line,"mode":"onscreen"},

{"at_sample":260000,"samples":62000,"text":"You knew?","mode":"offscreen"}]

cues = captions(events,audio)

self.assertEqual(" ".join(s for c in cues for s in c[2]),line+" You knew?")

self.assertEqual(cues[-1][3],"offscreen")

for i,(start,stop,parts,_) in enumerate(cues):

self.assertLess(start,stop)

self.assertLessEqual(len(parts),2)

self.assertLessEqual(stop,cues[i+1][0] if i+1<len(cues) else 7.)

self.assertEqual(timestamp(59.9999),"00:01:00,000")

self.assertEqual(timestamp(60.001,True),"0:01:00.00")

with self.assertRaises(ValueError):

captions(events,np.zeros(180000))



def test_social_export_is_separate_verifiable_and_reusable(self):

with tempfile.TemporaryDirectory() as work:

project = Path(work)

movie = project/"film.mp4"

save_wav(project/"mix.wav",np.sin(np.arange(96000)*.03)*.12)

ffmpeg("-f","lavfi","-i","testsrc2=size=180x320:rate=24","-i",project/"mix.wav",

"-t","2","-c:v","libx264","-threads","1","-c:a","aac",movie)

original = checksum(movie)

dump(project/"run.json",{"sha256":original,"media":verify_film(movie,48,180,320)})

dump(project/"dialogue.json",[{"at_sample":18000,"samples":50000,"text":"Keep the key.","mode":"offscreen"}])

dump(project/"scene.json",{"title":"Check in - The Room"})

delivered = export(project,2)

self.assertEqual(verify_film(delivered,48,720,1280)["seconds"],2.)

self.assertEqual(next(s for s in probe(delivered)["streams"] if s["codec_type"]=="audio")["channels"],2)

self.assertIn("Keep the key.",(delivered.parent/"captions.srt").read_text(encoding="utf-8"))

modified = delivered.stat().st_mtime_ns

self.assertEqual(delivered,export(project,2))

self.assertEqual(modified,delivered.stat().st_mtime_ns)

with patch("takefive.social.captions",side_effect=AssertionError("Unexpected subtitle pass")):

clean = export(project,2,overlay=False)

self.assertNotEqual(clean,delivered)

self.assertFalse((clean.parent/"captions.ass").exists())

self.assertEqual(verify_film(clean,48,720,1280)["seconds"],2.)

self.assertEqual(delivered.stat().st_mtime_ns,modified)

self.assertEqual(original,checksum(movie))



===== TakeFive/tests/test_steering.py =====

import sys

import unittest

from pathlib import Path

from unittest.mock import patch



ROOT = Path(__file__).resolve().parents[1]

sys.path[:0] = [str(ROOT),str(ROOT/"generation")]

from steering.blocking import directed_poses, get_beats, split_cuts

from steering.guide_bundle import guide_length

from steering.take_inputs import frame_map

from workflows import Graph, motion_graph





class SteeringTests(unittest.TestCase):

def test_retimed_control_keeps_endpoints_and_padded_tail(self):

original = frame_map(120,121,0)

delayed = frame_map(120,121,42)

self.assertEqual(original,list(range(120))+[119])

self.assertEqual(delayed[:43],[0]*43)

self.assertGreater(delayed[43],0)

self.assertEqual(delayed[-2:],[119,119])

self.assertEqual(delayed,sorted(delayed))

with self.assertRaises(ValueError):

frame_map(120,121,119)



def test_model_padding_preserves_the_edit_lengths(self):

self.assertEqual([guide_length(n) for n in (1,120,121,192,240)],[1,121,121,193,241])



def test_explicit_cuts_ignore_camera_words_in_spoken_lines(self):

text = 'INT. ROOM\nNia says, "Cut to me. Outside, now." Cut to Ren. He nods. Outside, Ren walks away.'

beats = split_cuts(text)

self.assertEqual(len(beats),3)

self.assertIn('"Cut to me. Outside, now."',beats[0])

self.assertTrue(beats[2].startswith("Outside,"))



def test_prose_partition_preserves_every_sentence_and_quote(self):

text = 'Nia hears a radio. It says, "Stop. Now." She looks up. Ren opens the door.'

with patch("steering.blocking.ask",return_value={"people":[],"places":[]}):

_, beats = get_beats(text,3,1,Path("."))

self.assertEqual(" ".join(beats),text)

self.assertIn('It says, "Stop. Now."',beats[0])



def test_explicit_times_and_interior_poses(self):

cues = directed_poses("at frame 19 she raises her hand and then she points at 2.5 seconds",120)

self.assertEqual([(k["pose"],k["frame"]) for k in cues],[("raise_hand",19),("point",60)])

with self.assertRaises(ValueError):

directed_poses("at frame 120 she nods",120)



def test_timed_images_are_optional_and_keep_the_full_motion_guide(self):

for keys in ([],[(49,"pose-a.png",.9),(81,"pose-b.png",.8)]):

graph = Graph()

motion_graph(graph,"a walker","",640,384,24,121,"guide.mp4",1.,"silent.wav",9,8,"test",keyframes=keys)

nodes = list(graph.nodes.values())

guide = [n["inputs"] for n in nodes if n["class_type"]=="LTXVAddGuide"]

self.assertEqual([g["frame_idx"] for g in guide],[0]+[k[0] for k in keys])

self.assertIn("iclora_parameters",guide[0])

self.assertTrue(all("iclora_parameters" not in g for g in guide[1:]))

self.assertEqual([n["inputs"]["image"] for n in nodes if n["class_type"]=="LoadImage"],[k[1] for k in keys])

self.assertFalse(any(n["class_type"]=="LTXVImgToVideoInplace" for n in nodes))



===== TakeFive/tests/test_text_film.py =====

from pathlib import Path

import re

import sys

import tempfile

import unittest

from unittest.mock import patch



import numpy as np



ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0,str(ROOT/"generation"))

from story_pictures import recipes

from takefive.audio import read_wav, save_wav

from takefive.director import delivery_modes, dialogue_slots

from takefive.story_audio import FRAME, RATE, write_audio





class TextFilmTests(unittest.TestCase):

def test_receiver_and_face_to_face_dialogue_use_different_guides(self):

self.assertEqual(delivery_modes("The baker hands over the parcel. The customer asks, "),["onscreen"])

self.assertIn("radio",delivery_modes("A message crackles on the intercom. It says, "))

self.assertEqual(delivery_modes("The presenter speaks into the microphone, "),["onscreen"])

self.assertIn("offscreen",delivery_modes("A woman calls from behind the screen, "))



def test_repeated_quotes_have_distinct_ordered_places(self):

story = 'Lena whispers “Ready?” She waits. A light flashes across the harbor. Omar replies "Ready?"'

quoted = list(re.finditer(r'["“]([^"“”]+)["”]',story))

slots = dialogue_slots(story,quoted,5)

self.assertEqual(list(slots.values()),quoted)

self.assertGreater(max(slots),min(slots))



def test_crosscut_dialogue_is_audible_and_the_listener_gets_a_dry_guide(self):

people = [dict(name="Lena",appearance="Black bob and red jacket",voice="Kristin"),

dict(name="Omar",appearance="Grey beard and boots",voice="Ryan")]

sample = np.sin(2*np.pi*300*np.arange(RATE*2)/RATE)*.6

def shot(person,delivery,mode):

return dict(seconds=5,line="Wait.",speaker=person,mode=mode,visible=[person],delivery=delivery,

cue="none",place="Ferry",camera="medium",opening="The ferry rocks.",action="Looks up.")

shots = [shot("Lena","across_cut","onscreen"),shot("Omar","after_beat","onscreen"),

shot("Lena","early","radio")]

scene = dict(people=people,places=[dict(name="Ferry",appearance="Steel cabin.")],shots=shots)

with tempfile.TemporaryDirectory() as folder:

out = Path(folder)

source = out/"raw.wav"

save_wav(source,sample)

with patch("takefive.story_audio.speech",return_value=(source,sample,[])):

timing = write_audio(scene,["a","b","c"],out,out/"cache",7)

cut = timing["starts"][1]*FRAME

self.assertLess(timing["speech_samples"][0],cut)

self.assertGreater(timing["speech_samples"][0]+len(sample),cut+RATE//3)

self.assertGreater(np.abs(read_wav(out/"mix.wav")[0][cut:cut+RATE//3]).max(),.35)

self.assertEqual(np.abs(read_wav(out/"b-camera.wav")[0][:RATE//2]).max(),0)

self.assertEqual(np.abs(read_wav(out/"c-camera.wav")[0]).max(),0)

stills,motion = recipes(scene,["a","b","c"],timing,7,"Soft daylight.")

available = set()

for key,item in stills["shots"].items():

self.assertTrue(set(item["references"])<=available)

available.add(key)

self.assertEqual(stills["shots"]["c"]["references"],["set01","person01"])

self.assertNotEqual(motion["shots"]["a"]["seed"],motion["shots"]["b"]["seed"])

self.assertEqual(motion["shots"]["b"]["cast"],["person02"])





if __name__ == "__main__":

unittest.main()



===== TakeFive/tests/test_vertical.py =====

"""Exercise portrait mastering with real video and a continuous soundtrack."""

from pathlib import Path

import tempfile

import unittest

import subprocess



import numpy as np

from PIL import Image



from takefive.audio import save_wav

from takefive.extension import prefix, prepend

from takefive.finishing import checksum, finish, sample, write_shot_list

from takefive.casting import read_json

from takefive.production import ffmpeg, verify_film

from takefive.review import check_timestamps

from takefive.script import binary, dump





class VerticalEditTests(unittest.TestCase):

def test_review_detects_one_late_frame_even_with_correct_duration_and_rate(self):

with tempfile.TemporaryDirectory() as directory:

movie = Path(directory)/"late.mp4"

ffmpeg("-f", "lavfi", "-i", "testsrc2=size=90x160:rate=24", "-frames:v", "24",

"-vf", r"settb=1/24000,setpts=PTS+16*eq(N\,6)", "-enc_time_base", "filter",

"-fps_mode", "passthrough", "-video_track_timescale", "24000", "-c:v", "libx264", movie)

with self.assertRaisesRegex(ValueError, r"frame 6 .*0\.667 ms"):

check_timestamps(movie, 24)



def test_three_minute_shot_list_has_no_accumulated_rounding_error(self):

with tempfile.TemporaryDirectory() as directory:

root = Path(directory)

lengths = [71] * 60 + [60]

write_shot_list(root, [f"shot{k:03}" for k in range(len(lengths))], lengths)

rows = (root/"edit.ffconcat").read_text().splitlines()

durations = [int(row.split()[1][:-2]) for row in rows if row.startswith("duration ")]

self.assertEqual(len(durations),len(lengths))

self.assertEqual(sum(durations),180_000_000)



def test_portrait_padding_is_trimmed_and_board_preserves_orientation(self):

with tempfile.TemporaryDirectory() as directory:

root = Path(directory)

names = ["speaker", "listener"]

dump(root/"scene.json", {"shots": [{"id": key} for key in names]})

timing = {"frames": 24, "lengths": [14,10], "starts": [0,14]}

dump(root/"render.json", {"width": 180, "height": 320, "timing": timing, "shot_keys": {}})

save_wav(root/"mix.wav", np.sin(2*np.pi*330*np.arange(48000)/48000) * .25)

(root/"edit.ffconcat").write_text("ffconcat version 1.0\nfile shots/speaker.mp4\nfile shots/listener.mp4\n")

footage = root/"raw.mp4"

ffmpeg("-f", "lavfi", "-i", "testsrc2=size=176x320:rate=24", "-frames:v", "22",

"-c:v", "libx264", "-threads", "1", footage)

tagged = root/"tagged.mp4"

ffmpeg("-i",footage,"-c:v","libx264","-colorspace","bt709","-color_trc","iec61966-2-1",

"-color_primaries","bt709",tagged)

takes = dict(zip(names,[footage,tagged]))

clip = sample(root,"listener",tagged)

self.assertEqual(verify_film(clip,10,180,320)["frames"],10)

self.assertFalse((root/"film.mp4").exists())

edit = finish(root,root/"edits",takes,"portrait test")

self.assertEqual(verify_film(edit/"film.mp4",24,180,320)["seconds"], 1.0)

check_timestamps(edit/"film.mp4", 24)

# AAC duration and nominal frame rate can both be correct while a

# rounded MP4 duration still offsets every frame after the cut.

stamps = subprocess.check_output([binary("ffprobe"),"-v","error","-select_streams","v:0",

"-show_entries","packet=pts","-of","csv=p=0",edit/"film.mp4"], text=True)

self.assertEqual(sorted(map(int, stamps.splitlines())),list(range(0,24000,1000)))

tags = subprocess.check_output([binary("ffprobe"),"-v","error","-select_streams","v:0",

"-show_entries","frame=color_space,color_primaries,color_transfer","-of","csv=p=0",

edit/"film.mp4"],text=True).splitlines()

self.assertEqual({t.rstrip(",") for t in tags if t},{"bt709,bt709,bt709"})

with self.assertRaises(ValueError):

verify_film(edit/"film.mp4",24,180)

with Image.open(edit/"board.jpg") as board:

self.assertEqual(board.size, (360,346))

self.assertEqual(finish(root,root/"edits",takes,"portrait test"), edit)



def test_extend_retains_encoded_shot_and_offsets_words_by_exact_samples(self):

with tempfile.TemporaryDirectory() as directory:

first,second = (Path(directory)/n for n in ("first","second"))

for project,name in ((first,"s1"),(second,"s2")):

project.mkdir()

(project/"voices").mkdir()

(project/"looks").mkdir()

Image.new("RGB",(9,16)).save(project/"looks"/(name+".png"))

dump(project/"scene.json", {"shots":[{"id":name}]})

timing = {"frames":24,"lengths":[24],"starts":[0]}

dump(project/"render.json", {"width":90,"height":160,"timing":timing,"shot_keys":{}})

dump(project/"dialogue.json",[{"shot":name,"at_sample":123}])

save_wav(project/"mix.wav",np.zeros(48000))

save_wav(project/(name+"-camera.wav"),np.zeros(48000))

(project/"edit.ffconcat").write_text(f"ffconcat version 1.0\nfile shots/{name}.mp4\n")

footage = first/"raw.mp4"

ffmpeg("-f","lavfi","-i","testsrc2=size=90x160:rate=24","-frames:v","24",

"-c:v","libx264","-threads","1",footage)

old = finish(first,first/"edits",{"s1":footage},"first")

(first/"film.mp4").write_bytes((old/"film.mp4").read_bytes())

old_hash = checksum(old/"shots"/"s1.mp4")

dump(first/"run.json",{"edit":str(old.relative_to(first)),"sha256":checksum(first/"film.mp4"),

"media":{"width":90,"height":160,"frames":24},"edit_sha256":{"s1":old_hash}})

with self.assertRaises(ValueError):

prefix(first,180,320)

prepend(prefix(first,90,160),second,first)

extended = finish(second,second/"edits",{"s2":footage},"longer edit")

self.assertEqual(checksum(extended/"shots"/"s1.mp4"), old_hash)

self.assertEqual(read_json(second/"dialogue.json")[1]["at_sample"],48123)

self.assertEqual(verify_film(extended/"film.mp4",48,90,160)["seconds"],2.)

(old/"shots"/"s1.mp4").write_bytes(b"damaged")

with self.assertRaises(ValueError):

prefix(first,90,160)



===== TakeFive/WRITING.md =====

# Write an episode



Save a plain UTF-8 text file as `01.txt` in a folder named for your show. Drag the file onto [Make-Episode.cmd](Make-Episode.cmd) or double-click the launcher and choose the file. Use a new folder name for a new story. Keep sequels in the same folder, numbered `02.txt`, `03.txt` and so on.



| Choose | What you get under `TakeFive\Watch\your-show` |

| --- | --- |

| **1** or Enter | A quick movie with dialogue and music in `01-preview.mp4` |

| **2** | A voiced Blender rehearsal in `01-blender.mp4`. Check the cuts, pace and camera moves here before spending GPU time. |

| **3** | A production movie in `01.mp4`. This renders larger shots and takes longer. |



Press **W** at the end to watch, **E** to open the editable project or Enter to close. Finish a quick or production movie before making its sequel. You can select several numbered scripts together for a movie run. The launcher sorts them. To revise a script, save your changes and run it again. TakeFive reuses matching shots and saves replaced movies under `Earlier`. If a story change affects later episodes, run those scripts again in order.



## A brief for a writer or an LLM



Copy these instructions and add your story idea and the ending of the previous episode. See [Night Desk](examples/night-desk/01.txt) and [the envelope handoff](examples/night-desk/02.txt) for complete examples.



~~~text

Write an English vertical soap opera episode. Return plain text only.

Start with a revelation. Finish with a question or a decision that changes

what the audience thinks happened. Give each speaker a different motive.



Give each important recurring object a short stable ID. Put a line at the

top for each new object, for example

Prop room_key: A brass hotel key on a diamond-shaped red leather fob.

Use @room_key in every action where it must be seen. Never speak the ID.

Keep existing IDs and character and place names exactly as written.



Write one short opening paragraph naming the setting, cast and clothes.

Separate the following shots with blank lines. Give each shot one visible

action and at most one spoken turn in double quotes. Name the speaker.

For a handoff, show the first character holding the object, cut, then name

the new holder and the same @ID. Keep speaking faces in view.



Use four or five shots for a short test. Ask for one tracking shot if

someone walks. Use a locked camera on intimate dialogue. Leave out shot

numbers, headings, time codes, commentary and Markdown.

~~~



An example of two cuts in prose



~~~text

Prop room_key: A brass hotel key on a diamond-shaped red leather fob.



Inside the hotel lobby at dawn, Mara wears a blue suit. Theo wears a gray coat.



In a medium shot Mara holds the @room_key below her chin. Mara says, "She came back for this."



In close-up Theo takes the @room_key. Theo asks, "Then why is her room still locked from the inside?"

~~~



The local Qwen planner interprets the scene. It can infer ordinary objects. **Tag every appearance of a story-critical object** to control exactly which shots get its reference. Reuse the ID in later episodes. Omit the declaration after the first episode. A misspelled ID stops before image generation. A matching reference helps keep the color and silhouette, but fingers, fine details and exact placement can vary. Check the handoff in the movie.



## Longer scenes and precise directions



For a longer episode, keep the same paragraph format. Give each speaking shot one quoted turn. Tagged prose can also include silent actions in their own paragraphs. Over 16 shots the local planner works in batches of ten, with one cast and one continuous edit. An unstructured paragraph is limited to 16 shots. Check the timing in the Blender rehearsal. The planner often allows five seconds per turn, which can feel slow for a short reply.



Use the [screenplay format](README.md#write-the-script) for multiple lines per shot, precise holds or dialogue over a cut. You can give that format and the [minute-long example](examples/spare-key/03.txt) to a writing model. In a screenplay, put `Holder room_key: Theo` on a separate line **before** the first shot where Theo has it. Keep the same ID in the action. The launcher handles both formats.



If a run stops, read the named shot and reason in the window. Fix a typo or simplify that shot in the text, then rerun the same file. The last good movie stays available. [Advanced controls](README.md#choose-what-to-render) let you keep a particular performance, replace one recording or change a single camera.



===== tools/log_mcp.py =====

#!/usr/bin/env python3

"""Claude Code hook: log every Unsloth Studio MCP call.



Wired up by .claude/settings.json (see templates/claude-settings.json):

py -3 tools/log_mcp.py pre (PreToolUse)

py -3 tools/log_mcp.py post (PostToolUse)

py -3 tools/log_mcp.py fail (PostToolUseFailure)



Reads the hook event JSON from stdin and writes:

logs/mcp_calls.jsonl one compact line per call (the "truth log")

logs/mcp_raw/<seq>_<tool>.json full cleaned args + response for that call



Rules: standard library only, never blocks a tool call (always exits 0),

never stores secrets (keys named like auth/token/key are redacted, sk-unsloth-* masked),

drops inline binary/base64 media so the log stays small.

"""

import hashlib

import json

import os

import re

import sys

import time

import traceback

from pathlib import Path



SERVER_PREFIX = "mcp__unsloth" # matches mcp__unsloth__* and mcp__unsloth-studio__*

LINE_STR_MAX = 400 # per-string cap inside the compact JSONL line

RAW_STR_MAX = 200_000 # per-string cap inside the raw file

RESULT_MAX = 2000 # chars of result summary kept in the JSONL line

# Redact values whose KEY looks like a credential. Whole-key match (plus *_token / *_secret / *_api_key

# suffixes) so that ordinary fields such as max_tokens, num_tokens or tokenizer are kept.

SECRET_KEY_RE = re.compile(

r"^(authorization|proxy-authorization|cookie|set-cookie|password|passwd|secret|token|bearer|"

r"api[_-]?key|x[_-]api[_-]key|access[_-]?token|refresh[_-]?token|auth[_-]?token|id[_-]?token|"

r"session[_-]?token|hf[_-]?token|client[_-]?secret|private[_-]?key)$"

r"|[_-](secret|password|api[_-]?key|token)$",

re.I,

)

SK_RE = re.compile(r"sk-unsloth-[A-Za-z0-9_\-]+")

B64_RE = re.compile(r"^[A-Za-z0-9+/=\s]{200,}$")

MEDIA_RE = re.compile(

r"[^\s\"'<>()]+\.(?:png|jpe?g|webp|gif|mp4|webm|mov|mkv|wav|flac|mp3|ogg|m4a|gguf|safetensors|csv|srt|vtt)\b",

re.I,

)

ID_KEYS = {"job_id", "queue_id", "run_id", "training_id", "export_id", "task_id", "media_id", "id"}





def iso(t):

if t is None:

return None

return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t)) + ".%03d" % int((t % 1) * 1000)





def expand(obj, depth=0):

"""Parse JSON that arrives as text (MCP content blocks usually carry JSON strings)."""

if depth > 8:

return obj

if isinstance(obj, str):

s = obj.strip()

if (s.startswith("{") and s.endswith("}")) or (s.startswith("[") and s.endswith("]")):

try:

return expand(json.loads(s), depth + 1)

except Exception:

return obj

return obj

if isinstance(obj, dict):

return {k: expand(v, depth + 1) for k, v in obj.items()}

if isinstance(obj, list):

return [expand(v, depth + 1) for v in obj]

return obj





def clean(obj, max_str, depth=0):

"""JSON-safe copy: secrets redacted, binary dropped, long strings truncated."""

if depth > 10:

return "<depth-limit>"

if isinstance(obj, dict):

out = {}

for k, v in obj.items():

out[str(k)] = "<redacted>" if SECRET_KEY_RE.search(str(k)) else clean(v, max_str, depth + 1)

return out

if isinstance(obj, (list, tuple)):

items = [clean(v, max_str, depth + 1) for v in list(obj)[:200]]

if len(obj) > 200:

items.append("<+%d more items>" % (len(obj) - 200))

return items

if isinstance(obj, str):

if obj.startswith("data:") or (len(obj) >= 200 and B64_RE.match(obj)):

return "<binary %d chars dropped>" % len(obj)

s = SK_RE.sub("sk-unsloth-<redacted>", obj)

if len(s) > max_str:

return s[:max_str] + "...<+%d chars>" % (len(s) - max_str)

return s

if obj is None or isinstance(obj, (bool, int, float)):

return obj

return str(obj)





def walk(obj):

"""Yield (key, value) pairs for every dict entry and (None, str) for every string."""

stack = [obj]

while stack:

cur = stack.pop()

if isinstance(cur, dict):

for k, v in cur.items():

yield k, v

stack.append(v)

elif isinstance(cur, list):

stack.extend(cur)

elif isinstance(cur, str):

yield None, cur





def find_ids(obj):

found = []

for k, v in walk(obj):

if k is not None and str(k).lower() in ID_KEYS and isinstance(v, (str, int)) and str(v):

item = "%s=%s" % (k, v)

if item not in found:

found.append(item)

if len(found) >= 12:

break

return found





def find_media(obj):

found = []

for k, v in walk(obj):

if isinstance(v, str) and not v.startswith("data:"):

for m in MEDIA_RE.finditer(v):

s = m.group(0)

if s not in found:

found.append(s)

if len(found) >= 20:

break

return found





def looks_like_error(obj):

if isinstance(obj, dict):

if obj.get("isError") is True or obj.get("is_error") is True:

return True

if obj.get("error"):

return True

return False





def locked_append(logs, record, raw_payload):

lock = logs / ".lock"

seq_file = logs / ".seq"

fd = None

deadline = time.time() + 5

while True:

try:

fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)

break

except FileExistsError:

try:

if time.time() - lock.stat().st_mtime > 10:

lock.unlink()

continue

except FileNotFoundError:

continue

if time.time() > deadline:

break # give up on the lock rather than block the agent

time.sleep(0.05)

try:

seq = 0

try:

seq = int((seq_file.read_text(encoding="utf-8").strip() or "0"))

except Exception:

seq = 0

seq += 1

seq_file.write_text(str(seq), encoding="utf-8")

record["seq"] = seq

raw_dir = logs / "mcp_raw"

raw_dir.mkdir(parents=True, exist_ok=True)

raw_name = "%06d_%s.json" % (seq, re.sub(r"[^A-Za-z0-9_.-]", "_", record["tool"])[:40])

record["raw"] = "logs/mcp_raw/" + raw_name

raw_payload["seq"] = seq

(raw_dir / raw_name).write_text(json.dumps(raw_payload, ensure_ascii=False, indent=1), encoding="utf-8")

with open(logs / "mcp_calls.jsonl", "a", encoding="utf-8") as f:

f.write(json.dumps(record, ensure_ascii=False) + "\n")

finally:

if fd is not None:

os.close(fd)

try:

lock.unlink()

except FileNotFoundError:

pass





def split_server_tool(tool_name):

"""Split a fully-qualified MCP tool name into (server, short_tool).



OMP CLI sanitizes server+tool to underscores and joins them with a single '_', so

a call to Studio's studio_status arrives as mcp__unsloth_studio_studio_status: the

server is 'unsloth-studio' and the tool 'studio_status', NOT 'unsloth_studio_studio_status'

(which a naive split('__') yields). Handle the underscore form, the hyphen+double-underscore

form (mcp__unsloth-studio__studio_status), and a generic double-underscore fallback.

"""

rest = tool_name[len("mcp__"):] if tool_name.startswith("mcp__") else tool_name

if "__" in rest: # hyphen server (unsloth-studio__<tool>); '__' is the delimiter

server, _, tool = rest.partition("__")

return server, tool

t = rest.split("_") # all-underscore: 2-token server 'unsloth-studio' + tool (may hold '_')

if len(t) >= 3 and t[0] == "unsloth":

return t[0] + "-" + t[1], "_".join(t[2:])

parts = rest.split("__")

if len(parts) >= 2:

return parts[0], parts[-1]

return rest, rest





def main():

mode = sys.argv[1] if len(sys.argv) > 1 else "post"

# Claude Code sends UTF-8 JSON. Read bytes and decode explicitly: on Windows, sys.stdin would

# otherwise use the ANSI code page (cp1252) and garble or reject non-ASCII text.

stream = getattr(sys.stdin, "buffer", None)

raw = stream.read().decode("utf-8", "replace") if stream is not None else ""

try:

event = json.loads(raw) if raw.strip() else {}

except Exception:

event = {}

tool_name = str(event.get("tool_name", ""))

if not tool_name.startswith(SERVER_PREFIX):

return

root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd())

logs = root / "logs"

pending = logs / ".pending"

pending.mkdir(parents=True, exist_ok=True)

tuid = str(event.get("tool_use_id") or "")

safe_id = re.sub(r"[^A-Za-z0-9_.-]", "_", tuid) or hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]

now = time.time()



if mode == "pre":

(pending / (safe_id + ".json")).write_text(json.dumps({"t_start": now}), encoding="utf-8")

return



t_start = None

pfile = pending / (safe_id + ".json")

if pfile.exists():

try:

t_start = json.loads(pfile.read_text(encoding="utf-8")).get("t_start")

except Exception:

t_start = None

try:

pfile.unlink()

except Exception:

pass



server, tool = split_server_tool(tool_name)

response = None

for key in ("tool_response", "tool_output", "tool_result", "response", "error"):

if key in event:

response = event[key]

break

args = expand(event.get("tool_input"))

result = expand(response)

ok = (mode != "fail") and not looks_like_error(result)

if isinstance(result, list):

ok = ok and not any(looks_like_error(x) for x in result if isinstance(x, dict))



record = {

"seq": None,

"ts_start": iso(t_start),

"ts_end": iso(now),

"t_start": round(t_start, 3) if t_start else None,

"t_end": round(now, 3),

"duration_s": round(now - t_start, 3) if t_start else None,

"ok": ok,

"event": mode,

"server": server,

"tool": tool,

"tool_use_id": tuid,

"args": clean(args, LINE_STR_MAX),

"ids": find_ids(result),

"media": find_media(result),

"result": None,

"session_id": event.get("session_id"),

}

summary = json.dumps(clean(result, LINE_STR_MAX), ensure_ascii=False)

record["result"] = summary if len(summary) <= RESULT_MAX else summary[:RESULT_MAX] + "...<truncated>"

raw_payload = {

"tool_name": tool_name,

"ts_start": record["ts_start"],

"ts_end": record["ts_end"],

"ok": ok,

"args": clean(args, RAW_STR_MAX),

"result": clean(result, RAW_STR_MAX),

}

locked_append(logs, record, raw_payload)





if __name__ == "__main__":

try:

main()

except Exception:

try:

root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())

(root / "logs").mkdir(parents=True, exist_ok=True)

with open(root / "logs" / "hook_errors.log", "a", encoding="utf-8") as f:

f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + traceback.format_exc() + "\n")

except Exception:

pass

sys.exit(0)

Pasting that last 20% paid off. Seeing audio.py, setup_runtime.py, engine-requirements.txt, finishing.py, score.py, 01-directed.txt, 04.txt, crossing-first/film.json, and the full tests/ suite together exposed several hidden root causes—and one looming landmine for The Spare Key Episode 5—that were invisible from the first bundle alone.

1. Six High-Signal Findings From the Remaining Files
1. A Hidden Landmine Waiting in 04.txt / 05.txt (sets.py 
×
× match_blocking)
In examples/spare-key/04.txt, the story moves through INT. Corridor, INT. Memory (hospital ward), and INT. Suite (carved walnut bed, velvet drapes, oak nightstand). As noted earlier, sets.py::build() constructs an office desk, desk chair, blotter, document stack, grey filing cabinet, and notice board inside every non-lobby indoor location.

Why didn't 04.txt render office furniture inside the hotel bedroom? Only by accident: 04.txt ran without --scene-director or --bookends, so notes was empty in episodes.py, causing story_pictures.py::match_blocking() to hit if not notes and not re.search(r"\b(?:reception|front) desk\b", ...): continue and throw the Blender renders away. The moment you turn on --scene-director or --bookends for 05.txt in INT. Suite, notes becomes truthy and match_blocking() feeds Blender's office desk and filing cabinet diagrams straight into FLUX as Image N is a staging diagram. Fixing sets.py (or adding an explicit "kit": "unfurnished" / "bedroom" / "corridor" mode) is mandatory before using scene_director outside a reception lobby.   
takefive-all-code.txt
+ 2

2. The Real Cause of Sluggish Dialogue Pacing (and (tight) Spam)
audio.py::speech() does trim Piper's raw output (35 ms lead, 70 ms tail)—while external --recording files in story_audio.py::performance() skip that trim—and audio.py::saved_speech() upsamples every 22.05 kHz Piper WAV to 48 kHz using aliased linear interpolation (np.interp) while running rhubarb viseme extraction on every uncached line even though native H3 discards the visemes.

More importantly, 01-directed.txt and WRITING.md expose why short exchanges drag unless you manually tag (tight) on almost every line:

In screenplay mode, story_audio.py::write_performances() enforces a 4.2-second minimum shot floor (101 frames) on every speaking beat unless Hold: is set or the first line has (tight) (which drops the floor to 0.75s). A crisp two-word reply ("Now?" or "I know.") gets padded out to 4.2 seconds of dead air unless the writer remembers (tight).

In prose mode (Night Desk), director.py::draft() constrains shot seconds to enum: [5, 8, 10], locking every short line to at least 5.0 seconds (120 frames).   
takefive-all-code.txt
+ 1

Fix: Drop the arbitrary 4.2s / 5.0s speaking floors. Derive default shot length directly from speech_samples + lead + release (clamped to a 1.4s minimum cut length for readability unless Hold: requests longer), so natural dialogue paces briskly without spamming (tight).

3. FLUX Slot-Index Prompt Leakage in the Screenplay DSL (01-directed.txt)
Look at Shot 1's End frame: line in examples/spare-key/01-directed.txt:

End frame: Reposition the entire man to match the smaller figure in image 2... Preserve image 1 exactly everywhere else...

That forces the screenwriter to know story_pictures.py's internal FLUX ReferenceLatent array indices (image 1 = opening frame, image 2 = blocking_end_shot001). If your code ever prepends a cast or room reference, image 1 and image 2 shift and the script silently breaks. Keep End frame: strictly in world/story terms (Eli stands centered at the counter facing June) and let match_blocking() wrap the "Preserve image 1, match pose in image 2" boilerplate automatically.   
takefive-all-code.txt

4. runtime/inference-env Already Has the Libraries You Need—While setup_runtime.py Strips CUDA From llama.cpp
Two big operational surprises in engine-requirements.txt and setup_runtime.py:

Zero new dependencies needed for clean schemas & audio: runtime/inference-env already ships with pydantic==2.14.3, scipy==1.18.1, av==19.0.0, filelock==4.2.12, blake3==1.0.11, typer==0.29.1, and rich==15.0.0 alongside torch==2.11.0+cu130. You can immediately replace np.interp with scipy.signal.resample_poly, replace custom check_shape() / record() dicts with Pydantic v2 models (model_json_schema()), and replace raw msvcrt.locking with filelock without adding a single wheel.

Why -ngl 99 requires a setup_runtime.py tweak: Line 14 of setup_runtime.py copies only ggml-cpu*.dll into runtime/llama/, leaving out ggml-cuda*.dll and cublas*.dll. When upgrading director.py to GPU-offload a stronger 8B–14B GGUF planner (-ngl 99) prior to ComfyUI launch, update setup_runtime.py to copy the CUDA backend DLLs from the Windows llama.cpp CUDA build.   
takefive-core.txt

5. Surgical Zero-GPU Rescue Tools in finishing.py Are Isolated From episodes.py
finishing.py::normalize() already contains two high-value post-processing tools built for the earlier office cut:

reaction_lead: Replaces an early camera jump during a listening pause with steady silent frames from later in the same H3 take, crossfading seamlessly before the first spoken syllable without shifting audio sync.

moving_region: Applies a feathered polygon matte so a drifting background wall/door stays locked to frame 0 while the actor's face and torso move naturally inside the matte.

Right now episodes.py passes finish(..., takes, ...) with framing=None. Passing an optional project/"framing.json" (keyed to for_take SHA-256 just like h3-office.framing.json) into episodes.py lets you fix minor background drift (like Episode 3 Shot 11's sliding window) in 2 seconds on CPU instead of re-rolling H3 seeds on the GPU. Also check score.py::mix(): lines 76–78 apply a fixed 4-tap indoor slapback echo (22–92 ms) to every vocal line—including EXT. street/platform scenes and (radio) lines. Bypassing that room echo on EXT. locations and radio lines will noticeably sharpen dialogue clarity.   
takefive-all-code.txt
+ 1

6. unnecessarily Redundant Binaries & Blender I/O Overhead
~300 MB of duplicate/obsolete MP4s in TakeFive/films/spare-key/: films/spare-key/h3-dialogue/01..04.mp4 (125 MB) are exact byte-for-byte duplicates of films/spare-key/01..04.mp4, and films/spare-key/native-h3/01..04.mp4 (171 MB) is the older comparison folder that docs/production.md explicitly warns to ignore. Deleting those two redundant subfolders immediately trims ~296 MB from the tree.   
takefive-all-code.txt
+ 1

Thousands of unnecessary PNG reads in steering/film.py::audit(): For a 1,953-frame episode (04.txt), audit() writes and re-opens 1,953 separate 16-bit PNGs from ids/frame-XXXX.png in Python just to check character pixel visibility, even though blender_film.py already runs on Blender 5.2.2 (BLENDER_WORKBENCH is already proven fast in takefive/blender_scene.py) and projects exact 3D bone coordinates via world_to_camera_view. Computing actor visibility bounds directly via world_to_camera_view inside Blender eliminates the entire ids/ compositor pass and thousands of disk reads per run.   
takefive-all-code.txt
+ 1

2. Bridging Your Two Best Ideas: crossing-first/film.json + episodes.py
Seeing TakeFive/films/signal-in-the-snow/crossing-first/film.json clarifies what Three Taps does better than The Spare Key, and vice versa:

crossing-first/film.json has a superior Spatial & Asset Composition DAG: Being able to declare sub-assets (receiver 
→
→ mic; walkie 
→
→ charger; [mic, charger, desk_lamp, chair] 
→
→ workstation 
→
→ cabin_sealed) and swap asset_variants: {"james": "james_green"} via TopologicalSorter in film_assets.py solves set/prop coherence far better than flat one-line Location strings.   
takefive-all-code.txt

episodes.py + h3.py has a vastly superior Execution & Audio Engine: Sample-locked master mix.wav + per-shot *-camera.wav, LCH3AudioSync native lip-sync, 8-step FL2VA / 4-step Turbo+VSA REF2VA (~3.5 min/shot vs. 54 min/shot in directed_video.py), and automated choose_takes() face/mouth retries.   
takefive-all-code.txt
+ 1

How to merge them cleanly: Keep episodes.py's screenplay/prose flow and H3 renderer as the single production engine, and adopt film_assets.py's optional parent/reference asset DAG inside continuity.json / screenplay headers (e.g., allowing Prop @charger (uses @walkie): ... and Location Workstation (uses @charger, @mic): ...). Then port --guide-take into episodes.py so landscape and vertical cuts share one 4-step/8-step native-audio H3 backend, retiring directed_film.py and codex.cmd.   
takefive-all-code.txt
+ 1

3. Tightening Launchers & Test Coverage
Collapse 9 Root Launchers Down to 2: At TakeFive/ root you currently have Make-Episode.cmd, Make-Film.cmd, Directed-Film.cmd, Generate-H3.cmd, Generate-Realistic.cmd, Generate-Snow.cmd, Make-OpenRouter-Shot.cmd, Make-Steering-Video.cmd, and Render.cmd. Keep Make-Episode.cmd (interactive/drop-target wrapper) and Make-Film.cmd (full CLI entry point), and move the 7 historical/experiment .cmd scripts into archive/launchers/.

Decouple QA Tests From Legacy runtime/sync: Your 14 unittest files are fast and well-isolated, except test_performance.py skips the review_sync and review_camera tests unless the legacy MuseTalk Python 3.10 environment (runtime/sync/python.exe) exists. Install opencv-python-headless and mediapipe (or ONNX face/landmark weights) into runtime/inference-env so face/mouth/camera QA runs natively in Python 3.13 on every test run.

Add Two Missing Golden Integration Tests:

3-Character Multi-Set Scene Director Test: Run a 3-person screenplay across two non-desk sets (INT. Suite, EXT. Platform) through screenplay() 
→
→ scene_director.direct() 
→
→ episode.stage_plan() 
→
→ match_blocking() to verify shoulder/pair coverage works when len(state["people"]) > 2 and no office desk geometry leaks into non-office rooms.   
takefive-all-code.txt
+ 1

Beat Insertion Cache-Preservation Test: Insert a new 2-second reaction beat after Beat 1 in 01-directed.txt and assert that downstream beat_ids, FLUX seeds, H3 graph keys, and scene_director dependency hashes for Beats 3–8 remain byte-identical.

4. Finalized 30-Day Backlog (Grounded in Full Repo)
Effort estimates (S = 1–3 days, M = 4–6 days, L = 6–8 days) assume one developer on your Windows RTX 4060 Ti 16GB machine; measured speedup percentages will vary with shot mix and clip lengths.

Rank & Tier	Milestone	Exact Files Touched	Effort	Verification Gate
1. Quick Win	Audio Pacing, Resampling & Lip-Sync Cleanup (Drop 4.2s/5s speaking floors; replace np.interp with scipy.signal.resample_poly; drop rhubarb; trim --recording dead air; bypass score.py slapback on EXT./radio; disable clay mouth flap in H3 guides/*.mp4)	audio.py, story_audio.py, score.py, blender_film.py, director.py	S	Short untagged replies pace naturally (~1.5–2.2s instead of 4.2–5.0s); zero rhubarb calls; guided REF2VA shots show cleaner M/B/P lip closures in review_sync.py.
2. Quick Win	ComfyUI Weight Retention & Checkpoint Batching (Remove --cache-none; batch fl2va shots then ref2va shots; keep one LocalEngine alive across choose_takes retries; tune voiced REF2VA steps/sparsity)	local_engine.py, h3.py, make_film.py	S	engine-*.log records 
≤
2
≤2 UNET/CLIP loads across a 17-shot episode; wall-clock H3 stage time drops ~15–25%; peak_mib stays 
<
15
,
400
<15,400 MiB.
3. Quick Win	Scene-Scoped Cast Bugfix, Stable Beat IDs & Per-Shot Guide Reuse (Scope scene_director.py cast per scene; content-slug/anchor beat_ids; per-shot reuse.stable_guides(); lift finishing.py framing.json into episodes.py)	scene_director.py, screenplay.py, story_pictures.py, reuse.py, episodes.py	S/M	Adding a 3rd character to a series keeps shoulder/pair working in 2-person scenes; inserting Beat 2 in 03.txt reuses all downstream shots with 0 GPU seconds.
4. High-Impact Refactor	Set Kits, 3D Eyeline Projection & Workbench/Frustum Pre-Vis (Replace sets.py universal office furniture with bedroom/corridor/counter/unfurnished kits + scaled prop boxes; drop ids/ PNG loop for world_to_camera_view bounds & eyelines; wrap End frame: slot indices internally)	sets.py, blender_film.py, blender_stage.py, steering/film.py, story_pictures.py	M	Running 04.txt / 05.txt (INT. Suite) with --scene-director injects bedroom/corridor staging instead of an office desk; Blender pre-vis time drops 
>
60
%
>60%.
5. High-Impact Refactor	Tree Cleanup, Unified Pydantic IR & Episode review.html (Delete ~296 MB duplicate MP4s in films/spare-key/; archive 7 legacy launchers & LTX/MuseTalk code; port --guide-take & topological asset DAG into episodes.py; emit episode review.html + 2-face/ArcFace QA in Python 3.13)	takefive/ package, films/spare-key/, review.py, review_sync.py	M	Repo shrinks by ~300 MB; codex.cmd and runtime/sync are no longer required; every episode outputs a self-contained review.html dailies cockpit.
6. Ambitious Bet	-ngl 99 Local Qwen3 Scene Director + Unsloth LoRA Loop (Bundle ggml-cuda*.dll in setup_runtime.py; wire scene_director.py to local llama-completion -ngl 99 for full scenes & --reuse-unchanged dirty beats; fix unsloth-log.ts relative paths; export approved plans as Unsloth SFT data)	setup_runtime.py, director.py, scene_director.py, .omp/hooks/post/unsloth-log.ts	M	Full --scene-director runs 100% offline on an 8B–14B GGUF in 
<
10
<10 seconds before freeing all VRAM for ComfyUI, matching DeepSeek Flash coverage quality.
7. Ambitious Bet	Multi-Voice Local Cloning + Whisper Word Alignment + H3 RefMod (Pre-ComfyUI voice-cloning/Kokoro TTS subprocess writing voices/*.wav; Whisper word timestamps replacing Piper DTW for [cut] and social.py captions; 3-view actor turnarounds / H3 RefMod benchmark)	casting.py, story_audio.py, social.py, h3.py	L	
Four+ distinct expressive character voices per episode driving native LCH3AudioSync; exact word-aligned [cut] bridges and captions; reduced profile-turn face drift. 
takefive-all-code.txt
+ 1

Everything is on the table now. Which milestone do you want to tackle first—Milestone 1 (audio.py / story_audio.py pacing & resampling cleanup), Milestone 2 (local_engine.py / h3.py weight caching & checkpoint batching), or Milestone 3/4 (fixing scene_director.py + sets.py so you can direct The Spare Key 05.txt in the suite)?

so I can't expect you to re-generate the entire app I want to clarify some things and goals



it started out as a text to film pipeline i wanted to be able to run locally

now I still want to be able to run it locally but I've already started opening up API access alternatives for things, that local requirement remains important

FLUX and any other local model considerations I say are flexible



I want to see all 7 milestones to be honest, what are you able to create for me?

Because I now have the full active codebase and test suite in context, I don't have to stop at high-level advice—I can write drop-in Python modules, migration scripts, unittest suites, and downloadable .zip patch kits built directly against your actual function signatures and runtime/inference-env packages (pydantic 2.14, scipy 1.18, av 19.0, filelock 4.2.12, torch 2.11+cu130).

The one practical constraint is output size per turn: generating 15–20 full production Python files in a single response risks hitting token limits and giving you truncated code. However, if we sequence the code generation across 3 focused waves, I can produce downloadable .zip bundles (plus an interactive browser preview for the review.html dailies cockpit) covering all 7 milestones without cutting corners.

How Your Hybrid Goal (Local 16GB + API + Swappable Models) Changes the Design
Your clarification unlocks a much cleaner architecture than a strictly local-only box. Right now, TakeFive's best feature is its deterministic timeline and provenance spine—sample-accurate 48 kHz audio clocks, content-addressed SHA-256 cache keys, immutable revision folders, and post-render verification. Meanwhile, model choices (flux-2-klein-4b-fp8, Piper's Kristin/Ryan, CPU Qwen2.5-3B) and cloud experiments (openrouter_client.py, openrouter_shot.py, codex.cmd) are hardcoded directly into scene-compilation logic.   
takefive-all-code.txt
+ 1

The right move is to keep the timeline, continuity state, Blender pre-vis, and verification spine 100% local, while putting every generative stage behind a pluggable Provider interface (local:* by default, api:* opt-in per stage or per individual shot) backed by one unified costs.jsonl + USD budget ledger:

Plaintext
Screenplay / Prose
   │
   ▼
[1. DirectorProvider] ──► local:gguf (-ngl 99 Qwen3) | local:rules | api:openrouter (DeepSeek/Claude/GPT)
   │  (ScriptIR + stable beat_ids)
   ▼
[2. VoiceProvider]    ──► local:kokoro-onnx | local:piper | local:voice-clone | api:tts (ElevenLabs/OpenAI/MiniMax)
   │  (48 kHz dry stems + Whisper word timestamps -> exact 24 fps cut clock)
   ▼
[3. Blender Stage]    ──► Local Workbench clay + Z-depth + 3D-projected eyelines (0 VRAM, sub-second/shot)
   │  (StillIntent: clean data, no FLUX-specific "Image 1 / Image 2" prompt strings)
   ▼
[4. ImageProvider]    ──► local:flux2-klein | local:comfy-workflow (FLUX-Dev/Depth, Qwen-Image, Chroma) | api:image (Fal/BFL/OpenRouter)
   │  (Verified opening PNGs + multi-angle actor refs)
   ▼
[5. MotionProvider]   ──► local:minimax-h3 (FL2VA / REF2VA + LCH3AudioSync) | api:video (per-shot burst fallback)
   │
   ▼
[6. Finishing & QA]   ──► Local BT.709 normalize, multi-face lip-bleed & ArcFace checks, offline review.html cockpit
Why this hybrid split is especially strong for a 16GB VRAM PC:

Stills dictate most of MiniMax H3 FL2VA's visual ceiling: flux-2-klein-4b-fp8 at 4 steps is fast for rehearsals, yet 4B distilled models struggle when combining 4+ references (room + two actors + @prop + Blender layout). Decoupling FLUX lets you either load a heavier 12–14GB local image-edit/Depth-ControlNet workflow during the stills phase (before H3 loads) or spend pennies per episode on an image API for crisp 1080p multi-reference opening frames, then run MiniMax H3 motion and lip-sync locally for free.   
takefive-all-code.txt
+ 1

Offline replay stays intact: Even when an API generates a plan, voice line, or opening still, TakeFive caches the resulting JSON/WAV/PNG by input digest with its USD receipt, so subsequent edits and offline replays require no network call or API key.   
takefive-all-code.txt
+ 1

All 7 Milestones: Concrete Deliverables & What I Can Create for Each
The table and breakdown below detail the exact deliverables I can build for each milestone; runtime and cost impacts are realistic estimates that vary with shot count, model selection, and clip duration.

Milestone	Core Upgrade (Local + API + Model Flexibility)	Files I Can Generate / Patch
M1. Audio & Pluggable Voices	Drop 4.2s/5s speaking floors, polyphase 48 kHz resampling, drop Rhubarb, disable clay mouth-flap in H3 guides, add VoiceProvider (piper, kokoro, local-clone, api:tts).	takefive/voice_providers.py (new), patches for audio.py, story_audio.py, score.py, blender_film.py, tests/test_voice_providers.py
M2. Persistent Engine & Motion Providers	Remove ComfyUI --cache-none, batch fl2va vs ref2va loads, keep engine alive across choose_takes retries, separate voiced REF2VA sampling, add per-shot api:video fallback.	takefive/motion_providers.py (new), patches for local_engine.py, h3.py, make_film.py, tests/test_engine_batching.py
M3. Stable Beat IDs & Incremental Reuse	Fix 3rd-character bug in scene_director.py, replace positional shot001 seed coupling with stable beat_ids, scope stable_guides per shot, expose framing.json rescues in episodes.py.	Patches for screenplay.py, scene_director.py, reuse.py, episodes.py, tests/test_incremental_reuse.py
M4. Swappable Image Backends & Set Kits	Decouple story_pictures.py from FLUX.2-klein into StillIntent + ImageProvider (flux2-klein, custom ComfyUI workflow JSONs, api:image); composable sets.py kits; Blender Workbench + 3D eyelines.	takefive/image_providers.py (new), patches for story_pictures.py, opening_frames.py, sets.py, blender_film.py, steering/film.py
M5. Pydantic IR, Asset DAG & review.html	Pydantic v2 schemas, port film_assets.py topological asset DAG + --guide-take into main pipeline, archive 7 legacy launchers/296 MB dupes, Python 3.13 2-face QA, interactive review.html.	
takefive/ir.py (new), takefive/dailies.py (new), takefive/doctor.py (new), scripts/cleanup_repo.ps1 (new), patched review_sync.py 
takefive-all-code.txt
+ 1

M6. Hybrid Director (-ngl 99 + API) & Unsloth	Wire scene_director.py to local GPU GGUF (-ngl 99), OpenRouter API, and partial-window --reuse-unchanged replanning; unified USD budget ledger; Unsloth SFT dataset exporter.	takefive/budget.py (new), tools/export_unsloth_sft.py (new), patches for setup_runtime.py, director.py, scene_director.py, unsloth-log.ts
M7. Whisper Alignment & Turnarounds/RefMod	Word-level timestamps (local Whisper or API) replacing Piper DTW for [cut] bridges and captions; v2 actor manifest with 3-angle turnarounds + optional H3 RefMod support.	takefive/alignment.py (new), patches for casting.py, story_audio.py, social.py, h3.py, tests/test_alignment.py
Detailed Breakdown of Each Milestone Deliverable
Milestone 1: Audio Pacing, Clean Resampling & Pluggable Voice Providers
What breaks right now: Short untagged lines get padded to 4.2s–5.0s; np.interp aliases non-48 kHz voices; rhubarb runs unnecessarily; score.py puts indoor echo on EXT. and radio lines; Blender keyframes a blocky clay mouth flap into <Video 1> that competes with MiniMax H3 LCH3AudioSync; and every series is stuck with two voices (Kristin and Ryan).   
takefive-all-code.txt

What I can generate:

takefive/voice_providers.py: A clean registry supporting local:piper (preserving existing SHA-256 digests for june/eli), local:kokoro (multi-speaker ONNX CPU TTS), local:command (subprocess wrapper for local GPU voice cloners like Chatterbox or F5-TTS that run and exit before ComfyUI claims VRAM), and api:http (OpenAI / ElevenLabs / OpenRouter / MiniMax TTS with cached WAVs and USD receipts).

Updated story_audio.py, audio.py, score.py, and blender_film.py: scipy.signal.resample_poly anti-aliased resampling, silence trimming on --recording imports, speech-driven default cut durations (~1.4s minimum instead of 4.2s), dry EXT./radio vocal routing, and suppressing the clay mouth shape-key when exporting H3 steering guides while keeping it in blocking/preview.mp4.   
takefive-all-code.txt

Milestone 2: Persistent ComfyUI Engine, Checkpoint Batching & Motion Providers
What breaks right now: local_engine.py passes --cache-none, forcing ComfyUI to drop loaded weights every shot; mixed fl2va and ref2va shots swap 20GB+ models back and forth; choose_takes() restarts ComfyUI on retries; and voiced REF2VA shots drop to aggressive 4-step 0.75-sparsity settings.   
takefive-all-code.txt
+ 1

What I can generate:

Updated local_engine.py & h3.py: Removes --cache-none, groups missing renders by (model_checkpoint, adapter) (fl2va batch first, ref2va batch second) so weights load at most once per checkpoint, keeps a single LocalEngine context open across choose_takes() second-take retries, and adds a configurable voiced_ref2va profile (e.g., 6–8 steps, 0.40 sparsity) so guided acting shots keep crisp H3 lip sync.   
takefive-all-code.txt
+ 1

takefive/motion_providers.py: Wraps h3.py as local:minimax-h3 and folds openrouter_shot.py into an optional per-shot api:openrouter-video provider (--motion-provider beat_crowd=api:heygen/kling/wan) that conforms returned clips to 24 fps BT.709 and logs USD spend alongside local Wh.   
takefive-all-code.txt
+ 1

Milestone 3: Stable Beat IDs, Scene-Scoped Cast Fix & Incremental Cache Graph
What breaks right now: Adding a 3rd character anywhere in a series breaks len(cast) == 2 in scene_director.py; inserting one beat renumbers shot002..shot020 and mutates every downstream FLUX/H3 seed; reuse.stable_guides() invalidates all shots when a new prop enters one shot; and finishing.py's zero-GPU moving_region / reaction_lead rescues aren't exposed in episodes.py.   
takefive-all-code.txt
+ 1

What I can generate:

Patched screenplay.py & reuse.py: Separates timeline slot (index) from stable beat_id (supporting explicit [beat:check_in] tags or deterministic place_speaker_slug IDs), keys seeds and caches on beat_id, and scopes stable_guides() to per-shot actors/sets/props.   
takefive-core.txt

Patched scene_director.py & episodes.py: Computes active cast per scene block (INT./EXT.), removes the pilot-only bow tie heuristic and 1-bridge episode cap, and loads optional framing.json overrides into episodes.py.   
takefive-all-code.txt
+ 1

Milestone 4: Swappable Still-Image Backends (Decoupling FLUX), 3D Eyelines & sets.py Kits
What breaks right now: story_pictures.py hardcodes FLUX.2-klein Image 1 / Image 2 prompt indices plus "reception desk" and "walnut wood" regexes; sets.py builds an office desk and filing cabinet inside INT. Suite; and single-shot eyelines use actor_index % 2 instead of 3D camera geometry.   
takefive-all-code.txt

What I can generate:

takefive/image_providers.py + refactored story_pictures.py & opening_frames.py: Compiles each beat into a model-agnostic StillIntent JSON (set_plate, cast_sheets, prop_sheets, blender_clay, blender_depth, gaze_deg, surface_material, action), with three ready-to-use adapters:

local:flux2-klein (backward-compatible 4-step FP8 ComfyUI graph).   
takefive-all-code.txt
+ 1

local:comfy-workflow (loads any user-supplied ComfyUI API JSON template with {{prompt}}, {{depth_image}}, {{ref_0}} placeholders—letting you swap FLUX.2-klein for FLUX.1-Dev Depth/Redux, Qwen-Image-Edit, Chroma, or HiDream without touching Python).

api:image (multi-reference REST adapter for OpenRouter / Fal / BFL Kontext with local SHA-256 caching and USD budget tracking).

Updated sets.py, blender_film.py, and steering/film.py: Composable room kits (counter_lobby, bedroom, corridor, table_room, radio_room, exterior, unfurnished) + scaled prop primitives, fast BLENDER_WORKBENCH rendering, and 3D world_to_camera_view eyeline & visibility projection (dropping the slow per-frame ids/*.png read loop).   
takefive-all-code.txt
+ 1

Milestone 5: Pydantic v2 IR, Asset DAG Unification, Python 3.13 QA & review.html Cockpit
What breaks right now: Three Taps (crossing-first/film.json) has hierarchical asset composition and --guide-take wardrobe swaps stuck in a slow codex.cmd pipeline, while episodes.py lacks an episode-wide visual review UI and skips face/sync tests unless legacy Python 3.10 runtime/sync is present.   
takefive-all-code.txt

What I can generate:

takefive/ir.py: Pydantic v2 models (ContinuityState, BeatSpec, StillIntent, MotionSpec, RunReceipt, ProviderProfile) unifying validation and json_schema export.

Topological asset composition (Prop @charger (uses @walkie): ...) and --guide-take ported directly into episodes.py on the fast H3 graph.   
takefive-all-code.txt

takefive/dailies.py (plus an interactive browser demo I can render right here): Generates an offline review.html for every episode with synchronized video comparison (Blender guide vs. opening still vs. H3 take 1 & retry take 2), lip-sync correlation & camera-drift badges, combined GPU Wh + API USD cost table, and one-click copyable --retake / --restage / --motion-provider commands.

takefive/doctor.py & scripts/cleanup_repo.ps1: Environment health checker and a safe dry-run script to archive the 7 legacy .cmd launchers and clear the ~296 MB of duplicate MP4s under TakeFive/films/spare-key/.   
takefive-all-code.txt
+ 1

Milestone 6: Hybrid Local (-ngl 99 GGUF) + Cloud Scene Director & Unsloth Flywheel
What breaks right now: Local llama-completion runs on CPU (-ngl 0), scene_director.py cannot use a local LLM or re-direct dirty beats with an LLM during --reuse-unchanged, and .omp/hooks/post/unsloth-log.ts hardcodes F:/film-pipeline.

What I can generate:

Updated setup_runtime.py, director.py, and scene_director.py: Copies ggml-cuda*.dll / cublas*.dll, enables -ngl 99 GPU offload for local GGUF planners (which exit and release VRAM before ComfyUI starts), adds --director-model local to scene_director.py, and upgrades --reuse-unchanged to re-direct only dirty beats against frozen neighbors using either local GGUF or OpenRouter.

takefive/budget.py: Unifies openrouter_client.py's pre-flight reservation lock into a single work/budget.json ledger across all paid text, voice, still, and video providers.

Patched .omp/hooks/post/unsloth-log.ts + tools/export_unsloth_sft.py: Harvests approved (script + continuity -> director.json) pairs from verified runs into Unsloth Studio ChatML/JSONL training files.

Milestone 7: Whisper Word Alignment ([cut] & Captions) + Turnarounds / H3 RefMod
What breaks right now: story_audio.py::word_boundary() synthesizes scratch Piper clips to align [cut], which breaks once you use non-Piper voices or --recording MP3s, and single frontal portraits drift on profile turns in FL2VA.   
takefive-all-code.txt
+ 1

What I can generate:

takefive/alignment.py: Extracts exact word-start/end sample timestamps via a short-lived local Whisper subprocess (or optional API transcription timestamp response), driving both sample-accurate [cut] dialogue bridges in story_audio.py and phrase-locked subtitles in social.py.

Updated casting.py & h3.py: Backward-compatible actor.json v2 manifest supporting 3-view turnarounds (front.png, three_quarter.png, profile.png) + voice_ref.wav, automatic view selection based on Blender's projected camera angle, and an optional ComfyUI H3 RefMod conditioning node path so FL2VA shots keep multi-angle identity anchors.   
takefive-all-code.txt
+ 1

How We Can Build All 7 cleanly (3 Downloadable Waves)
Rather than dumping abbreviated snippets, I can generate complete, non-truncated files packaged into downloadable .zip archives across three sequential waves so you can drop each wave into a Git branch and run unittest:

Wave 1 (Milestones 1, 2 & 3 — Core Engine, Audio/Voice Providers, Persistent ComfyUI & Stable Beat IDs): Fixes the immediate multi-character, audio pacing, VRAM thrashing, and cache-invalidation bottlenecks while introducing VoiceProvider and MotionProvider.

Wave 2 (Milestones 4 & 5 — Swappable Image Providers, sets.py Room Kits, Pydantic IR & Interactive review.html Cockpit): Decouples FLUX, upgrades Blender pre-vis to Workbench + 3D eyelines, cleans up the repo, and ships the visual dailies UI.

Wave 3 (Milestones 6 & 7 — Hybrid -ngl 99/API Scene Director, Unified Budget Ledger, Unsloth Exporter, Whisper Alignment & Turnarounds/RefMod): Completes the autonomous directing loop, word-accurate [cut] alignment across any voice backend, and multi-view actor continuity.

Want me to generate Wave 1 (Milestones 1–3) right now as a downloadable .zip with ready-to-drop files and tests, or would you prefer to see the interactive review.html dailies & provider-control cockpit rendered first so we lock down your day-to-day workflow UX before generating Wave 1?

From TakeFive Pipeline Optimization
do wave 2 please

