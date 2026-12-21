"""Don't confuse a measured mouth with the requested speaking character."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from generation import visual_review,physical_photos
from steering import production_stage,episode


class VisualReview(unittest.TestCase):
    def test_scan_end_retains_the_material_and_accent_color_from_the_opening(self):
        clip=dict(actor="Pat",op="aim",item="tool",target="drink",at="desk")
        def product(appearance,color):
            return dict(appearance=appearance,color=color,use="handheld",model=dict(size=[.07,.07,.13]))
        props=dict(tool=product("black scanner with red lens","black"),
                   drink=product("silver cylinder with teal branding","teal"))
        shot=dict(id="a",physical=clip,props=list(props),camera=dict(view="insert"),set="shop")
        stage=dict(world=dict(objects=props,room=dict(fixtures={})),shots=[shot],
                   cast={"Pat":dict(description="Clerk")})
        first,last={},dict(references=["a","blocking_end_a"])
        frame=dict(objects=dict(tool=[.3,.6,1],drink=[.7,.6,1]))
        physical_photos.dress(stage,dict(shots=dict(a=first,end_a=last)),dict(shots=dict(a={})),
                              {"a":dict(projection=[frame]*3)})
        for product_spec in props.values():
            for photo in first,last:
                self.assertIn(product_spec["appearance"],photo["prompt"])
                self.assertNotIn("start_from_layout",photo)
        self.assertNotIn("Keep the drink teal",last["prompt"])

    def test_flat_object_uses_projected_footprint_and_room_at_both_ends(self):
        clip=dict(actor="Pat",op="place",item="ticket",target="counter",at="counter",before={})
        prop=dict(appearance="small orange ticket",color="orange",use="handheld",model=dict(size=[.13,.08,.003]))
        shot=dict(id="a",physical=clip,props=["ticket"],camera=dict(view="insert"),set="theater")
        stage=dict(world=dict(objects={"ticket":prop},room=dict(fixtures={})),shots=[shot],
                   cast={"Pat":dict(description="Clerk")})
        def view(x,span):
            return dict(objects=dict(ticket=[x,.5,1.]),people={"Pat":dict(shoulders=[[-.1,.55,1.]])},
                        walls={"counter":[0,1,0,.8],"shelves":[.02,.54,.84,1.]},
                        prop_bounds={"ticket":[x-span/2,x+span/2,.45,.55]})
        first,last={},dict(references=["a","blocking_end_a"])
        left,right=view(.25,.26),view(.72,.21)
        physical_photos.dress(stage,dict(shots=dict(a=first,end_a=last)),dict(shots=dict(a={})),
                              {"a":dict(projection=[left,right,right])})
        self.assertIn("26% of frame width",first["prompt"])
        self.assertIn("from screen left",first["prompt"])
        self.assertIn("flat in one plane",first["prompt"])
        self.assertIn("21% of frame width",last["prompt"])
        self.assertIn("lies flat",last["prompt"])
        for pic in (first,last):
            self.assertTrue(pic["start_from_layout"])
            self.assertIn("shelves at left",pic["prompt"])
            self.assertIn("prop_ticket",pic["references"])
        for frame in (view(.04,.26),dict(objects={})):
            self.assertEqual(physical_photos.flat_insert(clip,prop,frame,True,"counter"),"")
        self.assertFalse(physical_photos.flat_insert(clip,dict(model=dict(size=[.08,.08,.17])),left,True,"counter"))

    def test_delayed_pickup_preserves_the_visible_gap_and_the_correct_hand(self):
        clip=dict(op="take",item="parcel",at="desk",before=dict(holders={"parcel":"desk"}))
        frame=dict(pickup=dict(hand="R",gap_m=.31,wrist=[.82,.69,1.4]),objects={"parcel":[.4,.51,1.5]})
        cue=physical_photos.pickup_start(clip,frame)
        self.assertIn("upper right",cue)
        self.assertIn("bare surface",cue)
        frame["pickup"].update(hand="L",wrist=[.01,.2,1.])
        self.assertIn("left hand",physical_photos.pickup_start(clip,frame))
        for change in (dict(gap_m=.05),dict(gap_m=.3,wrist=[.4,.51,2.])):
            frame["pickup"].update(change)
            self.assertFalse(physical_photos.pickup_start(clip,frame))
        self.assertFalse(physical_photos.pickup_start(dict(clip,regrip=True),frame))

    def test_cover_is_photographed_from_its_own_camera_in_both_directions(self):
        prop=dict(appearance="green suede case",form="small_case",model=dict(size=[.066,.068,.052]))
        clip=dict(op="open",item="Case",at="desk",actor="A",before=dict(holders={"Case":"desk"}))
        frame=dict(hinges={"Case":dict(back=[.56,.54,.34],front=[.44,.46,.29])},
                   people={"A":dict(shoulders=[[1.6,1.,1.],[1.2,.8,1.]])})
        first,last={},{}
        def dress():
            return physical_photos.supported_cover("s",clip,prop,[frame,frame],first,last,"walnut","Short sleeves.")
        motion=dress()
        self.assertIn("enters from the upper right",motion)
        self.assertIn("Short sleeves.",motion)
        self.assertEqual(first["references"],["blocking_s"])
        self.assertEqual(last["references"],["blocking_end_s"])
        self.assertIn("fully closed",first["prompt"])
        self.assertIn("wide open",last["prompt"])
        self.assertIn("upper right edge",last["prompt"])
        self.assertIn("6.6 by 6.8 cm",first["prompt"])
        frame["hinges"]["Case"]["back"][0]=.34
        clip["op"]="close"
        self.assertIn("upper left edge",dress())
        self.assertIn("wide open",first["prompt"])
        self.assertIn("fully closed",last["prompt"])
        clip["before"]["holders"]["Case"]="A"
        first.clear()
        self.assertEqual(dress(),"")
        self.assertEqual(first,{})

    def test_a_carried_item_needs_consistent_visibility_before_naming_its_screen_side(self):
        def projected(x):
            return dict(people={"A":dict(face=[.5,.7,2.])},
                        visible_props={"box":[x,.4,2.]} if x else {})
        hint=physical_photos.carrying_side
        self.assertIn("screen right",hint([projected(.7),projected(.63)],"box","A"))
        self.assertIn("screen left",hint([projected(.34),projected(.38)],"box","A"))
        for end in [None,.52,.3]:
            self.assertEqual(hint([projected(.7),projected(end)],"box","A"),"")
        hidden=dict(projected(None),objects={"box":[.62,.5,2.]})
        cue=hint([projected(.7),hidden,projected(.65)],"box","A")
        self.assertIn("both ends",cue)
        self.assertNotIn("visible beside",cue)
        hidden["objects"]["box"][0]=.35
        self.assertFalse(hint([projected(.7),hidden,projected(.65)],"box","A"))

    def test_return_to_a_visible_door_uses_its_photo_without_changing_the_camera(self):
        entrances={}
        fixture=dict(appearance="brass and wood frame",label="Entry")
        world=dict(room=dict(fixtures={"a":fixture,"b":fixture}))
        def attempt(op,place="shop",at="a",visible=True,count=3):
            frame=dict(walls={"Entry":[.6,1.,.7,.8]} if visible else {})
            photo=dict(prompt="Rear view.",references=["guide","actor","bottle","other"][:count])
            shot=dict(id="initial" if op=="enter" else "last",set=place,physical=dict(op=op,at=at))
            physical_photos.doorway_reference(entrances,shot,frame,world,photo)
            return photo
        self.assertEqual(len(attempt("enter")["references"]),3)
        final=attempt("exit")
        self.assertEqual(final["references"],["guide","actor","bottle","initial"])
        self.assertIn("right in image 1",final["prompt"])
        self.assertIn("image 4",final["prompt"])
        for change in (dict(at="b"),dict(place="office"),dict(visible=False),dict(count=4)):
            self.assertNotIn("initial",attempt("exit",**change)["references"])

    def test_rear_exit_carries_the_actual_grip_instead_of_a_frontal_portrait(self):
        clip=dict(actor="A",door_hand="L",contact=.64)
        prop=dict(appearance="blue bottle",use="handheld",model=dict(size=[.06,.06,.16]))
        frame=dict(people={"A":dict(face=[.5,.6,2.],look=[.5,.6,2.23])},visible_props={"bottle":[.7,.3,2.]})
        take=dict(prompt="Leave the room.")
        final=dict(references=["blocking_end_s","look_a"])
        def attempt():
            return physical_photos.exit_grip("s",clip,[frame,frame],"bottle",prop,final,take,"Outdoors.")
        self.assertTrue(attempt())
        self.assertEqual(final["references"],["blocking_end_s","s"])
        self.assertIn("screen right",final["prompt"])
        self.assertIn("left arm",take["prompt"])
        self.assertIn("64%",take["prompt"])
        frame["people"]["A"]["look"][2]=1.8
        self.assertFalse(attempt())

    def test_out_of_frame_pickup_does_not_reappear_as_two_empty_hands(self):
        def sample(x):
            person=dict(face=[.44,.62,1.],look=[.34,.6,1.],wrists=[[x,.14,1.],[.81,-.18,1.]])
            return dict(people={"Pat":person})
        world=dict(objects={"parcel":dict(use="handheld",appearance="blue packet",color="blue")})
        source=dict(holders={"parcel":"Pat"},people={"Pat":{},"Lee":{}})
        shot=dict(physical=dict(before=source,actor="Pat",op="say"))
        def stage(middle):
            picture=dict(prompt="Close portrait",references=["guide","actor"])
            take=dict(prompt="A single nod.",speech_retry="Speak.")
            physical_photos.continuity(shot,[sample(-.26),middle,sample(-.14)],picture,take,world)
            return picture,take
        picture,take=stage(sample(-.18))
        self.assertIn("bottom edge cuts across the upper chest",picture["prompt"])
        self.assertTrue(picture["upper_chest_crop"])
        self.assertNotIn("hands",picture["prompt"])
        self.assertNotIn("start_from_layout",picture)
        for line in take.values():
            self.assertIn("Both hands stay outside",line)
        self.assertEqual(stage(sample(.35))[0],dict(prompt="Close portrait",references=["guide","actor"]))
        self.assertEqual(stage(sample(-.02))[0]["prompt"],"Close portrait")
        earlier=sample(-.27)
        del earlier["people"]["Pat"]["wrists"]
        self.assertEqual(stage(earlier)[0]["prompt"],"Close portrait")
        source["holders"]["parcel"]="Lee"
        self.assertEqual(stage(sample(-.2))[0]["prompt"],"Close portrait")

    def test_contact_angles_offer_depth_and_never_flat_lay(self):
        from takefive.production_plan import coverage
        class Observer:
            def ask(self,unit,prompt,request,schema,tokens):
                self.request=request
                self.prompt=prompt
                return {}
        o=Observer()
        frame=dict(id="a",actor="J",op="take",action="Take a drink.",at="shelf",
                   also=[],metres=0,minimum=2,before=dict(holders={}),after=dict(holders={}))
        coverage(o,[frame],dict(people=[dict(name="J")],interior="store"),dict(fixtures={}))
        self.assertEqual(o.request["intervals"][0]["available"],["detail","high-angle"])
        self.assertIn("off-axis",o.prompt)
        self.assertIn("recorded words drive the mouth",o.prompt)

    def test_sleeve_length_belongs_to_the_outfit_and_reaches_the_rehearsal(self):
        from takefive.production_plan import prior_context
        people={"Lee":dict(wardrobe="work shirt",wardrobe_sleeves={"work shirt":"long"}),
                "Ada":dict(wardrobe="dress",wardrobe_sleeves={"dress":"sleeveless"})}
        prior=prior_context(dict(people=people,places={},props={},history=[]))
        self.assertEqual(prior["people"]["Lee"]["sleeves"],"long")
        labels,sleeves=production_stage.dress_cast(people,{"Lee":"work shirt","Ada":"dress"})
        self.assertIn("wrists",labels["Lee"])
        self.assertIn("bare arms",labels["Ada"])
        self.assertEqual(sleeves,{"Lee":"long","Ada":"sleeveless"})
        self.assertEqual(production_stage.dress_cast(people,{"Lee":"new coat"}),({"Lee":"new coat"},{}))

    def test_turn_from_a_display_uses_the_visible_torso_and_grip(self):
        person=dict(yaw_deg=-16.66,shoulders=[[.49,.65,1.76],[.06,.65,1.57]])
        frame=dict(tilt_deg=8,people={"Jo":person},objects={"Can":[.13,.46,1.35]})
        pose=physical_photos.pickup_pose(frame,"Jo","Can","right")
        self.assertIn("front of the shirt",pose)
        self.assertIn("right elbow",pose)
        self.assertIn("screen left",pose)
        prop=dict(model=dict(size=[.075,.075,.13]),use="handheld",appearance="silver")
        for held in (True,False):
            picture={}
            physical_photos.stocked_view(frame,picture,"guide","look",prop,"Can","Jo","shelf",held,pose=pose)
            self.assertEqual(pose in picture["prompt"],held)
            self.assertNotIn("turning away",picture["prompt"])
        frame["objects"]["Can"]=[.44,.46,1.9]
        self.assertFalse(physical_photos.pickup_pose(frame,"Jo","Can","right"))
        frame["objects"]["Can"][2]=1.2
        self.assertIn("screen right",physical_photos.pickup_pose(frame,"Jo","Can","left"))
        person["yaw_deg"]=149.
        self.assertFalse(physical_photos.pickup_pose(frame,"Jo","Can","right"))

    def test_stocked_pickup_keeps_a_physical_size_without_the_catalog_packshot(self):
        can=dict(model=dict(size=[.075,.075,.13]),use="handheld",appearance="teal aluminium")
        frame=dict(tilt_deg=18,objects={"Cola":[.18,.45,1.]},prop_heights={"Cola":.096})
        for held in (False,True):
            image=dict(references=["prop_cola"])
            physical_photos.stocked_view(frame,image,"guide","look",can,"Cola","Short brown hair","shelf",held)
            self.assertEqual(image["references"],["guide","look"])
            self.assertIn("13 cm tall",image["prompt"])
            self.assertIn("10% of frame height",image["prompt"])
            self.assertIn("vertical",image["prompt"])
            self.assertIn("18 degrees",image["prompt"])
            self.assertIn("right hand" if held else "still on the shelf",image["prompt"])
        card=dict(model=dict(size=[.085,.05,.003]),use="carried")
        self.assertFalse(physical_photos.scale_note("Card",card,frame))

    def test_visible_object_resting_beside_a_different_action_keeps_its_design(self):
        world=dict(room={"fixtures":{"desk":{"form":"desk"}}},
                   objects={"Vase":dict(use="handheld",appearance="porcelain with a blue stripe",
                                       model={"size":[.11,.11,.21]})})
        props=dict(Vase="desk",Stamp="Jo",Paper="desk")
        c=dict(item="Stamp",target="Paper",at="desk",before={"holders":props},after={"holders":props.copy()})
        marks=dict(Vase=[.77,.56,1.2],Stamp=[.19,.32,.9],Paper=[.36,.47,1.])
        pics={"prop_vase":{},"prop_stamp":{},"prop_paper":{}}
        def trial(visible):
            frames=[{"visible_props":visible,"prop_heights":{"Vase":h}} for h in (.091,.102,.128)]
            image=dict(references=["guide","prop_stamp","prop_paper"],prompt="Action.")
            end=dict(references=["start","last_pose"],prompt="Finish.")
            note=physical_photos.resting_prop(c,frames,world,pics,image,end)
            return image,end,note
        first,last,note=trial(marks)
        self.assertEqual(first["references"],["guide","prop_stamp","prop_paper","prop_vase"])
        self.assertIn("Image 4",first["prompt"])
        self.assertIn("upright",note)
        self.assertIn("9% of frame height",first["prompt"])
        self.assertIn("13% of frame height",last["prompt"])
        for image in (first,last):
            self.assertIn("21 cm tall",image["prompt"])
            self.assertIn("blue stripe",image["prompt"])
            self.assertIn("right",image["prompt"])
        self.assertEqual(trial({})[2],"")
        self.assertEqual(trial(dict(Vase=[.999,.5,1.2]))[2],"")
        c["after"]["holders"]["Vase"]="Jo"
        self.assertEqual(trial(marks)[2],"")

    def test_comparison_catches_unrelated_actor_and_leaves_face_warnings_intact(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)
            (p/"production.json").write_text("{}")
            stills={"shots":{"shot001":{"references":["blocking_shot001","look_vic"]}}}
            model=SimpleNamespace(model=Path("local-test"))
            for warning,expected in [("","wardrobe or appearance mismatch"),("small mouth","small mouth")]:
                faces={"shot001":{"warning":warning}}
                result={"observed":dict(comparison="mismatch",faces="one")}
                with patch.object(visual_review,"observe",return_value=result) as inspect:
                    visual_review.check_cast(p,stills,faces,"opening",model)
                self.assertEqual(inspect.call_args.args[1],[p/"looks/look_vic.png",p/"looks/shot001.png"])
                self.assertEqual(faces["shot001"]["warning"],expected)

    def test_verifier_unavailable_is_reported(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)
            (p/"production.json").write_text("{}")
            faces={"shot001":{"warning":""}}
            with patch.object(visual_review,"engine",return_value=None):
                visual_review.check_cast(p,{},faces,"opening")
            self.assertEqual(json.loads((p/"cast-review.json").read_text())["opening"]["status"],"unavailable")
            self.assertFalse(faces["shot001"]["warning"])

    def test_double_and_reverse_single_follow_the_cast_reference(self):
        actor=production_stage.costume({"appearance":"Adult, long black hair, glasses","wardrobe":"navy coat"})
        self.assertTrue(actor["long_hair"] and actor["glasses"])
        self.assertFalse(production_stage.costume({"appearance":"short brown hair","wardrobe":"long black coat"})["long_hair"])
        shot={"physical":{"actor":"K"},"camera":{"framing":"medium"}}
        photo=dict(references=["blocking_shot001","look_k"],prompt="K looks at Tom.")
        frame={"people":{"K":{"face":[.5,.75,1.],"look":[.6,.75,1.]}}}
        physical_photos.single(shot,frame,photo,actor,"loft",{"K":actor})
        self.assertNotIn("Tom",photo["prompt"])
        self.assertIn("screen right",photo["prompt"])

    def test_lips_rest_in_the_photo_only_if_the_speaker_has_a_lead_in(self):
        from takefive.story_audio import FRAME
        shot=dict(start=84,physical=dict(actor="Clara",op="say"),camera=dict(framing="close"))
        frame=dict(people={"Clara":dict(face=[.52,.68,1.],look=[.37,.68,1.])})
        for delta in (7,3,2,0,-3):
            photo=dict(references=["blocking_shot004","face_clara"])
            shot["dialogue"]=[dict(speaker="Mo",at_sample=83*FRAME),
                              dict(speaker="Clara",at_sample=(84+delta)*FRAME)]
            physical_photos.single(shot,frame,photo,dict(description="Actor"),"shop",{})
            self.assertEqual("lips gently together" in photo["prompt"],delta>=3)
            self.assertIn("screen left",photo["prompt"])

    def test_named_fixture_at_contact_is_detected_even_when_midpoint_is_clear(self):
        from steering.rooms import blocks_insert,framing_error
        def piece(name,parent=None,**tags):
            return SimpleNamespace(name=name,parent=parent,hide_render=False,get=tags.get)
        screen=piece("Seasonal sign",piece("Stand",piece("Booth",fixture="A")))
        self.assertTrue(blocks_insert(screen,["Pat"]))
        screen.hide_render=True
        self.assertFalse(blocks_insert(screen,["Pat"]))
        self.assertFalse(blocks_insert(piece("Pat / Finger.004"),["Pat"]))
        self.assertFalse(blocks_insert(piece("Rim",piece("Mug",story_prop="Mug")),["Pat"]))
        shot=dict(camera=dict(view="insert"),props={"tool":"Pat"})
        frame=dict(objects={"tool":[.5,.5,1.]},obstructions={})
        middle=dict(frame,contact_frame=8,contact_obstructions={"tool":"Seasonal sign"})
        self.assertIn("Seasonal sign",framing_error(shot,[frame,middle,frame]))
        self.assertIsNone(framing_error(shot,[frame]*3))

    def test_actor_obscuring_contact_changes_camera_once_and_never_moves_the_hand(self):
        shot=dict(id="a",camera=dict(view="insert",framing="detail"),props={"key":"person"},
                  physical={"contact":.48},actors={})
        timeline={"a":{"projection":[dict(objects={"key":[.5,.5,1.]},obstructions={"key":"K / Hair"})]*3}}
        stage=dict(shots=[shot])
        self.assertEqual(episode.verify_framing(stage,timeline,True),["a"])
        self.assertEqual(shot["camera"]["framing"],"high-angle")
        self.assertEqual(shot["physical"],{"contact":.48})
        with self.assertRaisesRegex(ValueError,"hidden"):
            episode.verify_framing(stage,timeline,True)

    def test_small_foreground_uses_actual_furniture_and_disappears_outside_the_lens(self):
        fixture=dict(form="counter",appearance="polished ivory counter")
        world={"room":{"fixtures":{"bench":fixture}}}
        c={"actor":"A","before":{"people":{"A":{"station":"bench"}}}}
        frame={"walls":{"polished ivory counter":[0.,1.,0.,.18],"framed pictures":[.1,.54,.53,.8]}}
        self.assertIn("polished ivory counter",physical_photos.foreground(frame,c,world))
        self.assertEqual(physical_photos.background(frame,"studio"),"framed pictures at left")
        del frame["walls"]["polished ivory counter"]
        self.assertEqual(physical_photos.foreground(frame,c,world),"")
