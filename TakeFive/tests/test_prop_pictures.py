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
        notes = {s["id"]:dict(ending=s["action"],override=s.get("end_frame_note",""))
                 for s in plan["shots"]} if locked else {}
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
        self.assertIn("diamond engagement ring",images[after]["prompt"])
        self.assertEqual(images[before]["references"],[reference(prop,obj["start"])])
        self.assertEqual(images["shot001"]["references"],[before,"blocking_shot001"])
        self.assertEqual(images["end_shot001"]["references"],["blocking_end_shot001",after,"shot001"])
        self.assertIn("Image 3 supplies ONLY the setting",images["end_shot001"]["prompt"])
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
        self.assertNotEqual(name,photo("a",a,dict(pose,revision="earlier-release")))
        self.assertNotEqual(name,photo("a",dict(a,appearance="A blue mug"),pose))
        self.assertNotEqual(name,photo("a",dict(a,size_cm=[10,10,20]),pose))

    def test_two_item_insert_keeps_the_hand_on_the_carried_item(self):
        _,_,images,motion,_ = self.build("""Cast Sam (Ryan): A guest.
Prop key: A brass hotel key
Prop box: A green velvet ring case
Place box: nightstand.top right
INT. Suite
Camera: insert, locked overhead
Place key: nightstand.top left
Sam sets @key beside @box.
""")
        start = images["shot001"]["prompt"]
        self.assertIn("image 2 is held in one",start)
        self.assertIn("from the left edge",start)
        self.assertIn("image 3 is resting on the right",start)
        self.assertIn("diagonally down from one side",start)
        self.assertNotIn("overhead",start.lower())
        self.assertNotIn("overhead",images["end_shot001"]["prompt"].lower())
        self.assertNotIn("overhead",motion["shot001"]["prompt"].lower())
        self.assertEqual(images["shot001"]["references"][0],"blocking_shot001")
        self.assertEqual(images["shot001"]["references"][1:],images["end_shot001"]["references"][1:3])
        self.assertIn("image 2 is resting on the left",images["end_shot001"]["prompt"])
        move = motion["shot001"]
        self.assertEqual(move["cast"],[])
        self.assertIn("Exactly one hand at the left edge",move["prompt"])
        self.assertIn("Stationary background detail at the right",move["prompt"])
        self.assertEqual(move["end_frame"],71)

    def test_arrival_does_not_ask_h3_to_reintroduce_a_frontal_guest(self):
        _,stage,images,motion,_ = self.build("""Cast Rae (Kristin): A woman in teal.
Cast Dean (Ryan): A man in brown.
INT. Hotel lobby
Camera: wide, locked tripod
Dean walks up to the front desk. Rae waits behind the desk.
""")
        self.assertTrue(stage["shots"][0]["use_guide"])
        self.assertEqual(len(images["shot001"]["references"]),3)
        self.assertEqual(motion["shot001"]["cast"],[])
        self.assertTrue(motion["shot001"]["locked_camera"])
        self.assertIn("Rear view",motion["shot001"]["prompt"])

    def test_only_hero_props_block_the_camera_check(self):
        shot = dict(camera={"view":"insert"}, props={"key":"Desk"})
        sample = {"objects":{"key":[.5,.5,1],"bell":[1.2,.4,1]}}
        self.assertIsNone(framing_error(shot,[sample]))
        sample["objects"]["key"][0] = -.1
        self.assertIn("outside",framing_error(shot,[sample]))

    def test_review_separates_the_start_model_from_a_requested_change(self):
        from takefive.dailies import prop_details
        plan,_,_,_,_ = self.build("""Cast Mina (Kristin): A woman in teal.
Prop box: A closed velvet ring case
Place box: nightstand.top left
INT. Bedroom
Camera: insert
Mina opens @box.
""")
        with tempfile.TemporaryDirectory() as temp:
            html = prop_details(Path(temp),plan["state"],plan["shots"][0],[],[])
        self.assertIn("Asset box: ring_box",html)
        self.assertIn("Place box: nightstand.top left",html)
        self.assertIn("State box: open_ring_box",html)
        self.assertNotIn("Asset box: open_ring_box",html)

    def test_review_checks_both_endpoints_even_with_one_photo_for_a_pickup(self):
        from takefive.review import prop_cuts
        from takefive.finishing import checksum
        plan,_,_,_,_ = self.build("""Cast Mina (Kristin): A woman in teal.
Prop key: A brass hotel key
INT. Lobby
Camera: insert
Mina picks up @key.
""")
        state = plan["state"]
        key = photo("key",state["props"]["key"],plan["shots"][0]["objects"]["key"]["start"])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"looks").mkdir()
            def still(name):
                path = root/"looks"/(name+".png")
                path.write_bytes(name.encode())
                return checksum(path)
            refs = state["references"] = {key:still(key)}
            photos = {n:dict(sha256=still(n),references=refs) for n in ("shot001","end_shot001")}
            dump(root/"opening-takes.json",photos)
            dump(root/"opening-frames.json",dict(shots=dict.fromkeys(photos,{})))
            args = root,plan,dict(starts=[48],lengths=[72]),state,"key"
            first,last = prop_cuts(*args)["cuts"]
            self.assertEqual((first["frame"],first["holder"],first["phase"]),(48,"Lobby","start"))
            self.assertEqual((last["frame"],last["holder"],last["phase"]),(119,"Mina","end"))
            photos["end_shot001"]["references"] = {"shot001":photos["shot001"]["sha256"]}
            dump(root/"opening-takes.json",photos)
            self.assertEqual(prop_cuts(*args)["cuts"],[first,last])
            photos["end_shot001"]["references"][key] = "wrong"
            dump(root/"opening-takes.json",photos)
            with self.assertRaisesRegex(ValueError,"matching ending reference"):
                prop_cuts(*args)
            photos["end_shot001"]["references"] = refs
            dump(root/"opening-takes.json",photos)
            (root/"looks"/"end_shot001.png").write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError,"changed reference"):
                prop_cuts(*args)
            del photos["end_shot001"]
            dump(root/"opening-takes.json",photos)
            with self.assertRaisesRegex(ValueError,"matching ending reference"):
                prop_cuts(*args)

    def test_written_ending_can_change_state_without_losing_the_final_reference(self):
        _,_,images,_,_ = self.build("""Cast Dean (Ryan): A man in brown.
Prop promise: A dark green velvet ring case
INT. Suite
Camera: insert
End frame: The diamond catches the light.
Dean opens @promise.
""")
        end = images["end_shot001"]
        self.assertIn("The diamond catches the light.",end["prompt"])
        self.assertEqual(end["references"][:2],["shot001","blocking_end_shot001"])
        self.assertIn("open_ring_box",end["references"][2])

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
