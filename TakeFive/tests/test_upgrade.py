"""Acceptance checks for editorial changes crossing pipeline boundaries."""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"generation"))
import episodes
from realistic import content_graph
from takefive.screenplay import screenplay
from takefive.scene_director import direct
from takefive.script import dump
from takefive.reuse import guide_compatible


SCENE = """Cast Al (Ryan): Shaved head
Cast Bo (Kristin): Copper hair
Cast Cy (Ryan): Grey hair
INT. Home
Cy walks inside.

INT. Club
Al: Where is he?

[beat:reply]
Bo: Ask his wife.

Al: She is dead.

Bo: Are you sure?
"""


class UpgradeTests(unittest.TestCase):
    def test_anchor_errors(self):
        for bad in ("[beat:reply]","[beat:shot003]","[beat:../x]"):
            with self.assertRaises(ValueError):
                screenplay(SCENE+"\n"+bad+"\nAl: Wait.")
        with self.assertRaises(ValueError):
            screenplay(SCENE+"\n[beat:unfinished]")

    def test_insert_preserves_partner_and_distant_decisions(self):
        args = SimpleNamespace(reuse_direction=None,director_model=None,cast=[],voice=[],seed=21,
                               library=ROOT,sample="reply",recording=["reply-l1=actor.wav"])
        first,_ = episodes.compile_script(SCENE,args,None)
        direct(first,args)
        self.assertEqual(first["shots"][1]["coverage"],"shoulder")
        self.assertEqual(first["shots"][1]["partner"],"Bo")
        first["scene_direction"]["decisions"]["shot005"]["reason"] = "Preserve my chosen read."
        with tempfile.TemporaryDirectory() as directory:
            args.reuse_direction = Path(directory)/"director.json"
            dump(args.reuse_direction,first)
            args.reuse_unchanged = True
            second,_ = episodes.compile_script(SCENE.replace("INT. Club","INT. Club\nCamera: insert\nA bell.\n"),args,None)
            direct(second,args)
            episodes.bind_shots(second,args)
            self.assertEqual(args.sample,"shot004")
            self.assertEqual(args.recording,["shot004-l1=actor.wav"])
            self.assertEqual(second["scene_direction"]["decisions"]["shot006"]["reason"],"Preserve my chosen read.")
            self.assertEqual([s["beat_id"] for s in first["shots"][1:]],[s["beat_id"] for s in second["shots"][2:]])

    def test_cache_uses_input_content_and_port(self):
        def key(name,a,b):
            return content_graph({"1":{"class_type":"LoadImage","inputs":{"image":name}},
                                  "2":{"class_type":"LoadAudio","inputs":{"audio":"wav"}},
                                  "3":{"class_type":"SaveVideo","inputs":{"filename_prefix":name}}},
                                 {name:a,"wav":b})
        self.assertEqual(key("a","1","2"),key("b","1","2"))
        self.assertNotEqual(key("a","1","2"),key("a","2","1"))
        self.assertNotEqual(key("a","1","2"),key("b","1","3"))

    def test_guide_scopes_and_line_labels(self):
        stage = dict(sets={"Home":1},cast={"Al":1},props={"key":1})
        shot = dict(id="shot001",set="Home",actors={"Al":1},props={"key":1},dialogue=[dict(id="shot001-l1",text="Hi")])
        moved = dict(shot,id="shot002",dialogue=[dict(id="shot002-l1",text="Hi")])
        new = deepcopy(stage)
        new["cast"]["Bo"] = 3
        self.assertTrue(guide_compatible(stage,new,shot,moved))
        new["props"]["key"] = 2
        self.assertFalse(guide_compatible(stage,new,shot,moved))
