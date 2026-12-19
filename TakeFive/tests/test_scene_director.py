"""Scene direction must preserve writer choices and bound spending."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import json
import tempfile
import unittest

from takefive.scene_director import direct, review, specification
from takefive.screenplay import screenplay
from steering.openrouter_client import budgeted_request

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT/"examples/spare-key/01-directed.txt").read_text(encoding="utf8")

class SceneTests(unittest.TestCase):
    def setUp(self):
        self.plan = screenplay(SCRIPT)
        self.args = SimpleNamespace(reuse_direction=None,director_model=None,seed=4101)

    def test_immutable_script_and_camera_locks(self):
        before = deepcopy(self.plan["shots"])
        notes = direct(self.plan,self.args)
        for original,s in zip(before,self.plan["shots"],strict=True):
            for field in ("id","place","props","action","lines"):
                self.assertEqual(s[field],original[field])
            if original.get("camera_lock"):
                self.assertNotIn("coverage",s)
                self.assertEqual(s["camera"],original["camera"])
            self.assertIn(s["id"],notes)
        self.assertEqual(self.plan["shots"][3]["performance"]["response"],"release")
        self.assertEqual(self.plan["shots"][3]["lines"][-1]["delivery"],"across_cut")

    def test_schema_rejects_changed_lock_unknown_gesture_and_missing_beat(self):
        _,schema,local = specification(self.plan)
        for field,value in (("coverage","tight"),("response","dance")):
            wrong = deepcopy(local)
            wrong["shot001"][field] = value
            with self.assertRaises(ValueError):
                review(wrong,schema)
        local.pop("shot001")
        with self.assertRaises(ValueError):
            review(local,schema)

    def test_saved_direction_edit_and_stale_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            direct(self.plan,self.args)
            self.args.reuse_direction = Path(tmp)/"director.json"
            self.plan["scene_direction"]["decisions"]["shot004"]["cue"] = "before"
            self.args.reuse_direction.write_text(json.dumps(self.plan),encoding="utf8")
            fresh = screenplay(SCRIPT)
            direct(fresh,self.args)
            self.assertEqual(fresh["shots"][3]["performance"]["cue"],"before")
            with self.assertRaisesRegex(ValueError,"Scene changed"):
                direct(screenplay(SCRIPT.replace("Rose","Rosa")),self.args)

    def test_revise_only_dependent_beats_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            direct(self.plan,self.args)
            saved = self.plan["scene_direction"]
            saved["decisions"]["shot007"]["reason"] = "Keep the visitor in focus."
            saved["decisions"]["shot004"]["reason"] = "Stale reading from earlier dialogue."
            self.args.reuse_direction = Path(tmp)/"director.json"
            self.args.reuse_direction.write_text(json.dumps(self.plan),encoding="utf8")
            self.args.reuse_unchanged = True
            fresh = screenplay(SCRIPT.replace("Rose","Rosa"))
            with patch("steering.openrouter_client.OpenRouter",side_effect=AssertionError):
                direct(fresh,self.args)
            result = fresh["scene_direction"]
            self.assertEqual(result["revised"],["shot003","shot004","shot005"])
            self.assertEqual(result["decisions"]["shot007"],saved["decisions"]["shot007"])
            self.assertNotEqual(result["decisions"]["shot004"],saved["decisions"]["shot004"])

    def test_budget_includes_failed_calls_and_deduplicates_cached_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            router = Mock()
            payload = {"provider":{"max_price":{"prompt":.3,"completion":1}},"max_completion_tokens":4000}
            router.json.return_value = {"id":"test","usage":{"cost":.60}}
            receipt = budgeted_request(router,payload,path,1)
            (path/"copy.json").write_text(json.dumps({"receipt":receipt}))
            with self.assertRaises(ValueError):
                budgeted_request(router,payload,path,.601)
            router.json.side_effect = TimeoutError
            with self.assertRaises(TimeoutError):
                budgeted_request(router,payload,path,1)
            with self.assertRaises(ValueError):
                budgeted_request(router,payload,path,.61)
            self.assertEqual(router.json.call_count,2)

    def test_automatic_shoulder_and_offscreen_listener(self):
        plan = screenplay(SCRIPT)
        direct(plan,self.args)
        focus = plan["shots"][1]
        self.assertEqual(focus["coverage"],"shoulder")
        self.assertEqual(focus["partner"],"Eli")
        self.assertEqual(focus["visible"],["June"])
        self.assertEqual(plan["shots"][5]["visible"],[])

    def test_bridge_crosses_cut_once_without_listener_speech(self):
        import numpy as np
        from takefive.story_audio import write_performances, read_wav
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch("takefive.story_audio.performance",return_value=np.full(48000,.24)):
                timing,events = write_performances(self.plan["shots"],folder,folder/"cache",17)
            event = next(e for e in events if e["delivery"]=="across_cut")
            boundary = timing["starts"][4]*2000
            self.assertLess(event["at_sample"],boundary)
            tail = event["at_sample"]+event["samples"]-boundary
            self.assertGreater(tail,0)
            mix,_ = read_wav(folder/"mix.wav")
            listener,_ = read_wav(folder/"shot005-camera.wav")
            self.assertGreater(float(np.mean(abs(mix[boundary:boundary+tail]))),.15)
            self.assertFalse(listener[:tail].any())
            self.assertEqual(len(events),9)

    def test_rejected_first_plan_and_correction_do_not_rebill(self):
        _,_,answer = specification(self.plan)
        self.args.director_model = "deepseek/deepseek-v4-flash-0731"
        self.args.director_budget = 1
        self.args.director_key_file = None
        def reply(key,data):
            return dict(id=key,model=self.args.director_model,usage={"cost":.01},
                        choices=[dict(finish_reason="stop",message={"content":json.dumps(data)})])
        with tempfile.TemporaryDirectory() as tmp, patch("takefive.scene_director.WORK",Path(tmp)), patch("steering.openrouter_client.OpenRouter") as router:
            router.return_value.json.side_effect = [reply("bad",{}),reply("fixed",answer)]
            for _ in range(2):
                direct(screenplay(SCRIPT),self.args)
            self.assertEqual(router.return_value.json.call_count,2)

    def test_word_cut_is_not_spoken_and_needs_a_listener(self):
        line = self.plan["shots"][3]["lines"][-1]
        self.assertEqual((line["text"],line["cut_before"]),("You held my hand.","my hand."))
        for value in ["[cut] My hand.", "You [cut] held [cut] my hand.", "You he[cut]ld my hand."]:
            with self.assertRaises(ValueError):
                screenplay(SCRIPT.replace("You held [cut] my hand.",value))
        with self.assertRaises(ValueError):
            screenplay(SCRIPT.split("June looks up")[0])

    def test_word_cut_aligns_against_the_complete_take(self):
        import numpy as np
        from takefive.story_audio import word_boundary
        def tone(n,hz):
            return .2*np.sin(np.arange(n)*hz*(2*np.pi/48000))
        line = self.plan["shots"][3]["lines"][-1]
        signal = np.concatenate([tone(14400,400),tone(33600,2350)])
        with patch("takefive.story_audio.performance",side_effect=[tone(17000,400),tone(28000,2350)]):
            self.assertAlmostEqual(word_boundary(line,signal,None),14400,delta=1200)

    def test_occluded_shoulder_falls_back_once(self):
        from steering.episode import verify_framing
        shot = {"id":"cut","camera":{"coverage":"shoulder","partner":"A","focus":"B"},
                "actors":{"A":{},"B":{}}}
        stage = {"shots":[shot]}
        face = dict(face=[.5,.6,2],top=[.5,.8,2],shoulders=[])
        sample = dict(objects={},people={"A":face,"B":face})
        timeline = {"cut":{"projection":[sample]*3}}
        self.assertEqual(verify_framing(stage,timeline,True),["cut"])
        self.assertEqual(shot["camera"]["coverage"],"angled")
        self.assertNotIn("A",shot["actors"])
        face["top"][1] = 1.1
        with self.assertRaisesRegex(ValueError,"safe area"):
            verify_framing(stage,timeline,False)

    def test_checked_in_hotel_plan_is_replayable_offline(self):
        from takefive.scene_director import shot_list
        self.args.reuse_direction = ROOT/"examples/spare-key/01-direction.json"
        direct(self.plan,self.args)
        eli = self.plan["shots"][3]
        self.assertEqual(eli["coverage"],"shoulder")
        self.assertEqual(eli["end_frame_note"],"free")
        self.assertIn("shot004-l2",shot_list(self.plan))

    def test_fresh_two_shot_and_insert_share_prop(self):
        script = (ROOT/"examples/01-last-train.txt").read_text(encoding="utf8")
        plan = screenplay(script)
        direct(plan,self.args)
        shared,_,insert = plan["shots"][:3]
        self.assertEqual(shared["coverage"],"pair")
        self.assertEqual(shared["props"],{"envelope":"Office"})
        self.assertEqual(shared["props"],insert["props"])
        self.assertEqual(insert["camera"],"insert")
