from copy import deepcopy
import unittest

from takefive import stage_edits as edits, floorplan, workshop
from takefive.script import ROOT


class StageEditTests(unittest.TestCase):
    def test_new_grip_and_scale_are_physical(self):
        asset = dict(form="can",color="red")
        model = workshop.blueprint(asset)
        old = deepcopy(model)
        edits.prop(model,asset,"Can",dict(prop_scale={"Can":1.5},grip={"Can":[.02,0,0]}))
        self.assertAlmostEqual(model["size"][2],old["size"][2]*1.5)
        self.assertEqual(model["anchors"]["grip"],[.02,0,0])
        self.assertNotEqual(old["revision"],model["revision"])
        with self.assertRaisesRegex(ValueError,"target"):
            edits.prop(model,asset,"Can",dict(target_point={"Can":[.02,-1.,0]}))

    def test_fixture_moves_once_and_matches_rebuilt_drawing(self):
        plan=floorplan.read_sketch(ROOT/"examples/pump-four/store.layout.json")
        room=floorplan.realize(plan)
        edits.shift(room,"feature 2",[.13,0,0])
        f=room["fixtures"]["feature 2"]
        projected=floorplan.realize(room["sketch"])["fixtures"]["feature 2"]
        for actual,expected in zip(projected["xy"],f["xy"]):
            self.assertAlmostEqual(actual,expected,delta=.009)
        with self.assertRaisesRegex(ValueError,"wall"):
            edits.shift(room,"feature 2",[10,0,0])
        with self.assertRaisesRegex(ValueError,"entrances"):
            edits.shift(room,"feature 1",[0,.2,0])

    def test_framing_keeps_performance_independent(self):
        shot=dict(props=["Can"],lines=[],direction={},costumes={"A":"Rust","B":"Blue"})
        interval=dict(actor="A",metres=0,op="touch",contact=.57)
        prior=deepcopy(interval)
        edits.reframe(shot,interval,"overhead",["A","B"])
        self.assertEqual(shot["direction"]["framing"],"high-angle")
        self.assertNotIn("overhead",edits.VIEWS)
        self.assertIn("high-angle",edits.VIEWS)
        self.assertEqual((shot["visible"],shot["camera"]),([],"insert"))
        self.assertEqual(prior,interval)
        shot["lines"]=["hi"]
        with self.assertRaisesRegex(ValueError,"visible speaker"):
            edits.reframe(shot,interval,"pair",["A","B"])
        edits.reframe(shot,interval,"shoulder",["A","B"])
        self.assertEqual((shot["partner"],shot["foreground"]),("B","Blue"))
        edits.reframe(shot,interval,"medium",["A","B"])
        self.assertNotIn("partner",shot)
        self.assertEqual(prior,interval)

    def test_validation_before_work(self):
        for key,value in (("camera_view","any"),("prop_scale","nan"),("waypoint","1,2,3"),
                          ("grip","0,inf,0"),("gesture","jump"),("camera_move","slide")):
            with self.subTest(key=key),self.assertRaises(ValueError):
                edits.setting(key,value)
        self.assertEqual(edits.setting("waypoint","1.2,0"),[1.2,0])
        self.assertEqual(edits.setting("camera_move","track"),"track")
