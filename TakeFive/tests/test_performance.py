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
            with self.assertRaisesRegex(FileNotFoundError,"Missing performance"):
                performance.resolve(root,"auto")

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
