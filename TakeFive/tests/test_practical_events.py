"""Practical sounds follow individual pictured events, never the speaking-face stem."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from takefive import story_audio as audio


class SoundEvents(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.shots = [
            dict(id="shot001",visible=[],seconds=1,cue="none",lines=[],
                 effects=[dict(cue="shopbell",event="entry",at=.25),
                          dict(cue="scanner",event="read",at=.90)]),
            dict(id="shot002",visible=[],seconds=1,cue="none",lines=[],
                 effects=[dict(cue="approved",event="paid",at=.25)])]

    def run_mix(self,**kw):
        audio._schedule(self.shots,self.root,self.root/"cache",2,None,None,False,**kw)
        events = json.loads((self.root/"effects.json").read_text())
        wave = audio.read_wav(self.root/"mix.wav")[0]
        for shot in self.shots:
            dry = audio.read_wav(self.root/(shot["id"]+"-camera.wav"))[0]
            self.assertEqual(abs(dry).max(),0)
        return events,wave

    def test_measured_events_and_silent_face_stems(self):
        events,wave = self.run_mix()
        t1,t2,t3 = [e["at_sample"] for e in events]
        self.assertEqual(t1,round(.25*(audio.FPS-1)*audio.FRAME))
        self.assertEqual(t3,t1+audio.RATE)
        self.assertEqual([r["event"] for r in events],["entry","read","paid"])
        self.assertLess(abs(wave[:t1]).max(),.02)
        for t in t1,t2,t3:
            self.assertGreater(abs(wave[t:t+audio.FRAME]).max(),.06)

    def test_custom_effect_and_timing_leave_other_events_in_place(self):
        before,old = self.run_mix()
        custom = self.root/"custom.wav"
        audio.save_wav(custom,np.full(audio.FRAME,.12))
        self.shots[0]["sfx_time"] = .1
        after,new = self.run_mix(sounds={"shot001":custom})
        self.assertEqual(after[1:],before[1:])
        self.assertEqual(after[0]["at_sample"],audio.RATE//10)
        self.assertEqual(after[0]["cue"],"import")
        self.assertFalse(np.array_equal(old,new))
        self.assertGreater(abs(new[audio.RATE//10:audio.RATE//10+audio.FRAME]).max(),.1)
        for e in after[1:]:
            self.assertGreater(abs(new[e["at_sample"]:e["at_sample"]+audio.FRAME]).max(),.06)

    def test_unknown_or_outside_event(self):
        self.shots[0]["sfx_time"] = 1.
        with self.assertRaisesRegex(ValueError,"inside"):
            self.run_mix()
        self.shots[0]["effects"][1]["cue"] = "not-in-library"
        del self.shots[0]["sfx_time"]
        with self.assertRaisesRegex(ValueError,"unknown sound"):
            self.run_mix()

    def test_tones_are_checked_at_the_declared_sample(self):
        from takefive.review import effect_matches
        events,wave=self.run_mix()
        report=effect_matches(events,wave)
        self.assertEqual([row["event"] for row in report],["entry","read","paid"])
        self.assertTrue(all(row["waveform_match"]>.9 for row in report),report)
        shifted=[{**row,"at_sample":row["at_sample"]+audio.RATE//4} for row in events]
        self.assertTrue(all(row["waveform_match"]<.45 for row in effect_matches(shifted,wave)))
        self.assertEqual(effect_matches(events,np.zeros_like(wave))[0]["waveform_match"],0.)
        for cue in (dict(shot="x",cue="import",at_sample=0),dict(shot="x",cue="shopbell",at_sample=None)):
            self.assertIsNone(effect_matches([cue],wave)[0]["waveform_match"])
