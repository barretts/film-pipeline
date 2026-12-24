"""The strict camera path uses the projected set and keeps its guide on retries."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"generation"))

import episodes
from make_film import retry_shot
from story_pictures import camera_layout, follow_camera, match_blocking
from takefive.screenplay import screenplay


def options(**kw):
    return SimpleNamespace(sample=None,follow_blender=True,**kw)


def pose(x,dx,yaw=15):
    return dict(face=[x,.65,2],look=[x+dx,.65,2],yaw_deg=yaw)


class BlenderCameraTests(unittest.TestCase):
    def setUp(self):
        self.plan = screenplay((ROOT/"tests"/"bakery-camera.txt").read_text(encoding="utf8"))
        self.shots = self.plan["shots"]

    def test_strict_overrides_script_off_and_respects_kept_shots(self):
        self.shots[1]["production"] = {"guide":"off","retake":"123"}
        args = options(keep=["answer"])
        episodes.bind_shots(self.plan,args)
        self.assertTrue(self.plan["follow_blender"])
        self.assertEqual(args.guide,["shot001=blender","shot002=blender"])
        self.assertEqual(args.retake,["shot002=123"])
        self.assertEqual(args.keep,["shot003"])

    def test_conflicting_explicit_guide_fails_before_render(self):
        for source in ("off","different.mp4"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError,"conflicts"):
                episodes.bind_shots(self.plan,options(guide=["deposit="+source]))

    def test_normal_route_keeps_existing_guide_choices(self):
        args = options(guide=["answer=off"])
        args.follow_blender = False
        episodes.bind_shots(self.plan,args)
        self.assertEqual(args.guide,["shot003=off"])
        self.assertNotIn("follow_blender",self.plan)

    def test_drop_file_header_applies_to_the_whole_episode(self):
        from takefive.screenplay import casting_notes, prose_input
        text = "Follow Blender: yes\nPortraits: all\nCast Sam (Ryan): Tall\nINT. Room\nSam: Hello.\n\nSam turns."
        body,_,views = casting_notes(text)
        self.assertEqual(views,["all"])
        self.assertIsNone(prose_input(body,None))
        plan = screenplay(body)
        args = options()
        args.follow_blender = False
        episodes.bind_shots(plan,args)
        self.assertEqual(args.guide,["shot001=blender","shot002=blender"])
        self.assertNotIn("follow_blender",plan["state"])
        for invalid in (body+"\nFollow Blender: yes",body+"\nMotion guide: Off"):
            with self.assertRaisesRegex(ValueError,"Follow Blender"):
                screenplay(invalid)

    def test_reverse_wall_and_foreground_come_from_camera(self):
        shot = self.shots[1]
        opening = dict(people={"Mara":pose(.41,-.08),"Cal":pose(-.8,.2)},
                       walls={"Window":[0,1,.3,.94]})
        prompt,wall = camera_layout(shot,[opening],["Mara in yellow"])
        self.assertIn("window",wall)
        self.assertIn("left foreground",prompt)
        self.assertIn("screen left",prompt)
        # Re-block the very same role on the other side. Its old View says window.
        opening.update(people={"Mara":pose(.59,.08),"Cal":pose(1.2,-.4)},
                       walls={"Reverse shelving":[0,.7,.3,.94]})
        prompt,wall = camera_layout(shot,[opening],["Mara in yellow"])
        self.assertIn("bowls",wall)
        self.assertNotIn("window",prompt)
        self.assertIn("right foreground",prompt)
        self.assertIn("screen right",prompt)

    def test_guide_is_first_picture_without_another_room(self):
        shot = dict(id="shot001",set="Bakery",camera=dict(view="medium",focus="Mara"),
                    actors={"Mara":{}},props={},dialogue=[{}])
        stage = dict(shots=[shot],sets={"Bakery":{"kit":"kitchen"}})
        recipe = dict(projected_layout=True,references=["set_bakery","face_mara"],prompt="Frame it")
        manifest = dict(shots={"shot001":dict(picture="guide.mp4")})
        with patch("story_pictures.json.loads",return_value=manifest), patch.object(Path,"read_text",return_value=""), \
                patch("story_pictures.subprocess.run"), patch("story_pictures.binary",return_value="ffmpeg"):
            match_blocking(ROOT,stage,{"shots":{"shot001":recipe}})
        self.assertEqual(recipe,dict(references=["blocking_shot001","face_mara"],prompt="Frame it"))

    def test_retry_retains_guide_and_still_camera_without_freezing_the_performer(self):
        shot = {"camera":{"move":"still","coverage":"shoulder"}}
        take = dict(prompt="first",speech_retry="second",guide={"source":"guide"},model="ref2va")
        follow_camera(shot,[{"camera":[0]}]*3,take)
        retry_shot(take,{"dialogue":{"speech_warning":"check"}},42,"shot001")
        self.assertTrue(take["locked_camera"])
        self.assertIn("second",take["prompt"])
        self.assertIn("foreground shoulder",take["prompt"])
        self.assertIn("Locked tripod",take["prompt"])
        self.assertEqual(take["guide"]["source"],"guide")

    def test_hand_edited_guides_do_not_inherit_automatic_holds_from_a_different_motion(self):
        prior=dict(guide=dict(source="original"),photo_frames=[0,14])
        take=dict(guide=dict(source="revised"))
        self.assertFalse(episodes.same_anchored_guide(prior,take))
        self.assertFalse(episodes.same_anchored_guide({},take))
        self.assertFalse(episodes.same_anchored_guide(dict(take,photo_frames=[0]),take))
        self.assertTrue(episodes.same_anchored_guide(prior,dict(guide=dict(source="original"))))

    def test_moving_camera_is_never_called_a_tripod(self):
        for move,positions in [("track",[0,0,0]),("still",[0,.2,0])]:
            take = dict(prompt="walk")
            follow_camera({"camera":{"move":move}},[{"camera":[x]} for x in positions],take)
            self.assertFalse(take["locked_camera"])
            self.assertNotIn("tripod",take["prompt"])

    def test_only_a_delayed_stationary_pickup_holds_the_start_until_the_reach(self):
        camera=dict(move="still",view="insert")
        clip=dict(op="take",item="bag",actor="Pat",at="chair",metres=0,contact=.61,
                  before=dict(holders={"bag":"chair"}),after=dict(holders={"bag":"Pat"}))

        def poses(*,allow=True,move="still",ends=True,anchors=None,line=False,**extra):
            take=dict(prompt="reach",photo_frames=anchors or [0])
            if ends:
                take["end_frame"]=52
            shot=dict(camera=dict(camera,move=move),frames=53,physical=dict(clip,**extra),
                      dialogue=["Line"] if line else [])
            follow_camera(shot,[{"camera":[0]}]*3,take,allow_anchor=allow)
            return take["photo_frames"]

        self.assertEqual(poses(),[0,14])
        for reason in (dict(contact=.43),dict(metres=.25),dict(move="track"),
                       dict(regrip=True),dict(op="place"),dict(gesture="nod"),
                       dict(also=[{"op":"look"}]),dict(allow=False),dict(ends=False),
                       dict(line=True),dict(before=dict(holders={"bag":"Rae"})),
                       dict(after=dict(holders={"bag":"chair"}))):
            with self.subTest(**reason):
                self.assertEqual(poses(**reason),[0])
        self.assertEqual(poses(anchors=[0,11]),[0,11])

    def test_matching_stationary_ends_anchor_beyond_speech_but_inside_model_grid(self):
        actor = {"action":"talk","from":"carry","to":"carry","poses":[{"pose":"talk"}]}
        shot = dict(camera=dict(move="still"),actors={"Cal":actor},frames=47)
        body = dict(pose(.5,.1),mark=[1.3,-.46,0])
        frame = dict(people={"Cal":body})
        take = dict(prompt="speak",photo_frames=[0],head=3,tail=4)
        follow_camera(shot,[frame,frame,frame],take)
        self.assertEqual(take["photo_frames"],[0,53])
        for reason,change in [
                ("walk",dict(actors={"Cal":{**actor,"action":"walk","from":"door"}})),
                ("camera",dict(camera=dict(move="push"))),
                ("prop",dict(props={"key":"Cal"})),
                ("gesture",dict(actors={"Cal":{**actor,"poses":[{"pose":"collar"}]}}))]:
            with self.subTest(reason=reason):
                take = dict(prompt="speak",photo_frames=[0])
                follow_camera({**shot,**change},[frame]*3,take)
                self.assertEqual(take["photo_frames"],[0])

    def test_turn_or_explicit_directed_ending_never_resets_to_opening(self):
        actor = {"action":"listen","from":"staff","to":"staff","poses":[]}
        shot = dict(camera=dict(move="still"),actors={"Mara":actor},frames=47)
        body = dict(pose(.4,-.1),mark=[1.3,1.02,0])
        start = dict(people={"Mara":body})
        turn = dict(people={"Mara":dict(body,yaw_deg=-60)})
        for end,allow,extra in [(turn,True,{}),(start,False,{}),(start,True,{"end_frame":46})]:
            take = dict(prompt="listen",photo_frames=[0],**extra)
            follow_camera(shot,[start,start,end],take,allow_anchor=allow)
            self.assertEqual(take["photo_frames"],[0])
