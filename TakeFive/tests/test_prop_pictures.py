from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"generation"))
from story_pictures import episode_recipes, match_blocking
from steering.episode import stage_plan
from steering.rooms import framing_error
from takefive.casting import cast
from takefive.prop_photos import photo, reference
from takefive.prop_tracks import endpoints, stage_objects
from takefive.screenplay import screenplay
from takefive.script import dump


class PropPictures(unittest.TestCase):
    def build(self, story):
        plan = screenplay(story)
        locked = {s["id"] for s in plan["shots"] if s.get("end_frame_note")}
        cast(plan,ROOT,{}, {})
        stage_objects(plan)
        notes = {}
        endpoints(plan,notes,locked)
        length = len(plan["shots"])
        clock = dict(starts=[i*72 for i in range(length)],lengths=[72]*length,frames=length*72)
        stage = stage_plan(plan,clock,[])
        photos,motion,assets = episode_recipes(plan,clock,[],41,"test",preview=True)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"blocking").mkdir()
            dump(root/"blocking"/"guides.json",dict(shots={s["id"]:dict(picture=s["id"]+".mp4") for s in plan["shots"]}))
            with patch("story_pictures.subprocess.run"):
                match_blocking(root,stage,photos,notes,motion)
        return plan,stage,photos["shots"],motion["shots"],assets

    def test_start_and_end_use_the_correct_version_of_one_physical_prop(self):
        plan,stage,images,motion,assets = self.build("""Cast Dean (Ryan): A man in brown.
Prop promise: A small closed green ring box
INT. Bedroom
Camera: insert
Dean opens @promise.

Camera: insert
The @promise rests on the nightstand.
""")
        obj = plan["shots"][0]["objects"]["promise"]
        prop = plan["state"]["props"]["promise"]
        before,after = [photo("promise",prop,obj[phase]) for phase in ("start","end")]
        self.assertNotEqual(before,after)
        self.assertIn(before,assets)
        self.assertIn(after,assets)
        self.assertIn("ring_box",before)
        self.assertIn("open_ring_box",after)
        self.assertNotIn("closed",images[after]["prompt"])
        self.assertEqual(images[before]["references"],[reference(prop,obj["start"])])
        self.assertEqual(images["shot001"]["references"],[before,"blocking_shot001"])
        self.assertEqual(images["end_shot001"]["references"],["blocking_end_shot001",after])
        self.assertEqual(images["shot002"]["references"],[after,"blocking_shot002"])
        self.assertEqual(motion["shot001"]["end_frame"],71)
        self.assertEqual(motion["shot002"]["cast"],[after])
        self.assertTrue(stage["shots"][0]["use_guide"])
        self.assertEqual(stage["shots"][0]["hands"],["Dean"])

    def test_appearance_size_and_asset_identity_control_reference_reuse(self):
        plan,_,_,_,_ = self.build("""Prop a: A mug
Prop b: A mug
INT. Kitchen
Camera: insert
The @a sits near @b.
""")
        a,b = plan["state"]["props"].values()
        pose = a["physical"]
        self.assertEqual(reference(a,pose),reference(b,b["physical"]))
        name = photo("a",a,pose)
        self.assertNotEqual(name,photo("b",b,b["physical"]))
        self.assertEqual(name,photo("a",a,dict(pose,hand="L",holder="Dean")))
        self.assertNotEqual(name,photo("a",dict(a,appearance="A blue mug"),pose))
        self.assertNotEqual(name,photo("a",dict(a,size_cm=[10,10,20]),pose))

    def test_only_hero_props_block_the_camera_check(self):
        shot = dict(camera={"view":"insert"}, props={"key":"Desk"})
        sample = {"objects":{"key":[.5,.5,1],"bell":[1.2,.4,1]}}
        self.assertIsNone(framing_error(shot,[sample]))
        sample["objects"]["key"][0] = -.1
        self.assertIn("outside",framing_error(shot,[sample]))

    def test_written_free_ending_wins_over_automatic_contact(self):
        _,_,images,motion,_ = self.build("""Cast Dean (Ryan): A man in brown.
Prop room_key: A brass hotel key
INT. Hotel lobby
Camera: insert
End frame: free
Dean picks up @room_key.
""")
        self.assertNotIn("end_shot001",images)
        self.assertNotIn("end_frame",motion["shot001"])
