"""Schedule dialogue once on the film clock and derive the dry camera guides from it."""
import math
import shutil
import subprocess
import wave

import numpy as np

from .audio import RATE, read_wav, save_wav, speech, resample
from . import voices as local_voices
from .script import FPS, binary, dump


FRAME = RATE // FPS
KNOCKS = (.45,.80,1.16)
CUES = ("none","knock","door","footsteps","rain","wind","static","bell","click","typing",
        "shopbell","scanner","approved")
VOICES = {"Kristin":"en_US-kristin-medium","Ryan":"en_US-ryan-medium"}
VOICES.update({name:"kokoro:"+name for name in local_voices.ENGLISH})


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


def trim_edges(samples):
    active = np.flatnonzero(abs(samples)>max(.002,np.max(abs(samples))*.008))
    if not len(active):
        return samples
    return samples[max(0,active[0]-int(.065*RATE)):active[-1]+int(.095*RATE)+1]


def performance(line, cache, recording, synthesize=None):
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
        samples = trim_edges(resample(samples,rate))
    else:
        notes = {s.strip().lower() for s in line.get("tone","").split(",")}
        pace = 1.15 if "slow" in notes else .91 if "quick" in notes else 1.
        spoken = line.get("spoken_text",line["text"])
        if line["voice"] in local_voices.ENGLISH:
            if pace==1.:
                if notes & {"softly","quietly","hesitant","sadly","devastated"}:
                    pace = 1.09
                elif notes & {"angry","urgently","urgent","sharply"}:
                    pace = .93
            path = synthesize(line["voice"],spoken,round(1/pace,3),cache)
            samples,rate = read_wav(path)
            samples = trim_edges(resample(samples,rate))
        else:
            _, samples, _ = speech({"voice":VOICES[line["voice"]],"line":spoken,"length_scale":pace,
                                    "visemes":line.get("classic",False)},cache)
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


def word_boundary(line,signal,cache,synthesize=None):
    # Align scratch readings of both phrases against the uninterrupted take.
    # Only the original full recording is used for performance and the mix.
    suffix = line["cut_before"]
    prefix = line["text"][:-len(suffix)].strip()
    def reference(text):
        part = dict(line,text=text,spoken_text=text)
        return speech_features(performance(part,cache,None,synthesize) if synthesize else performance(part,cache,None))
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


def retained_line(line,path,cache):
    """Keep the exact finished voice, even if the synthesizer has changed."""
    pcm,rate=read_wav(path)
    if rate!=RATE or not len(pcm) or not pcm.any():
        raise ValueError(f"Invalid saved voice for {line['id']}")
    # save_wav quantizes by 32767, the normal decoder uses 32768.
    stored=pcm*32768
    if line["voice"] in local_voices.ENGLISH:
        # Recover the pre-quantization samples for a byte-identical original
        # mix when available. Never start a voice process for a locked take.
        text=line.get("spoken_text",line["text"])
        for spoken in dict.fromkeys((local_voices.kokoro_text(text),text)):
            def cached(voice,_text,speed,cache):
                return local_voices.cache_path(cache,voice,spoken,speed)
            try:
                samples=performance(line,cache,None,cached)
            except (OSError,ValueError,EOFError,wave.Error):
                continue
            if np.array_equal(np.int16(samples*32767),stored):
                return samples
    return stored/32767


def write_performances(shots, output, cache, seed, recordings=None, *, align_words=False, sounds=None, kept_voices=None):
    with local_voices.studio() as synthesize:
        return _schedule(shots,output,cache,seed,recordings,synthesize,align_words,sounds,kept_voices)


def _schedule(shots,output,cache,seed,recordings,synthesize,align_words,sounds=None,kept_voices=None):
    """Use the same sample positions for dialogue, the editor and H3's dry stems."""
    recordings = recordings or {}
    cache.mkdir(parents=True,exist_ok=True)
    voices = output/"voices"
    voices.mkdir(exist_ok=True)
    events, audio, starts, lengths = [], {}, [], []
    unknown = recordings.keys() - {l["id"] for shot in shots for l in shot["lines"]}
    if unknown:
        raise ValueError(f"Unknown recording IDs: {sorted(unknown)}")
    for shot in shots:
        for line in shot["lines"]:
            if line["mode"]=="onscreen" and shot["visible"]!=[line["speaker"]]:
                raise ValueError(f'{shot["id"]} needs one speaking face. Use Camera: shoulder over NAME for a listener.')
            key = line["id"]
            kept=(kept_voices or {}).get(key)
            if kept is not None and (key not in recordings or recordings[key].resolve()==kept):
                signal=retained_line(line,kept,cache)
            elif line["voice"] in local_voices.ENGLISH:
                signal=performance(line,cache,recordings.get(key),synthesize)
            else:
                signal=performance(dict(line,classic=shot.get("classic",False)),cache,recordings.get(key))
            save_wav(voices/(key+".wav"),signal)
            audio[key] = signal
    starts_by_line = {}
    if align_words:
        from .alignment import align,boundary as cut_sample
        starts_by_line = align(voices,[l for s in shots for l in s["lines"]],cache)
    first = end = 0
    for i,shot in enumerate(shots):
        starts.append(first//FRAME)
        lines = shot["lines"]
        tight = bool(lines and (lines[0]["delivery"]=="tight" or lines[0].get("cut_before")))
        classic = shot.get("classic",False)
        requested = shot["seconds"]
        if lines and shot.get("planned_duration") and not classic and requested==5:
            requested = None
        minimum = round((requested or (.75 if tight else (4.2 if classic else 1.25) if lines else 2.8))*FPS)
        length = minimum
        for j,line in enumerate(lines):
            key = line["id"]
            speaker = synthesize if line["voice"] in local_voices.ENGLISH else None
            signal = audio[key]
            words = starts_by_line.get(key,[])
            cut_method = None
            delay = .78 if line["delivery"]=="after_beat" else .32
            if not j and shot["cue"]=="knock" and line["delivery"]=="after_beat":
                delay = KNOCKS[-1]+.16
            if "pause" in line:
                onset = max(first,end)+round(line["pause"]*RATE)
            elif line["delivery"]=="tight":
                onset = max(first+2*FRAME, end+3*FRAME if end else 0)
            else:
                onset = max(first+round(delay*RATE),end+round((.25 if j==0 else delay)*RATE))
            across = (line["delivery"]=="across_cut" and j==len(lines)-1 and i+1<len(shots))
            tail = min(round(.55*RATE),len(signal)//3) if across else 0
            if line.get("cut_before"):
                if not across:
                    raise ValueError("A word cut needs an outgoing line and another shot")
                boundary = cut_sample(line,words,len(signal)) if words else None
                cut_method = "whisper" if boundary else "reference"
                if boundary is None:
                    boundary = word_boundary(dict(line,classic=classic),signal,cache,speaker)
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
                           "exterior":shot.get("exterior",False),
                           **({"word_samples":words} if words else {}),
                           **({"cut_method":cut_method,"cut_sample":boundary} if cut_method else {}),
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
    levels = (sounds or {}).get("gain",{})
    for event in events:
        signal = audio[event["id"]]
        if event["mode"]=="radio":
            low = np.convolve(signal,np.ones(6)/6,mode="same")
            signal = .5*np.tanh(3*(low-np.convolve(low,np.ones(92)/92,mode="same")))
        add_audio(mix,signal,event["at_sample"],levels.get("speech",1.))
    before_effects = mix.copy() if "effects" in levels else None
    effects = []
    for shot,start,length in zip(shots,starts,lengths,strict=True):
        custom = (sounds or {}).get(shot["id"])
        cues = shot.get("effects") or [{"cue":shot["cue"]}]
        if custom:
            cues = [dict(cues[0],cue="import"),*cues[1:]]
        for n,cue in enumerate(cues):
            if cue["cue"] not in CUES and not (custom and not n and cue["cue"]=="import"):
                raise ValueError(f'{shot["id"]}: unknown sound {cue["cue"]}')
            if cue["cue"]=="none":
                continue
            at = cue.get("at")
            offset = round((length-1)*FRAME*at) if at is not None else None
            if not n and "sfx_time" in shot:
                offset = round(shot["sfx_time"]*RATE)
            if offset is not None and not 0<=offset<length*FRAME:
                raise ValueError(f'{shot["id"]}: place the sound inside this shot')
            if cue["cue"]=="import":
                wave,rate = read_wav(custom)
                if not len(wave):
                    raise ValueError(f'{shot["id"]}: empty sound file')
                offset = offset or 0
                add_audio(mix,resample(wave,rate),start*FRAME+offset)
            else:
                practical(mix,dict(shot,cue=cue["cue"]),start*FRAME,length*FRAME,rng,offset)
            effects.append(dict(shot=shot["id"],cue=cue["cue"],event=cue.get("event"),
                                at_sample=start*FRAME+offset if offset is not None else None))
    if before_effects is not None:
        mix = before_effects+(mix-before_effects)*levels["effects"]
    if (sounds or {}).get("music"):
        music = sounds["music"]
        fmt = music.suffix.lower().lstrip(".")
        audio_track = subprocess.run([binary("ffmpeg"),"-nostdin","-v","error","-xerror",
            "-f",fmt,"-i",music,"-map","0:a:0","-t",str(first/RATE),"-ac","1","-ar",str(RATE),
            "-f","s16le","pipe:1"],capture_output=True,timeout=100)
        samples = np.frombuffer(audio_track.stdout,dtype="<i2").astype(float)/32768
        if not len(samples) or audio_track.returncode:
            raise ValueError("Unable to decode the music track. Supply WAV or MP3 audio.")
        fade = min(len(samples)//2,round(.35*RATE))
        if fade:
            samples[-fade:] *= np.linspace(1.,0.,fade)
        add_audio(mix,samples,0,levels.get("music",.16))
    dump(output/"effects.json",effects)
    for shot,start,length in zip(shots,starts,lengths,strict=True):
        guide = np.zeros(length*FRAME)
        for event in events:
            if event["mode"]=="onscreen" and shot["visible"]==[event["speaker"]]:
                add_audio(guide,audio[event["id"]],event["at_sample"]-start*FRAME)
        save_wav(output/(shot["id"]+"-camera.wav"),guide)
    save_wav(output/"mix.wav",mix/max(1.,np.max(abs(mix))/.96))
    dump(output/"dialogue.json",events)
    return {"fps":FPS,"rate":RATE,"frames":first//FRAME,"lengths":lengths,"starts":starts},events


def practical(track, shot, first, length, rng, offset=None):
    cue = shot["cue"]
    if cue == "none":
        return
    if cue=="shopbell":
        # Let the bell decay across a cut. The scene event determines the first strike.
        at = (offset if offset is not None else .085*length)/RATE
        t = np.arange(round(.95*RATE))/RATE
        for delay, gain, pitch in ((0,.094,1.),(.137,.062,1.008),(.312,.028,.996)):
            chime = sum(level*np.sin(math.tau*hz*pitch*t)*np.exp(-decay*t)
                        for hz,level,decay in ((1280,1,5.8),(1943,.58,7.2),(3410,.30,10),(5065,.13,14)))
            add_audio(track,chime*(1-np.exp(-1200*t)),first+round((at+delay)*RATE),gain)
        return
    if cue in ("scanner","approved"):
        # The single scan and rising payment confirmation should read even on phone speakers.
        tones = ((0,2380,.108),) if cue=="scanner" else ((0,988,.099),(.108,1480,.185))
        at = offset if offset is not None else round((.49 if cue=="scanner" else .64)*length)
        for delay,hz,seconds in tones:
            t = np.arange(round(seconds*RATE))/RATE
            env = np.clip(np.minimum(t/.005,(seconds-t)/.023),0,1)
            wave = np.sin(math.tau*hz*t)+.14*np.sin(math.tau*2*hz*t)
            add_audio(track,wave*env,first+at+round(delay*RATE),.092)
        return
    if cue=="typing":
        # Each switch has a short downstroke and a lighter spring return.
        at = offset/RATE if offset is not None else .025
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
        if offset:
            first += offset
            length -= offset
        if length<FRAME:
            return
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
    offsets = KNOCKS if cue=="knock" else (np.arange(.35,length/RATE-.20,.54)
                                                     if cue=="footsteps" else [.65])
    if offset is not None:
        offsets = np.arange(offset/RATE,length/RATE,.54) if cue=="footsteps" else [offset/RATE]
    elif cue=="click":
        from .prop_library import MOVE_START, MOVE_END
        for name,movement in shot.get("objects",{}).items():
            if name in shot["props"] and movement["start"]!=movement["end"]:
                phase = MOVE_END if movement["interaction"] in ("place","slide") else MOVE_START
                offsets = [phase*(length-FRAME)/RATE]
                break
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
