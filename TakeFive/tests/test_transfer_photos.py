"""Only retry a likely copied final photo when the stage requires a substantial change."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from PIL import Image

from generation import physical_photos as photos
from takefive.script import dump
from takefive.casting import read_json


class ContinuityTests(unittest.TestCase):
    def test_prose_prop_photos_use_actual_mesh_and_leave_the_directors_text_intact(self):
        from takefive.prop_library import catalog
        from takefive.prop_photos import product_views, reference
        model = catalog().model("hotel_key")
        prop = dict(model=model,appearance="brass cylinder",color="gold")
        objects = {"Brass Key":prop}
        shots = {"prop_brass-key":dict(references=[],prompt="uncontrolled")}
        expected = reference({},model)
        views = product_views({"shots":[]},objects,shots)
        result = photos.product_references(dict(objects=objects),shots)
        self.assertEqual(list(views),[expected])
        self.assertEqual(shots["prop_brass-key"]["references"],[expected])
        self.assertIn("Hotel key and fob",shots["prop_brass-key"]["prompt"])
        self.assertNotIn("cylinder",result["objects"]["Brass Key"]["appearance"])
        self.assertEqual(prop["appearance"],"brass cylinder")
        self.assertIn("colors of the different parts separately",shots["prop_brass-key"]["prompt"])
        self.assertNotIn("gold Hotel key",shots["prop_brass-key"]["prompt"])
        self.assertIn("materials and markings only, brass cylinder",shots["prop_brass-key"]["prompt"])
        smaller = dict(prop,model=dict(model,scale=[.5]*3))
        self.assertNotIn(expected,product_views({"shots":[]},{"Brass Key":smaller},shots))

    def test_keep_series_photographs_and_procedural_objects(self):
        from takefive.prop_library import catalog
        from takefive.prop_photos import product_views
        objects = {"Key":dict(model=catalog().model("key"),color="gold"),
                   "Can":dict(model={},appearance="slim can",color="teal")}
        photoset = {"prop_can":dict(references=[])}
        self.assertEqual(product_views({"shots":[]},objects,photoset),{})
        photos.product_references(dict(objects=objects),photoset)
        self.assertNotIn("prop_key",photoset)
        self.assertIn("slim can",photoset["prop_can"]["prompt"])
        self.assertEqual(photoset["prop_can"]["references"],[])

    def test_handoff_and_tightening_a_grip_never_describe_another_pickup(self):
        clip=dict(actor="Ira",op="give",item="token",target="Lee",action="hands it over")
        start,move,end=photos.direction(clip,{})
        self.assertIn("Only Ira",start)
        self.assertIn("the same object",move)
        self.assertIn("Only Lee",end)
        grip=photos.direction(dict(clip,op="take",actor="Lee",regrip=True,action="closes fingers"),{})
        self.assertIn("already holding",grip[0])
        self.assertIn("closes fingers",grip[1])
        self.assertNotIn("surface"," ".join(grip))

    def test_hand_only_detail_follows_ownership_and_allows_visible_people(self):
        clip=dict(op="give",item="Watch",before=dict(holders={"Watch":"Ray"}),
                  after=dict(holders={"Watch":"Kit"}))
        shot=dict(physical=clip,clothes={"Ray":"blue suit","Kit":"cream coat"})
        prop=dict(asset_title="Steel watch")
        frame=dict(people=dict(Ray=dict(face=[-.3,.4,1.]),Kit=dict(face=[1.3,.4,1.])),
                   objects={"Watch":[.18,.44,1.]},visible_props={"Watch":[.18,.44,1.]},
                   prop_bounds={"Watch":[.11,.25,.38,.54]},tilt_deg=19.)
        def cue(phase):
            return photos.held_detail(shot,frame,prop,"desk",phase)
        self.assertIn("left edge, sleeve of a blue suit",cue("before"))
        self.assertIn("14 percent",cue("before"))
        self.assertIn("right edge, sleeve of a cream coat",cue("after"))
        clip.update(op="take")
        self.assertEqual(cue("before"),"")
        clip.update(regrip=True)
        self.assertIn("grip the single Steel watch",cue("before"))
        frame["people"]["Kit"]["face"][0]=.81
        self.assertEqual(cue("before"),"")
        frame["people"]["Kit"]["face"][0]=1.3
        frame["visible_props"]={}
        self.assertEqual(cue("before"),"")

    def test_press_starts_clear_and_finishes_clear(self):
        row=dict(actor="Jo",op="press",item="Tool",target="Work",action="press")
        start,move,end=photos.direction(row,{"Work":{},"Tool":{}})
        self.assertIn("working face down",start)
        self.assertIn("straight down",move)
        self.assertIn("clear of the Work",end)

    def sample(self,owner="Jo",visible=True,look=(.2,.23,.2),use="handheld"):
        picture={"references":["blocking_1","face_jo"],"prompt":"A conversation."}
        motion={"prompt":"Talk.","speech_retry":"Speak."}
        state=dict(people={"Jo":{},"Si":{}},holders={"Letter":owner})
        shot=dict(physical=dict(op="say",actor="Jo",before=state))
        world=dict(objects=dict(Letter=dict(appearance="blue letter",color="blue",use=use)))
        frames=[dict(people={"Jo":dict(face=[.5,.6,1],look=[x,.6,.95])},
                     visible_props={"Letter":[.18,.21,.7]} if visible else {}) for x in look]
        photos.continuity(shot,frames,picture,motion,world)
        return picture,motion

    def test_held_and_supported_objects_are_distinct(self):
        picture,motion=self.sample()
        self.assertEqual(picture["references"][-1],"prop_letter")
        self.assertIn("lower left",picture["prompt"])
        for line in motion.values():
            self.assertIn("right hand",line)
            self.assertIn("screen left",line)
        picture,motion=self.sample(owner="shelf",look=(.6,.8,.8))
        self.assertIn("on the shelf",picture["prompt"])
        self.assertIn("screen right",motion["prompt"])

    def test_no_unseen_items_or_fixed_direction_during_an_actual_turn(self):
        for values in (dict(owner="Si"),dict(visible=False),dict(use="carried")):
            picture,motion=self.sample(**values,look=(.8,.42,.39))
            self.assertEqual(len(picture["references"]),2)
            self.assertEqual(motion["prompt"],"Talk.")


class ObjectTransferTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)
        (self.path/"looks").mkdir()
        self.shot=dict(id="lift",camera=dict(view="insert"),physical=dict(op="take",item="book"))
        self.specs=dict(shots=dict(lift={},end_lift=dict(prompt="Grip",seed=7)))
        self.frames=[dict(objects=dict(book=[x,.5,1.])) for x in (.15,.5,.76)]
        self.picture("lift",72)
        self.picture("end_lift",75)
        dump(self.path/"opening-takes.json",dict(end_lift=dict(key="old")))
        self.render=Mock()

    def picture(self,key,value):
        Image.new("RGB",(90,160),(value,)*3).save(self.path/"looks"/(key+".png"))

    def review(self,locked=()):
        stage=getattr(self,"stage",dict(shots=[self.shot]))
        return photos.review_transfers(self.path,None,stage,self.specs,
                                       dict(lift=dict(projection=self.frames)),locked,self.render)

    def scaled_insert(self,*,color="2058DA",second=False,misplaced=False):
        self.shot["physical"]["item"]="book"
        props=dict(book=dict(model=dict(color=color)))
        self.stage=dict(shots=[self.shot],world=dict(objects=props))
        for frame in self.frames:
            x=frame["objects"]["book"][0]
            frame["prop_bounds"]={"book":[x-15/180,x+15/180,.5-15/320,.5+15/320]}
        for name,x in [("lift",27),("end_lift",137)]:
            for prefix in ("blocking_",""):
                path=self.path/"looks"/(prefix+name+".png")
                size=29 if name=="end_lift" and not prefix else 15
                im=Image.new("RGB",(180,320),"#e8e7d8")
                center=45 if prefix and misplaced else x
                im.paste("#"+color,(center-size,160-size,center+size,160+size))
                if second and not prefix:
                    im.paste("#"+color,(55,202,120,258))
                im.save(path)

    def test_warn_on_large_projected_size_error_even_on_a_locked_take(self):
        self.scaled_insert()
        warnings=self.review({"lift"})
        self.assertEqual([w["shot"] for w in warnings],["lift"])
        self.assertIn("book",warnings[0]["issue"])
        self.assertIn("ending",warnings[0]["issue"])
        self.assertIn("Blender",warnings[0]["issue"])
        row=read_json(self.path/"transfer-review.json")["lift"]["scale"]
        self.assertAlmostEqual(row["ending"]["width"],29/15,places=2)
        self.assertEqual(row["opening"]["width"],1.)
        self.render.assert_not_called()

    def test_ambiguous_color_or_unreliable_guide_cannot_certify_or_flag_scale(self):
        for settings in (dict(second=True),dict(color="9F9FA2"),dict(misplaced=True)):
            with self.subTest(**settings):
                self.scaled_insert(**settings)
                self.assertEqual(self.review(),[])
                row=read_json(self.path/"transfer-review.json")["lift"]
                self.assertNotIn("ending",row.get("scale",{}))
        self.render.assert_not_called()

    def test_hand_cropped_out_or_prop_too_small_for_visible_size_estimate(self):
        self.scaled_insert()
        for box in ([.96,1.12,.46,.54],[.75,.76,.49,.50],None):
            self.frames[-1]["prop_bounds"]["book"]=box
            self.assertEqual(self.review(),[])
        self.render.assert_not_called()

    def prepare_set_down(self):
        self.scaled_insert()
        self.shot["physical"].update(op="place",at="desk",actor="Jo",
                                    after=dict(holders=dict(book="desk")))
        self.specs["shots"]["end_lift"].update(start_from_layout=True,
                references=["blocking_end_lift","prop_book"])
        self.picture("prop_book",138)
        # A sleeve distinguishable from the background in the other angle.
        self.picture("lift",98)
        dump(self.path/"opening-frames.json",self.specs)
        self.render.side_effect=self.good_size

    def good_size(self,folder,runtime,replacements):
        from takefive.finishing import checksum
        self.assertNotEqual(folder,self.path)
        self.assertEqual(list(replacements),["end_lift"])
        self.assertNotEqual(replacements["end_lift"]["seed"],7)
        photo=folder/"looks"/"end_lift.png"
        photo.write_bytes((self.path/"looks"/"blocking_end_lift.png").read_bytes())
        dump(folder/"opening-takes.json",{"end_lift":dict(key="candidate",sha256=checksum(photo))})

    def test_one_scale_check_for_a_resting_object_reuses_the_actual_guide(self):
        self.prepare_set_down()
        self.stage["shots"].append(dict(id="unrelated"))
        self.assertEqual(self.review(),[])
        self.render.assert_called_once()
        result=read_json(self.path/"transfer-review.json")["lift"]
        self.assertTrue(result["scale_retry"]["used"])
        self.assertTrue(result["scale_retry"]["original"]["oversize"])
        self.assertEqual(result["scale"]["ending"]["width"],1.)
        self.assertEqual(read_json(self.path/"opening-takes.json")["end_lift"]["key"],"candidate")
        self.assertEqual(self.specs["shots"]["end_lift"]["seed"],7)

    def test_extra_item_needs_a_separate_patch_and_one_on_the_staged_mark(self):
        self.prepare_set_down()
        path=self.path/"looks"/"end_lift.png"
        def two(x):
            with Image.open(self.path/"looks"/"blocking_end_lift.png") as guide:
                guide.paste("#2058DA",(x-19,64,x+19,102))
                guide.save(path)
        two(55)
        self.assertIn("possible second",self.review({"lift"})[0]["issue"])
        self.render.assert_not_called()
        def single(folder,runtime,replacements):
            # The duplicate's small patch sits exactly on its mark. A single
            # good photo can shift a few pixels relative to that false match.
            from takefive.finishing import checksum
            path=folder/"looks"/"end_lift.png"
            im=Image.new("RGB",(180,320),"#e8e7d8")
            im.paste("#2058DA",(116,145,146,175))
            im.save(path)
            dump(folder/"opening-takes.json",dict(end_lift=dict(sha256=checksum(path))))
        self.render.side_effect=single
        self.assertEqual(self.review(),[])
        self.render.assert_called_once()
        row=read_json(self.path/"transfer-review.json")["lift"]
        self.assertTrue(row["scale_retry"]["original"]["extra"])
        self.assertTrue(row["scale_retry"]["used"])
        self.assertFalse(row["scale"]["ending"].get("extra"))

    def test_a_second_object_disqualifies_an_otherwise_well_sized_candidate(self):
        self.prepare_set_down()
        def ambiguous(folder,runtime,replacements):
            self.good_size(folder,runtime,replacements)
            path=folder/"looks"/"end_lift.png"
            with Image.open(path) as im:
                copy=im.copy()
            copy.paste("#2058DA",(36,64,74,102))
            copy.save(path)
        self.render.side_effect=ambiguous
        self.assertEqual(len(self.review()),1)
        row=read_json(self.path/"transfer-review.json")["lift"]
        self.assertTrue(row["scale_retry"]["alternative"]["extra"])
        self.assertFalse(row["scale_retry"]["used"])

    def test_optional_size_check_can_run_out_of_allowance(self):
        from takefive.allowance import LimitReached
        self.prepare_set_down()
        before=(self.path/"looks"/"end_lift.png").read_bytes()
        self.render.side_effect=LimitReached("corrections spent")
        self.assertEqual(len(self.review()),1)
        self.assertEqual(before,(self.path/"looks"/"end_lift.png").read_bytes())
        self.assertEqual(read_json(self.path/"opening-takes.json")["end_lift"]["key"],"old")

    def test_uncertain_scale_keeps_the_original_picture_and_receipt(self):
        self.prepare_set_down()
        before=(self.path/"looks"/"end_lift.png").read_bytes()
        def uncertain(folder,runtime,replacements):
            self.good_size(folder,runtime,replacements)
            Image.new("RGB",(180,320),"white").save(folder/"looks"/"end_lift.png")
        self.render.side_effect=uncertain
        self.assertEqual(len(self.review()),1)
        self.render.assert_called_once()
        self.assertEqual(before,(self.path/"looks"/"end_lift.png").read_bytes())
        self.assertEqual(read_json(self.path/"opening-takes.json")["end_lift"]["key"],"old")
        self.assertFalse(read_json(self.path/"transfer-review.json")["lift"]["scale_retry"]["used"])

    def test_handheld_or_user_selected_endpoints_are_only_flagged(self):
        self.prepare_set_down()
        for request in ({"lift"},set()):
            if not request:
                self.specs["shots"]["lift"]["import_sha256"]="mine"
            self.assertEqual(len(self.review(request)),1)
        del self.specs["shots"]["lift"]["import_sha256"]
        self.shot["physical"]["after"]["holders"]["book"]="Jo"
        self.assertEqual(len(self.review()),1)
        self.render.assert_not_called()

    def test_one_retry_stores_original_and_new_recipe(self):
        self.render.side_effect=lambda *a,**kw:self.picture("end_lift",200)
        self.assertEqual(self.review(),[])
        self.render.assert_called_once()
        self.assertEqual(list(self.render.call_args.kwargs["replacements"]),["end_lift"])
        row=read_json(self.path/"transfer-review.json")["lift"]
        self.assertEqual(row["replaced"],dict(key="old"))
        self.assertNotEqual(row["recipe"]["seed"],7)
        self.assertFalse(row["selected"]["near_copy"])
        self.assertEqual(self.specs["shots"]["end_lift"]["seed"],7)

    def test_second_copy_is_flagged_not_retried_again(self):
        self.assertEqual(self.review()[0]["shot"],"lift")
        self.render.assert_called_once()

    def test_a_little_finger_movement_does_not_count_as_an_object_transfer(self):
        im=Image.new("RGB",(180,320),(72,)*3)
        im.paste((180,)*3,(0,0,180,14))
        im.save(self.path/"looks"/"end_lift.png")
        self.assertTrue(self.review())
        self.render.assert_called_once()

    def test_never_replace_manual_or_imported_poses(self):
        self.assertEqual(self.review({"lift"})[0]["shot"],"lift")
        self.specs["shots"]["end_lift"]["import_sha256"]="user"
        self.assertTrue(self.review())
        self.render.assert_not_called()

    def test_excludes_returning_taps_occlusions_small_displacement_and_distinct_photos(self):
        self.shot["physical"]["op"]="touch"
        self.assertEqual(self.review(),[])
        self.shot["physical"]["op"]="place"
        target=self.frames[-1]["objects"]["book"]
        for x in (.18,1.2):
            target[0]=x
            self.assertEqual(self.review(),[])
        target[0]=.75
        target[2]=-1
        self.assertEqual(self.review(),[])
        target[2]=1
        self.picture("end_lift",170)
        self.assertEqual(self.review(),[])
        self.render.assert_not_called()
