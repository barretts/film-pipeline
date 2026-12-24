"""Prepare the stereo dry stem used for local video conditioning."""
from array import array
import wave


def voice_stem(source, output, samples, offset=0):
    # Match the audio VAE's stereo input and preserve every sample on both channels.
    stereo = array("h",[0]) * (2*samples)
    if source:
        with wave.open(str(source), "rb") as voice:
            channels = voice.getnchannels()
            if channels not in (1,2) or (voice.getsampwidth(), voice.getframerate()) != (2,48000):
                raise ValueError(f"Unexpected camera recording: {source}")
            if offset<0 or voice.getnframes()+offset>samples:
                raise ValueError("The voice recording exceeds the guide duration.")
            data = array("h")
            data.frombytes(voice.readframes(voice.getnframes()))
            if channels == 2:
                stereo[2*offset:2*offset+len(data)] = data
            else:
                stereo[2*offset+0:2*(offset+len(data)):2] = data
                stereo[2*offset+1:2*(offset+len(data)):2] = data
    with wave.open(str(output), "wb") as voice:
        voice.setparams((2,2,48000,0,"NONE",""))
        voice.writeframes(stereo.tobytes())
