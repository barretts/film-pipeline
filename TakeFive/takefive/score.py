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


def mix(source, target, events, episode, *, theme_gain=1.):
    voice,rate = read_wav(source)
    if rate!=RATE or not len(voice):
        raise ValueError("Expected a 48 kHz production mix")
    count = len(voice)
    music = theme(count,episode) if theme_gain else np.zeros((count,2))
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
    music *= theme_gain*.026/max(.001,float(np.sqrt(np.mean(music**2))))
    music *= np.repeat(envelope,tick)[:count,None]
    fade = min(round(RATE*.43),count)
    music[-fade:] *= np.linspace(1,0,fade)[:,None]
    room = voice.copy()
    for event in events:
        if event.get("exterior") or event.get("mode")=="radio":
            first = event["at_sample"]
            room[first:first+event["samples"]] = 0.
    for channel in (0,1):
        music[:,channel] += voice
        for delay,level in ((.022,.061),(.041,.037),(.063,.023),(.092,.016)):
            shift = round((delay+.003*channel)*RATE)
            music[shift:,channel] += room[:-shift]*level
    music *= min(1.,.95/np.max(np.abs(music)))
    with wave.open(str(target),"wb") as out:
        out.setparams((2,2,RATE,count,"NONE",""))
        out.writeframes(np.rint(music*32767).astype("<i2").tobytes())
