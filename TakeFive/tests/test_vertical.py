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
from takefive.review import check_timestamps, prop_cuts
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
            refs = {"prop_key":"a"*64}
            last = first/"looks"/"end_s1.png"
            Image.new("RGB",(9,16),"red").save(last)
            dump(first/"opening-takes.json",{"s1":{"sha256":checksum(first/"looks"/"s1.png"),
                                                   "references":refs,"seconds":21.5},
                                              "end_s1":{"sha256":checksum(last),"references":refs,"seconds":15.5}})
            dump(second/"opening-takes.json",{"s2":{"seconds":12.5}})
            dump(first/"effects.json",[dict(shot="s1",cue="shopbell",at_sample=90)])
            dump(second/"effects.json",[dict(shot="s2",cue="scanner",at_sample=0),
                                        dict(shot="s2",cue="door",at_sample=None)])
            prepend(prefix(first,90,160),second,first)
            self.assertEqual([e["at_sample"] for e in read_json(second/"effects.json")],[90,48000,None])
            self.assertEqual(read_json(first/"effects.json")[0]["at_sample"],90)
            self.assertEqual(list(read_json(second/"opening-takes.json")),["s2"])
            self.assertEqual(checksum(second/"looks"/last.name),checksum(last))
            self.assertEqual(read_json(second/"extension.json")["retained_openings"]["end_s1"],
                             {"sha256":checksum(last),"references":refs})
            scene = {"shots":[{"id":"s1","props":{"key":"Desk"},"place":"Lobby"},{"id":"s2"}]}
            args = second,scene,read_json(second/"render.json")["timing"],{"references":refs},"key"
            self.assertEqual(prop_cuts(*args)["cuts"][0]["shot"],"s1")
            photo = second/"looks"/"s1.png"
            image = photo.read_bytes()
            photo.write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError,"changed reference"):
                prop_cuts(*args)
            photo.write_bytes(image)
            extended = finish(second,second/"edits",{"s2":footage},"longer edit")
            self.assertEqual(checksum(extended/"shots"/"s1.mp4"), old_hash)
            self.assertEqual(read_json(second/"dialogue.json")[1]["at_sample"],48123)
            self.assertEqual(verify_film(extended/"film.mp4",48,90,160)["seconds"],2.)
            (old/"shots"/"s1.mp4").write_bytes(b"damaged")
            with self.assertRaises(ValueError):
                prefix(first,90,160)
