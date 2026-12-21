"""A retry or interrupted local job must leave a recoverable receipt."""
from pathlib import Path
import os
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from takefive import allowance
from takefive.casting import read_json
from takefive.script import dump

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generation"))
import h3
import opening_frames
import episodes


class Limits(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.value = allowance.Allowance(self.root,60,1)
        self.value.load()
        token = allowance.ACTIVE.set(self.value)
        self.addCleanup(allowance.ACTIVE.reset,token)

    def test_refuse_before_inference_and_resume(self):
        with self.assertRaisesRegex(ValueError,"gpu-minutes"),allowance.job("motion","s1",85):
            self.fail("This should never be submitted")
        with patch.object(allowance.time,"monotonic",side_effect=[1,37]):
            with allowance.job("motion","s1",45):
                pending = allowance.Allowance(self.root,60,1)
                pending.load()
                self.assertEqual(pending.elapsed(),45)
        self.assertEqual(self.value.elapsed(),36)
        with self.assertRaisesRegex(ValueError,"24 s"),pending.run("motion","s2",25):
            self.fail("The first job must count")
        resumed = allowance.Allowance(self.root,140,1)
        with resumed.run("motion","s2",25):
            pass
        self.assertEqual(len(resumed.rows),2)
        self.assertEqual({v["status"] for v in resumed.rows.values()},{"finished"})

    def test_interrupted_job_is_charged_once(self):
        with patch.object(allowance.time,"monotonic",side_effect=[2,63,64]):
            with self.assertRaisesRegex(ValueError,"allowance spent"),allowance.job("photo","a",4):
                allowance.checkpoint()
        with self.assertRaisesRegex(ValueError,"gpu-minutes"),allowance.job("motion","b",10):
            self.fail()
        row = read_json(self.value.path)
        self.assertEqual(row["seconds"],62.)
        self.assertEqual(next(iter(row["jobs"].values()))["status"],"stopped")

    def test_correction_limit_survives_reopen(self):
        allowance.retry("casting","a")
        allowance.retry("casting","a")
        with self.assertRaisesRegex(ValueError,"max-corrections"):
            allowance.retry("camera","b")
        self.assertEqual(read_json(self.value.path)["corrections"],["casting/a"])
        for n in [-1,0,float("nan"),float("inf")]:
            with self.assertRaises(ValueError):
                allowance.Allowance(self.root,n,1)

    def test_rejected_time_estimate_does_not_claim_a_correction(self):
        for key in ("a","b"):
            with self.assertRaisesRegex(allowance.LimitReached,"gpu-minutes"), \
                    allowance.job("motion",key,70,correction=("motion",key)):
                self.fail()
        with allowance.job("motion","b",10,correction=("motion","b")):
            record=read_json(self.value.path)
            self.assertEqual(record["corrections"],["motion/b"])
            self.assertEqual(next(iter(record["jobs"].values()))["status"],"reserved")
        self.assertEqual(len(self.value.rows),1)

    def test_cpu_script_and_json_layout_do_not_block_other_movies(self):
        args=SimpleNamespace(production_director=True)
        with patch.dict(os.environ,TAKEFIVE_DIRECTION_DEVICE="cpu",TAKEFIVE_VISION="auto"):
            self.assertFalse(episodes.planning_uses_gpu(args,0))
            self.assertTrue(episodes.planning_uses_gpu(args,1))
            args.floor_plan=Path("example.layout.JSON")
            self.assertFalse(episodes.planning_uses_gpu(args,0))
            args.floor_plan=Path("drawing.png")
            self.assertTrue(episodes.planning_uses_gpu(args,0))
            os.environ["TAKEFIVE_VISION"]="cpu"
            self.assertFalse(episodes.planning_uses_gpu(args,0))
            os.environ["TAKEFIVE_DIRECTION_DEVICE"]="auto"
            self.assertTrue(episodes.planning_uses_gpu(args,0))

    def test_cached_director_repair_works_with_no_new_corrections(self):
        from takefive import production_director as director
        schema=director.record(op=director.choice(["lift","lower"]))
        def answer(system,user,schema,seed,tokens,path):
            content='{"op":"lower"}' if "Correct the previous response" in user else '{"op":"drop"}'
            reply=dict(finish="stop",content=content,usage={})
            dump(path,reply)
            return reply
        with patch.object(director.local_direction,"installation",return_value=(Path(__file__),)*2), \
                director.Producer("local",root=self.root/"sessions") as producer, \
                patch.object(producer.local,"_infer",side_effect=answer) as calls:
            for attempt in range(2):
                self.assertEqual(producer.ask("movement","intent",{},schema),dict(op="lower"))
                self.assertEqual(calls.call_count,2)
                if not attempt:
                    self.assertEqual(self.value.retries,{"direction/movement"})
                    empty=allowance.Allowance(self.root/"separate",60,0)
                    empty.load()
                    self.addCleanup(allowance.ACTIVE.reset,allowance.ACTIVE.set(empty))
            self.assertEqual((empty.rows,empty.retries),({},set()))

    def test_queued_vision_job_can_finish_with_its_original_allowance(self):
        from contextlib import nullcontext
        from takefive.local_direction import LocalDirector
        resource=Path(__file__)
        model=LocalDirector(resource,resource,projector=resource,cpu=True)
        def queued_job(kind,key,estimate):
            self.assertEqual((kind,estimate),("vision",8))
            return nullcontext()
        with patch.object(allowance,"job",queued_job),patch.object(model,"_infer",return_value="ok"):
            self.assertEqual(model.ask("","",{},3,4,self.root/"review.json"),"ok")

    def test_cached_motion_retry_runs_no_engine_even_without_an_allowance(self):
        self.value.corrections=0
        key="shot001"
        plan={"runtime":{"python":"py","comfy_directory":"comfy"},
              "direction":{"shots":{key:{}}},"shots":{key:{"key":"test","guide_frames":23,"output":"1"}}}
        saved=self.root/"existing.mp4"
        with patch.object(h3,"read",return_value=h3.WEIGHTS),patch.dict(h3.NODES,clear=True), \
                patch.object(h3.RenderSession,"acquire") as acquire,patch.object(h3,"saved",return_value=saved) as get, \
                patch.object(h3,"cached_asset",return_value=None):
            def run():
                return h3.render_takes(self.root,plan,self.root,self.root,[key],correcting=True)
            self.assertEqual(run(),{key:saved})
            get.return_value=None
            with self.assertRaisesRegex(allowance.LimitReached,"motion/shot001"):
                run()
            acquire.assert_not_called()
        self.assertEqual((self.value.rows,self.value.retries),({},set()))

    def test_cached_opening_or_endpoint_uses_no_correction(self):
        self.value.corrections=0
        existing=self.root/"saved.png"
        existing.write_bytes(b"cached")
        shots={name:{"references":[]} for name in ("shot001","end_shot001")}
        dump(self.root/"opening-frames.json",dict(width=360,height=640,shots=shots))
        with patch.object(opening_frames,"HERE",self.root/"generation"), \
                patch.object(opening_frames,"private_engine") as engine, \
                patch.object(opening_frames,"graph_for",return_value=({},0)), \
                patch.object(opening_frames,"cached_asset",return_value=existing) as cached:
            opening_frames.render(self.root,self.root,replacements=shots)
            cached.return_value=None
            for name,label in (("shot001","photo/shot001"),("end_shot001","transfer/shot001")):
                image=self.root/"looks"/(name+".png")
                self.assertEqual(image.read_bytes(),b"cached")
                image.write_bytes(b"no longer matches")
                with self.assertRaisesRegex(allowance.LimitReached,label):
                    opening_frames.render(self.root,self.root,replacements={name:shots[name]})
            engine.assert_not_called()
        self.assertEqual((self.value.rows,self.value.retries),({},set()))
