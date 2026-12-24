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
    def test_dynamic_loudness_cannot_extend_the_audio_track_by_50ms(self):
        with tempfile.TemporaryDirectory() as work:
            project = Path(work)
            movie = project/"film.mp4"
            frames = 90
            save_wav(project/"mix.wav",np.sin(np.arange(frames*2000)*.03)*.12)
            ffmpeg("-f","lavfi","-i","color=size=90x160:rate=24","-i",project/"mix.wav",
                   "-t",str(frames/24),"-c:v","libx264","-threads","1","-c:a","aac",
                   "-movie_timescale","48000",movie)
            dump(project/"run.json",{"sha256":checksum(movie),"media":verify_film(movie,frames,90,160)})
            dump(project/"dialogue.json",[])
            dump(project/"scene.json",{"title":"A long tail"})
            with patch("takefive.social.loudness",return_value="loudnorm=I=-16:TP=-1.5:LRA=9"):
                delivered = export(project,1,overlay=False)
            stream = next(s for s in probe(delivered)["streams"] if s["codec_type"]=="audio")
            self.assertEqual((stream["start_pts"],stream["duration_ts"]),(0,frames*2000))

    def test_export_keeps_the_final_fractional_millisecond_on_both_tracks(self):
        from fractions import Fraction
        from takefive.review import check_timestamps
        with tempfile.TemporaryDirectory() as work:
            project = Path(work)
            movie = project/"film.mp4"
            frames = 47
            save_wav(project/"mix.wav",np.sin(np.arange(frames*2000)*.03)*.12)
            ffmpeg("-f","lavfi","-i","testsrc2=size=180x320:rate=24","-i",project/"mix.wav",
                   "-t",str(frames/24),"-c:v","libx264","-threads","1","-c:a","aac",
                   "-movie_timescale","48000",movie)
            dump(project/"run.json",{"sha256":checksum(movie),"media":verify_film(movie,frames,180,320)})
            dump(project/"dialogue.json",[])
            dump(project/"scene.json",{"title":"Short cut"})
            clean = export(project,1,overlay=False)
            check_timestamps(clean,frames)
            for stream in probe(clean)["streams"]:
                self.assertEqual(Fraction(stream["time_base"])*int(stream["duration_ts"]),Fraction(frames,24))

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
            with patch("takefive.score.theme",side_effect=AssertionError("Unexpected second score")):
                dump(project/"director.json",{"editable_inputs":{"music":{"film":"original.wav"}}})
                own=export(project,2,overlay=False)
                self.assertNotEqual(own,clean)
                dump(project/"director.json",{"editable_inputs":{"gain":{"music":0}}})
                self.assertEqual(export(project,2,overlay=False),own)
            self.assertEqual(delivered.stat().st_mtime_ns,modified)
            self.assertEqual(original,checksum(movie))
