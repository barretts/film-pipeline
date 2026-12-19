"""Perform the dry camera recording on a single tracked H3 face using local MuseTalk 1.5.

This subprocess runs in runtime/sync, after ComfyUI has released the GPU. The
original full frame remains the plate for every frame. Only the lower lip area
of the moving face is composited. Extra H3 padding is excluded from the edit.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import time
import wave

import cv2
import mediapipe as mp
import numpy as np
from scipy.signal import resample_poly
import torch
from diffusers import AutoencoderKL, UNet2DConditionModel
from transformers import WhisperFeatureExtractor, WhisperModel

FPS = 24
BATCH = 6
DTYPE = torch.float16


def samples(path):
    with wave.open(str(path),"rb") as wav:
        if wav.getparams()[:3] != (1,2,48000) or wav.getnframes()%2000:
            raise ValueError("Expected a frame-aligned 48 kHz mono camera guide")
        return np.frombuffer(wav.readframes(wav.getnframes()),"<i2").astype(np.float32)/32768


class Performance:
    def __init__(self, models):
        if not torch.cuda.is_available():
            raise RuntimeError("The speech pass requires CUDA")
        self.vae = AutoencoderKL.from_pretrained(str(models/"sd-vae"),local_files_only=True,
                                                 use_safetensors=False).to("cuda",DTYPE).eval()
        config = json.loads((models/"musetalkV15"/"musetalk.json").read_text())
        self.unet = UNet2DConditionModel.from_config(config)
        self.unet.load_state_dict(torch.load(models/"musetalkV15"/"unet.pth",
                                              map_location="cpu",weights_only=True))
        self.unet.to("cuda",DTYPE).eval()
        self.features = WhisperFeatureExtractor.from_pretrained(str(models/"whisper"),local_files_only=True)
        self.encoder = WhisperModel.from_pretrained(str(models/"whisper"),local_files_only=True,
                                                     use_safetensors=False).encoder.to("cuda",DTYPE).eval()
        # 10 Whisper instants per video frame, each with 5 hidden layers.
        phase = torch.arange(50)[:,None]*torch.exp(torch.arange(0,384,2)*(-math.log(10000)/384))
        self.position = torch.stack([phase.sin(),phase.cos()],dim=2).reshape(1,50,384).to("cuda",DTYPE)
        self.step = torch.zeros(1,dtype=torch.long,device="cuda")

    def prompts(self, signal):
        count = len(signal)//2000
        if count>FPS*30:
            raise ValueError("A single camera guide can be at most 30 seconds")
        mel = self.features(resample_poly(signal,1,3),sampling_rate=16000,return_tensors="pt").input_features
        features = self.encoder(mel.to("cuda",DTYPE),output_hidden_states=True).hidden_states
        encoded = torch.stack(features,dim=2)[0,:count*50//FPS]
        # Two video frames of left context, rounded to the 50 Hz audio grid.
        pad = encoded.new_zeros(2*math.ceil(50/FPS),5,384)
        padded = torch.cat((pad,encoded,pad))
        index = (torch.arange(count)[:,None]*50//FPS)+torch.arange(10)
        return padded[index].reshape(count,50,384)+self.position

    def generate(self, crops, prompts):
        reference = torch.from_numpy(np.stack(crops)).permute(0,3,1,2).to("cuda",DTYPE)/127.5-1
        masked = reference.clone()
        masked[:,:,128:,:] = -1
        factor = self.vae.config.scaling_factor
        codes = self.vae.encode(torch.cat((masked,reference))).latent_dist.mode()*factor
        prediction = self.unet(torch.cat(codes.chunk(2),dim=1),self.step,encoder_hidden_states=prompts).sample
        faces = self.vae.decode(prediction/factor).sample
        if not torch.isfinite(faces).all():
            raise ValueError("Speech model produced a non-finite frame")
        return ((faces.float()+1)*127.5).clamp(0,255).round().byte().permute(0,2,3,1).cpu().numpy()


def track(rgb, mesh, previous):
    found = mesh.process(rgb).multi_face_landmarks
    if not found or len(found)!=1:
        return None
    h,w = rgb.shape[:2]
    xy = np.asarray([(p.x*w,p.y*h) for p in found[0].landmark])
    # Same geometry as the jaw/bridge crop used during MuseTalk training.
    left,right = xy[:,0].min(),xy[:,0].max()
    chin = xy[152,1]
    top = 2*xy[197,1]-chin
    box = np.array([left,top,right,chin+(right-left)*.045])
    lips = (xy[13]+xy[14])*.5
    span = np.linalg.norm(xy[61]-xy[291])
    if span<10 or not (0<lips[0]<w and 0<lips[1]<h):
        return None
    if previous is not None and np.linalg.norm(previous[4:6]-lips)>max(15,.60*previous[6]):
        return None
    return np.concatenate((box,lips,[span]))


def blend(frame, generated, region):
    h,w = frame.shape[:2]
    x,y,r,b = np.clip(np.rint(region[:4]),0,[w,h,w,h]).astype(int)
    patch = frame[y:b,x:r]
    gx,gy,span = region[4:]
    yy,xx = np.ogrid[y:b,x:r]
    distance = np.sqrt(((xx-gx)/(.73*span))**2+((yy-gy-.055*span)/(.43*span))**2)
    alpha = np.clip((1-distance)*2.9,0.,1.).astype(np.float32)[:,:,None]
    alpha = alpha*alpha*(3-2*alpha)
    generated = cv2.resize(generated[:,:,::-1],(r-x,b-y),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    # Match the surrounding skin without altering lip or teeth contrast.
    rim = (distance>.83)&(distance<1.04)
    if rim.any():
        bias = np.median(patch[rim].astype(np.float32)-generated[rim],axis=0)
        generated = np.clip(generated+bias.clip(-20,20),0,255)
    # The decoder produces a 256 px face even in a close-up. Restore edge
    # contrast and the plate's fine grain around the mouth, never the old lips.
    soft = cv2.GaussianBlur(generated,(0,0),max(.9,span*.022))
    source = patch.astype(np.float32)
    grain = (source-cv2.GaussianBlur(source,(0,0),.84)).clip(-12,12)
    texture = np.clip((distance-.28)*2.6,0.,1.)[:,:,None]
    detail = (generated+.88*(generated-soft)+grain*texture).clip(0,255)
    patch[:] = np.rint(alpha*detail+(1-alpha)*patch).astype(np.uint8)


def performance(model, item, ffmpeg):
    signal = samples(item["guide"])
    count = len(signal)//2000
    prompts = model.prompts(signal)
    cap = cv2.VideoCapture(item["video"])
    frames,regions = [],[]
    try:
        if not cap.isOpened() or abs(cap.get(cv2.CAP_PROP_FPS)-FPS)>.001:
            raise ValueError("Expected a playable 24 fps source clip")
        # Only a scripted single gets a camera guide. Lock to the original
        # track so an overlapping second detection cannot steal a close-up.
        last = None
        with mp.solutions.face_mesh.FaceMesh(max_num_faces=1,min_detection_confidence=.45) as mesh:
            for _ in range(count):
                ok,frame = cap.read()
                if not ok:
                    raise ValueError("Video ended before the camera track")
                region = track(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB),mesh,last)
                if region is not None:
                    last = region
                regions.append(region)
                frames.append(frame)
    finally:
        cap.release()
    active = np.sqrt(np.mean(signal.reshape(-1,2000)**2,axis=1))>.012
    valid = [i for i,region in enumerate(regions) if region is not None]
    missed = [i for i,speaking in enumerate(active) if speaking and regions[i] is None]
    if len(missed)>max(2,active.sum()*.05) or not valid:
        raise ValueError(f'Cannot track one speaking face in {item["name"]} on {len(missed)} voiced frames. '
                         'Use --restage with a clear single or mark the line offscreen.')
    h,w = frames[0].shape[:2]
    for start in range(0,len(valid),BATCH):
        indices = valid[start:start+BATCH]
        crops = []
        for i in indices:
            x,y,r,b = np.clip(np.rint(regions[i][:4]),0,[w,h,w,h]).astype(int)
            image = cv2.cvtColor(frames[i][y:b,x:r],cv2.COLOR_BGR2RGB)
            crops.append(cv2.resize(image,(256,256),interpolation=cv2.INTER_LANCZOS4))
        for i,mouth in zip(indices,model.generate(crops,prompts[indices])):
            blend(frames[i],mouth,regions[i])
    command = [ffmpeg,"-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-video_size",f"{w}x{h}",
               "-framerate",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-preset","fast",
               "-crf","14","-pix_fmt","yuv420p","-video_track_timescale","24000",item["out"]]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for frame in frames:
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError(f'Encoding failed in {item["name"]}')
    return {"tracked":len(valid),"frames":count,"voiced":int(active.sum()),"missed_voiced":missed}


@torch.inference_mode()
def run(manifest):
    batch = json.loads(manifest.read_text(encoding="utf-8"))
    torch.set_num_threads(4)
    print("Loading local MuseTalk, VAE and Whisper",flush=True)
    model = Performance(Path(batch["models"]))
    for item in batch["shots"]:
        start = time.monotonic()
        print("Performing",item["name"],flush=True)
        report = performance(model,item,batch["ffmpeg"])
        report["seconds"] = round(time.monotonic()-start,2)
        report["peak_vram_mib"] = round(torch.cuda.max_memory_allocated()/2**20)
        Path(item["report"]).write_text(json.dumps(report,indent=2),encoding="utf-8")
        print(item["name"],report,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest",type=Path)
    run(cli.parse_args().manifest)
