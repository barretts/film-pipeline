"""The text -> clocks -> prompt -> H3 path without a model in the test runner."""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"generation"))
import h3
from story_pictures import episode_recipes
from takefive.audio import save_wav,read_wav
from takefive.casting import cast
from takefive.screenplay import screenplay
from takefive.story_audio import write_performances, RATE, FRAME


class EpisodeTests(unittest.TestCase):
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
            save_wav(wav,np.sin(np.arange(RATE)*.05)*.25)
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
            cast(plan,folder,{},{})
            _,motion,_ = episode_recipes(plan,timing,events,1,"live action",True)
            prompt = motion["shots"]["shot001"]["prompt"]
            self.assertIn("Second.",prompt)
            self.assertNotIn("Third.",motion["shots"]["shot002"]["prompt"])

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
