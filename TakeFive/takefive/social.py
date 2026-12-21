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
from .production import probe, staging, verify_film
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
                words = event.get("word_samples",[])
                if len(words)==len(event["text"].split()):
                    offset = sum(len(" ".join(part).split()) for part in chunks[:i+1])
                    estimate = start+words[offset]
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
        for style,label in [("Name",title),("Number",f"EPISODE   {episode:02}")]:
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
    from .review import check_timestamps
    start = time.monotonic()
    receipt = read_json(project/"run.json")
    movie = verified(project/"film.mp4",receipt["sha256"])
    media = receipt["media"]
    events = read_json(project/"dialogue.json")
    title = read_json(project/"scene.json")["title"]
    direction=project/"director.json"
    edits=read_json(direction).get("editable_inputs",{}) if direction.is_file() else {}
    # Imported music is already mixed into mix.wav. Never layer a second score over it.
    gain=0. if edits.get("music") else float(edits.get("gain",{}).get("music",1.))
    if not 0<=gain<=3:
        raise ValueError("Choose a music level from 0 to 3")
    width,height = (720,1280) if media["width"]<540 else (1080,1920)
    def verify_delivery(path):
        checked = verify_film(path,media["frames"],width,height)
        check_timestamps(path,media["frames"])
        track = next(s for s in probe(path)["streams"] if s["codec_type"]=="audio")
        if (track["time_base"]!=f"1/{RATE}" or int(track["start_pts"])!=0 or
                int(track["duration_ts"])!=media["frames"]*(RATE//24)):
            raise ValueError("The stereo soundtrack must start and end on the exact picture timeline")
        return checked
    inputs = [receipt["sha256"],checksum(project/"mix.wav"),events,title,episode,
              checksum(Path(__file__)),checksum(Path(score.__file__))]
    key = digest(*inputs,overlay,gain)
    folder = project/"exports"/key[:16]
    folder.mkdir(exist_ok=True,parents=True)
    delivery,report = folder/"episode.mp4",folder/"delivery.json"
    if report.is_file():
        prior = read_json(report)
        if prior["key"]==key and all((folder/file).is_file() and checksum(folder/file)==sha
                                      for file,sha in prior["files"].items()):
            verify_delivery(delivery)
            print("Reused verified social export.",flush=True)
            return delivery
    with staging(folder) as temp:
        audio,rate = read_wav(project/"mix.wav")
        if rate!=RATE or len(audio)!=media["frames"]*(RATE//24):
            raise ValueError("Production audio has changed length or sample rate")
        cues = captions(events,audio) if overlay else []
        del audio
        score.mix(project/"mix.wav",temp/"stereo.wav",events,episode,theme_gain=gain)
        vf = (f"scale={width}:{height}:flags=lanczos:out_color_matrix=bt709,setsar=1,"
              "unsharp=5:5:0.24:3:3:0")
        outputs = ["episode.mp4"]
        if overlay:
            text_artifacts(temp,cues,title,episode,media["seconds"])
            outputs.extend(["captions.ass","captions.srt"])
            vf += ",ass=captions.ass"
        # The default 1 kHz movie clock truncates some 24 fps edits by 16
        # samples. Keep the MP4 edit list and both tracks on exact ticks.
        # Dynamic loudnorm can return every sample but date its last block
        # 50 ms late. Derive timestamps from the resampled PCM count.
        af = loudness(temp/"stereo.wav")+f",aresample={RATE},asetpts=N/SR/TB"
        subprocess.run([binary("ffmpeg"),"-v","error","-xerror","-nostdin","-i",movie.resolve(),
                        "-i","stereo.wav","-map","0:v:0","-map","1:a:0","-vf",vf,
                        "-af",af,"-ar","48000","-ac","2","-c:a","aac","-b:a","192k",
                        "-c:v","libx264","-pix_fmt","yuv420p","-crf","17","-preset","fast","-colorspace","bt709",
                        "-color_trc","bt709","-color_primaries","bt709","-movflags","+faststart",
                        "-movie_timescale",str(RATE),"-video_track_timescale","24000",
                        "-metadata","title="+title,"episode.mp4"],check=True,cwd=temp)
        checked = verify_delivery(temp/"episode.mp4")
        files = {file:checksum(temp/file) for file in outputs}
        dump(temp/"delivery.json",{"key":key,"episode":episode,"film":receipt["sha256"],"media":checked,
                                  "overlay":overlay,"theme_gain":gain,"titles":len(cues),"files":files,
                                  "seconds":round(time.monotonic()-start,2)})
        for name in [*files,"delivery.json"]:
            os.replace(temp/name,folder/name)
    return delivery
