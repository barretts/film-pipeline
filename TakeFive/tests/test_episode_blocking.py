"""The author, the Blender draft and the H3 guide share the performance clock."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"generation"))
from steering import episode
from story_pictures import episode_recipes, match_blocking
from takefive.casting import cast
from takefive.screenplay import screenplay
from takefive.story_audio import RATE, FRAME, write_performances
from takefive.script import dump


SCRIPT = """Title: Night desk
Cast Nora (Kristin): Pale skin, copper bob
Wardrobe Nora: Green blouse
Cast Leon (Ryan): Deep brown skin, shaved head
Prop key: Brass key with a scarlet fob
Holder key: Nora
INT. Lobby
Camera: medium, tracking shot
Nora walks from the door to the desk.
Nora (beat): Wait.

Camera: close, locked camera
Leon nods.
Leon: For whom?

Camera: close
Nora lifts the key.
Nora (bridge): Your wife.

Camera: insert
The key swings in the door lock.
"""


class EpisodeBlockingTests(unittest.TestCase):
    def test_saved_direction_leaves_endings_to_current_script(self):
        import episodes
        shot = dict(id="shot001",camera="wide",place="Lobby",visible=["Eli"])
        old = dict(shot,direction=dict(lens="35",ending="Smile",override="Track forward"))
        with patch.object(episodes,"read_json",return_value={"shots":[old]}):
            notes = episodes.saved_direction({"shots":[shot]},Path("director.json"))
            self.assertEqual(notes,{"shot001":{"lens":"35","ending":"Smile"}})
            with self.assertRaises(ValueError):
                episodes.saved_direction({"shots":[dict(shot,camera="close")]},Path("director.json"))

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.plan = screenplay(SCRIPT)
        cast(self.plan,ROOT,{}, {})

    def test_reception_angles_use_their_own_blender_layout(self):
        story = (ROOT/"examples/spare-key/01-front-desk.txt").read_text(encoding="utf8")
        self.plan = screenplay(story)
        cast(self.plan,ROOT,{}, {})
        stage = self.direct()
        photos,motion,_ = episode_recipes(self.plan,self.timing,self.events,4101,"film")
        manifest = {x["id"]:{"picture":x["id"]+".mp4"} for x in stage["shots"]}
        (self.folder/"blocking").mkdir(exist_ok=True)
        dump(self.folder/"blocking"/"guides.json",{"shots":manifest})
        with patch("story_pictures.subprocess.run") as extract:
            match_blocking(self.folder,stage,photos)
        shots = photos["shots"]
        self.assertEqual(extract.call_count,4)
        self.assertEqual(shots["shot002"],shots["shot005"])
        self.assertEqual(shots["shot004"],shots["shot007"])
        self.assertNotEqual(shots["shot002"]["references"][0],shots["shot004"]["references"][0])
        self.assertEqual(shots["shot006"]["references"],["prop_key","blocking_shot006"])
        self.assertIn("emerald",shots["shot006"]["prompt"])
        self.assertIn("Black",shots["shot006"]["prompt"])
        self.assertNotIn("chandelier",motion["shots"]["shot006"]["prompt"])
        self.assertNotEqual(motion["shots"]["shot002"]["prompt"],motion["shots"]["shot005"]["prompt"])
        stills,motion,_ = episode_recipes(self.plan,self.timing,self.events,4101,"film")
        notes = {s["id"]:{"ending":s["action"]} for s in self.plan["shots"]}
        with patch("story_pictures.subprocess.run"):
            match_blocking(self.folder,stage,stills,notes,motion)
        self.assertEqual(stills["shots"]["shot003"]["references"],["end_shot002","blocking_shot003"])
        self.assertEqual(stills["shots"]["end_shot006"]["references"],
                         ["blocking_end_shot006","prop_key"])

    def test_camera_bookends_use_last_edit_frame_and_the_generated_opening(self):
        stage = self.direct()
        notes = {s["id"]:{"ending":"Stay in the room."} for s in stage["shots"]}
        first,second = list(notes)[:2]
        notes[first]["override"] = "Both actors stand still at the counter."
        notes[second]["override"] = "Retain image 1. Match image 2 for framing."
        stills,motion,_ = episode_recipes(self.plan,self.timing,self.events,42,"film")
        (self.folder/"blocking").mkdir(exist_ok=True)
        dump(self.folder/"blocking"/"guides.json",
             {"shots":{k:{"picture":k+".mp4"} for k in notes}})
        with patch("story_pictures.subprocess.run") as extract:
            match_blocking(self.folder,stage,stills,notes,motion)
        self.assertEqual(extract.call_count,2*len(notes))
        final = stills["shots"]["end_"+first]["prompt"]
        self.assertIn("image 1",final)
        self.assertIn("Image 2",final)
        self.assertIn(notes[first]["override"],final)
        self.assertNotIn("Stay in the room.",final)
        self.assertEqual(stills["shots"]["end_"+second]["prompt"],notes[second]["override"])
        for i,s in enumerate(stage["shots"]):
            name = s["id"]
            last = s["frames"]-1
            self.assertEqual(motion["shots"][name]["end_frame"],last)
            self.assertIn(f"select=eq(n\\,{last})",extract.call_args_list[2*i+1].args[0])
            self.assertEqual(stills["shots"]["end_"+name]["references"],[name,"blocking_end_"+name])

    def test_incidental_insert_omits_wide_room_and_unrelated_cast(self):
        self.plan = screenplay("""Cast John (Ryan): Brown hair
Location Office: Two passengers at the desk.
INT. Office
Camera: insert, close detail on the wall clock
A round black station clock hangs on the plaster wall.
Hold: 1.5
End frame: free
""")
        cast(self.plan,ROOT,{}, {})
        stage = self.direct()
        notes = {"shot001":{"override":"free"}}
        stills,motion,_ = episode_recipes(self.plan,self.timing,self.events,42,"film")
        (self.folder/"blocking").mkdir()
        dump(self.folder/"blocking"/"guides.json",{"shots":{}})
        with patch("story_pictures.subprocess.run") as extract:
            match_blocking(self.folder,stage,stills,notes,motion)
            extract.assert_not_called()
        self.assertEqual(stills["shots"]["shot001"]["references"],[])
        for item in (stills,motion):
            prompt = item["shots"]["shot001"]["prompt"]
            self.assertIn("station clock",prompt)
            self.assertNotRegex(prompt,"passengers|blinking|hair")

    def test_matching_insert_reuses_opening_at_the_edit_end_before_h3_padding(self):
        with self.assertRaisesRegex(ValueError,"object insert"):
            screenplay("Cast May (Kristin): Black hair\nINT. Cafe\nMay: Hello.\nEnd frame: same")
        self.plan = screenplay(SCRIPT+"End frame: same\n")
        cast(self.plan,ROOT,{}, {})
        stage = self.direct()
        notes = {s["id"]:{"ending":"Stay."} for s in stage["shots"]}
        notes["shot004"]["override"] = "same"
        stills,motion,_ = episode_recipes(self.plan,self.timing,self.events,42,"film")
        (self.folder/"blocking").mkdir(exist_ok=True)
        dump(self.folder/"blocking"/"guides.json",{"shots":{k:{"picture":k+".mp4"} for k in notes}})
        with patch("story_pictures.subprocess.run"):
            match_blocking(self.folder,stage,stills,notes,motion)
        held = motion["shots"]["shot004"]
        self.assertTrue(held["hold_opening"])
        self.assertEqual(held["photo_frames"],[0,self.timing["lengths"][-1]-1])
        self.assertNotIn("end_shot004",stills["shots"])
        self.assertNotIn("end_frame",held)

    def test_long_stationary_insert_keeps_its_intermediate_anchors_with_blender(self):
        import h3
        from episode_guides import episode_guides
        from takefive.finishing import checksum
        from takefive.production import ffmpeg
        text = SCRIPT.replace("The key swings in the door lock.","The key rests on the counter.")
        text = text.replace("Camera: insert","Camera: insert, locked overhead")
        self.plan = screenplay(text+"Hold: 4.8\nEnd frame: same\n")
        cast(self.plan,ROOT,{}, {})
        self.direct()
        _,motion,_ = episode_recipes(self.plan,self.timing,self.events,42,"film",preview=True)
        shot = motion["shots"]["shot004"]
        frames = self.timing["lengths"][-1]
        self.assertEqual(frames,115)
        expected = [0,23,46,68,91,114]
        self.assertEqual(shot["photo_frames"],expected)
        guide = self.folder/"still.mp4"
        ffmpeg("-f","lavfi","-i","color=blue:s=108x192:r=24","-frames:v",str(frames),"-c:v","libx264",guide)
        episode_guides(self.folder,motion,self.timing,{"shot004":guide},{"shot004":checksum(guide)})
        self.assertEqual(shot["photo_frames"],expected)
        self.assertEqual(shot["guide"]["frames"],124)
        graph,_ = h3.graph_for(motion,"shot004",shot,124,{})
        anchors = [n["inputs"]["frame_idx"] for n in graph.values() if n["class_type"]=="MiniMaxH3AddGuide"]
        self.assertEqual(anchors,expected)
        self.assertIn("untouched",shot["prompt"])
        self.assertNotIn("photographed cast",shot["prompt"])

    def test_free_ending_keeps_opening_without_forcing_final_pose(self):
        stage = self.direct()
        notes = {s["id"]:{"ending":"Stay."} for s in stage["shots"]}
        first,second = list(notes)[:2]
        notes[first]["override"] = "Free"
        stills,motion,_ = episode_recipes(self.plan,self.timing,self.events,42,"film")
        (self.folder/"blocking").mkdir(exist_ok=True)
        dump(self.folder/"blocking"/"guides.json",
             {"shots":{k:{"picture":k+".mp4"} for k in notes}})
        with patch("story_pictures.subprocess.run"):
            match_blocking(self.folder,stage,stills,notes,motion)
        self.assertIn(first,stills["shots"])
        self.assertNotIn("end_"+first,stills["shots"])
        self.assertNotIn("end_frame",motion["shots"][first])
        self.assertIn("end_frame",motion["shots"][second])
        self.assertNotIn("end_"+first,stills["shots"][second]["references"])

    def direct(self, edits=None):
        if edits:
            episode.apply_cuts(self.plan,edits)
        with patch("takefive.story_audio.speech",return_value=(None,np.sin(.1*np.arange(RATE)),[])):
            self.timing,self.events = write_performances(self.plan["shots"],self.folder,self.folder/"voices",41)
        stage = episode.stage_plan(self.plan,self.timing,self.events)
        return episode.revise(stage,edits)

    def test_solo_gaze_selects_the_matching_blender_side_and_photo(self):
        for direction,sign in (("left",1),("right",-1)):
            with self.subTest(direction=direction):
                self.plan = screenplay(
                    "Cast Nora (Kristin): Copper bob\nINT. Bakery\n"
                    "View Nora: Wall only. A blue window.\n"
                    f"Camera: close, locked tripod, gaze {direction}\nNora: Why?")
                cast(self.plan,ROOT,{}, {})
                stage = self.direct()
                camera = stage["shots"][0]["camera"]
                self.assertGreater(camera["side"]*sign,0)
                self.assertEqual(camera["move"],"still")
                photos,_,_ = episode_recipes(self.plan,self.timing,self.events,4101,"film")
                self.assertIn(f"looking slightly {direction} of lens",photos["shots"]["shot001"]["prompt"])

    def test_track_static_reverse_prop_cutaway_and_bridge(self):
        stage = self.direct()
        self.assertEqual([s["frames"] for s in stage["shots"]],self.timing["lengths"])
        a,b,c,d = stage["shots"]
        self.assertEqual([s["use_guide"] for s in stage["shots"]],[True,False,False,False])
        self.assertEqual((a["camera"]["move"],a["actors"]["Nora"]["action"]),("track","walk"))
        self.assertEqual(a["dialogue"][0]["start_sample"],int(.78*RATE))
        self.assertLess(a["camera"]["side"]*b["camera"]["side"],0)
        self.assertEqual(c["actors"]["Nora"]["from"],"carry")
        self.assertEqual(c["props"],{"key":"Nora"})
        self.assertIn("raise_hand",[p["pose"] for p in c["actors"]["Nora"]["poses"]])
        line, = c["dialogue"]
        self.assertGreater(line["samples"]+line["start_sample"],c["frames"]*FRAME)
        self.assertEqual((d["actors"],d["dialogue"],d["placement"],d["camera"]["focus"]),({},[],"lock","door"))
        self.assertEqual(stage["props"]["key"]["shade"],"B92432")

    def test_camera_can_place_the_key_in_the_door_without_confusing_tripod_lock(self):
        cut = self.plan["shots"][-1]
        cut.update(action="The red fob on the key trembles in the walnut door.",lens="fixed on the brass lock")
        door = self.direct()["shots"][-1]
        self.assertEqual((door["placement"],door["camera"]["focus"]),("lock","door"))
        for lens in ("locked tripod, overhead","camera lock"):
            cut.update(action="The key rests on the table.",lens=lens)
            self.assertEqual(self.direct()["shots"][-1]["placement"],"table")

    def test_handoff_uses_the_wrist_facing_each_reverse_camera(self):
        self.plan["shots"][1].update(props={"key":"Leon"},action="Leon holds the key.")
        stage = self.direct()
        _,left,right,_ = stage["shots"]
        self.assertEqual(left["actors"]["Leon"]["prop_hand"],"L")
        self.assertEqual(right["actors"]["Nora"]["prop_hand"],"R")
        self.assertGreater(left["camera"]["side"],0)
        self.assertLess(right["camera"]["side"],0)
        self.assertLess(abs(left["camera"]["side"]),.25)
        self.assertLess(abs(right["camera"]["side"]),.25)
        edits = deepcopy(stage)
        edits["shots"][1]["actors"]["Leon"]["prop_hand"] = "X"
        with self.assertRaisesRegex(ValueError,"prop_hand"):
            episode.revise(stage,edits)

    def test_directed_movement_uses_the_written_action_and_the_recording_together(self):
        self.plan["shots"][0].update(action="Nora says.",stage_direction="Nora walks toward the desk.")
        stage = self.direct()
        guided = {s["id"] for s in stage["shots"] if s["use_guide"]}
        _,motion,_ = episode_recipes(self.plan,self.timing,self.events,41,"cinema",
                                     dialogue_model="fl2va",guided=guided)
        a,b,c,d = motion["shots"].values()
        self.assertEqual(a["model"],"ref2va")
        self.assertIn("Nora walks toward the desk.",a["prompt"])
        self.assertIn("<Video 1>",a["prompt"])
        self.assertIn("[0.78-1.78]",a["prompt"])
        self.assertTrue(b["locked_camera"])
        self.assertEqual(c["model"],"fl2va")
        self.assertNotIn("Your wife.",d["prompt"])

    def test_recut_retimes_auto_poses_but_keeps_the_other_cuts_and_speech(self):
        before = self.direct()
        old_events = self.events
        edits = deepcopy(before)
        edits["shots"][1]["frames"] = 51
        edits["shots"][1]["dialogue"][0]["text"] = "Incorrect"
        after = self.direct(edits)
        a,b,c,d = after["shots"]
        self.assertEqual((a,c,d),tuple(before["shots"][i] for i in (0,2,3)))
        self.assertEqual(b["frames"],51)
        self.assertEqual(b["actors"]["Leon"]["end_frame"],50)
        self.assertEqual(b["actors"]["Leon"]["poses"][0]["frame"],25)
        self.assertEqual(b["dialogue"][0]["text"],"For whom?")
        self.assertFalse(b["use_guide"])
        delta = before["shots"][1]["frames"]-51
        self.assertEqual(self.events[2]["at_sample"],old_events[2]["at_sample"]-delta*FRAME)

    def test_recut_rejects_clipped_dialogue_and_wrong_cast(self):
        edits = self.direct()
        edits["shots"][0]["frames"] = 18
        with self.assertRaisesRegex(ValueError,"needs at least"):
            self.direct(edits)
        edits["shots"][0]["actors"].clear()
        with self.assertRaisesRegex(ValueError,"change cast"):
            self.direct(edits)

    def test_changing_one_pose_steers_one_more_shot(self):
        edits = self.direct()
        edits["shots"][1]["actors"]["Leon"]["poses"][0]["frame"] = 29
        self.assertEqual([s["use_guide"] for s in self.direct(edits)["shots"]],[True,True,False,False])

    def test_changed_blender_pixels_select_only_the_edited_and_moving_cuts(self):
        stage = self.direct()
        def take(name):
            folder = self.folder/name
            folder.mkdir()
            index = {"shots":{s["id"]:{"picture":s["id"]+".mp4",
                        "picture_sha256":name if s["id"]=="shot002" else s["id"]} for s in stage["shots"]}}
            dump(folder/"guides.json",index)
            sample = {"objects":{"key":[.5,.5,1]},"people":{}}
            dump(folder/"timeline.json",{s["id"]:{"projection":[sample]*3} for s in stage["shots"]})
            return folder,{"settings":{"frames":self.timing["frames"]},"media":{},"warnings":[]}
        with patch("steering.film.build",side_effect=[take("generated"),take("edited")]):
            guides = episode.render(self.folder,stage,self.folder/"changed.blend")
        self.assertEqual(list(guides),["shot001","shot002"])

    def test_moves_respect_the_camera_instruction(self):
        for text,expected in [("slow push in","push"),("dolly to the right","right"),
                              ("slow movement to the left","left"),("pull back","pull"),
                              ("no camera movement","still")]:
            self.assertEqual(episode.camera_move(text,False),expected)
        self.assertEqual(episode.camera_move("fixed camera",True),"still")


if __name__=="__main__":
    unittest.main()
