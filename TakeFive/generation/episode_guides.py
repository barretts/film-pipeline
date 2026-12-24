"""Conform the rehearsal to the native H3 frame grid."""
from h3 import model_frames
from takefive.finishing import checksum
from takefive.production import ffmpeg, probe, staging


def episode_guides(project, direction, timing, guides, fingerprints):
    """Conform Blender steering to the same cut and model grid as the dry performance."""
    if not guides:
        return
    shots = direction["shots"]
    unknown = guides.keys()-shots.keys()
    if unknown:
        raise ValueError("Unknown guide shots: "+", ".join(sorted(unknown)))
    folder = project/"guides"
    folder.mkdir(exist_ok=True)
    for name,frames in zip(shots,timing["lengths"],strict=True):
        if name not in guides:
            continue
        source = guides[name]
        info = probe(source)
        stream = next((s for s in info["streams"] if s["codec_type"]=="video"),None)
        if stream is None:
            raise ValueError(f"{name} has no steering video")
        seconds = float(stream.get("duration",info["format"].get("duration","0")))
        if abs(seconds*24-frames)>.5:
            raise ValueError(f"{name} needs {frames} frames at 24 fps, steering lasts {seconds:.3f} seconds")
        head = shots[name].get("head",0)
        length = model_frames(frames+head+shots[name].get("tail",0))
        width,height = direction["camera_width"],direction["camera_height"]
        if abs(stream["width"]*height/(stream["height"]*width)-1)>.05:
            raise ValueError(f"Use the episode's portrait aspect ratio for {name} steering")
        # REF2VA encodes steering at the reference's own size. Feeding it a
        # second 576x1024 sequence can swamp 16 GB cards. Keep all the motion
        # frames on the preview grid and leave the camera and photos untouched.
        if (width,height)==(576,1024):
            width,height = 352,640
        # H3 rounds reference lengths down to its 5+17n grid. Pad the tail
        # explicitly so the last part of a directed action cannot disappear.
        path = folder/(name+".mp4")
        with staging(folder) as temp:
            out = temp/path.name
            vf = (f"fps=24,scale={width}:{height},setsar=1,trim=end_frame={frames},"
                  f"tpad=start_mode=clone:start={head}:stop_mode=clone:stop={length-frames-head}")
            ffmpeg("-xerror","-i",source,"-map","0:v:0","-an","-vf",vf,"-c:v","libx264","-crf","14",
                   "-pix_fmt","yuv420p","-video_track_timescale","24000",out)
            if (int(probe(out)["streams"][0].get("nb_frames",0))!=length
                    or checksum(source)!=fingerprints[name]):
                raise ValueError(f"Unexpected length or changed source for {name} steering")
            out.replace(path)
        # Preserve all the writer's still-life anchors on the edit clock.
        # For movement, the guide controls blocking after the opening.
        if not shots[name].get("hold_opening"):
            shots[name]["photo_frames"] = [0]
        shots[name]["guide"] = {"sha256":checksum(path),"source":fingerprints[name],"frames":length}
        if shots[name].get("hold_opening") and len(shots[name]["photo_frames"])>2:
            shots[name]["prompt"] += " Match the fixed arrangement in <Video 1> for the whole shot."
        else:
            shots[name]["prompt"] += " Follow <Video 1> for blocking and timing. Use the photographed cast and set."
