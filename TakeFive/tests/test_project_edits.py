"""These edits use saved decisions. No model, installation or GPU is needed."""
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

from takefive import projects
from takefive.casting import read_json
from takefive.finishing import checksum
from takefive.script import ROOT, dump

sys.path.insert(0,str(ROOT/"generation"))
import project_edits as edits


class EditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base/"Projects"
        self.rev = self.base/"outputs"/"abcdabcdabcdabcd"
        self.rev.mkdir(parents=True)
        (self.rev/"film.mp4").write_bytes(b"finished")
        (self.rev/"input.txt").write_text("The visitor leaves.")
        self.plan = dict(title="The visit",state=dict(people={
                      "Lea":dict(voice="af_heart",wardrobe="black",appearance="brown hair"),
                      "Bo":dict(voice="am_echo",wardrobe="blue",appearance="beard")}),
            shots=[
                dict(id="shot001",beat_id="hall",visible=["Lea"],wardrobe={"Lea":"black"},
                     lines=[],cue="none",seconds=2),
                dict(id="shot002",beat_id="question",visible=["Bo"],wardrobe={"Bo":"blue"},
                     partner="Lea",foreground="black",costumes={"Bo":"blue","Lea":"black"},
                     lines=[dict(id="shot002-l1",speaker="Bo",text="You knew?",voice="am_echo")],
                     direction={"lens":"37"},cue="none",seconds=2),
                dict(id="shot003",beat_id="leave",visible=["Lea"],wardrobe={"Lea":"black"},
                     lines=[],cue="door",seconds=2)])
        dump(self.rev/"director.json",self.plan)
        dump(self.rev/"render.json",{"width":360})
        dump(self.rev/"run.json",dict(sha256=checksum(self.rev/"film.mp4"),
                                      input_sha256=checksum(self.rev/"input.txt")))
        dump(self.rev/"take-selection.json",dict(selected={"shot001":0},
                                       attempts={"shot001":[{"sha256":"pinned"}]}))
        self.cut = projects.create(self.rev,series="visit",episode=1,root=self.root)
        self.info = projects.open_project(self.cut,self.root)

    def change(self,**kw):
        args = SimpleNamespace(library=self.base/"library",**kw)
        self.info = edits.edit(self.cut,self.info,args,self.root)
        args.work_folder,args.project_edits,args.saved_project = self.cut,self.info["edits"],self.rev
        return args

    def test_role_line_and_lens_have_independent_scope(self):
        args = self.change(voice=["Bo=am_michael"],line=["question-l1=How long?"],lens=["hall=44"],
                           wardrobe_from=["Lea@question=red"],hold=["leave=3"])
        with patch("takefive.director.ask",side_effect=AssertionError):
            plan,_ = edits.plan_for(args)
        a,b,c = plan["shots"]
        self.assertEqual(a["direction"]["lens"],"44")
        self.assertEqual(a["wardrobe"]["Lea"],"black")
        self.assertEqual(b["direction"]["lens"],"37")
        self.assertEqual((b["foreground"],b["costumes"]["Lea"],c["wardrobe"]["Lea"]),("red",)*3)
        self.assertEqual(b["lines"][0]["voice"],"am_michael")
        self.assertEqual(b["lines"][0]["text"],"How long?")
        self.assertEqual(c["seconds"],3)
        self.assertEqual(plan["state"]["people"]["Lea"]["wardrobe"],"red")
        self.assertEqual(self.plan,read_json(self.rev/"director.json"))
        self.assertEqual(projects.open_project(self.cut,self.root)["edits"],self.info["edits"])

    def test_keep_resolves_at_edit_time_and_can_be_cleared(self):
        self.change(keep=["hall"])
        self.assertEqual(self.info["edits"]["keep"]["shot001"],self.rev.name)
        with self.assertRaisesRegex(ValueError,"kept"):
            self.change(retake=["hall=123"])
        self.change(forget_edit=["keep=hall"],retake=["hall=123"])
        self.assertEqual(self.info["edits"],{"retake":{"shot001":123}})
        self.change(forget_edit=["retake=shot001"])
        self.assertTrue(projects.up_to_date(self.cut,self.info))

    def test_imported_take_is_available_without_opening_other_series(self):
        from takefive.reuse import selected_revision
        args=self.change(keep=["hall"])
        folder=self.base/"new-series"/"e01"
        name=args.project_edits["keep"]["shot001"]
        self.assertEqual(selected_revision(folder,name,"shot001",args.saved_project),self.rev)
        with self.assertRaisesRegex(ValueError,"No finished"):
            selected_revision(folder,"f"*16,"shot001",args.saved_project)
        with self.assertRaisesRegex(ValueError,"this episode"):
            selected_revision(folder,"../../outputs/"+name,"shot001",args.saved_project)

    def test_motion_changes_both_requests_but_not_photo(self):
        args = self.change(motion_prompt=["hall=Looks down."],crop=["hall=0,0,.95,.95"])
        self.assertEqual(self.info["edits"]["crop"]["shot001"]["for_take"],"pinned")
        recipe = {"shots":{"shot001":{"prompt":"Morning."}}}
        shot = {"prompt":"Turn.","speech_retry":"Lip timing."}
        edits.apply_pictures(self.rev,args,recipe,{"shots":{"shot001":shot}})
        self.assertEqual(recipe["shots"]["shot001"]["prompt"],"Morning.")
        for text in shot.values():
            self.assertTrue(text.endswith("Looks down."))

    def test_invalid_edits_do_not_change_the_manifest(self):
        for invalid in (dict(hold=["nowhere=2"]),dict(lens=["hall=0"]),dict(hold=["leave=nan"]),
                        dict(voice=["Bo=new-voice"]),dict(delivery=["question-l1=sing"]),
                        dict(line=["question-l2=Oh"]),dict(crop=["hall=0,.5,1,1"]),
                        dict(keep=["hall@../../elsewhere"]),dict(wardrobe_from=["Lea=cloak"])):
            with self.subTest(invalid),self.assertRaises(ValueError):
                self.change(**invalid)
        self.assertEqual(projects.open_project(self.cut,self.root),self.info)

    def test_imported_performance_persists_if_original_is_moved(self):
        wav = self.base/"test.wav"
        wav.write_bytes(b"test")
        self.change(recording=["question-l1="+str(wav)])
        wav.rename(self.base/"moved.wav")
        name = self.info["edits"]["recording"]["shot002-l1"]
        self.assertEqual(projects.imported(self.cut,name).read_bytes(),b"test")

    def test_forecast_separates_mix_and_motion(self):
        dump(self.rev/"changes.json",dict(shots={"shot001":{"action":"reuse"},
            "shot002":{"action":"edit only"},"shot003":{"action":"check render cache"}}))
        # Both unchanged clips are actually available in the saved production.
        (self.rev/"kept").mkdir()
        takes={"selected":{},"attempts":{},"plans":["old"]}
        for name in ("shot001","shot002"):
            path=self.rev/"kept"/(name+".mp4")
            path.write_bytes(name.encode())
            takes["selected"][name]=0
            takes["attempts"][name]=[dict(source="kept",sha256=checksum(path))]
        dump(self.rev/"take-selection.json",takes)
        estimate = edits.forecast(self.rev,self.rev)
        self.assertEqual(estimate["possible_motion"],["shot003"])
        self.assertIsNone(estimate["prior_motion_seconds"])
        self.assertFalse(estimate["unverified_motion"])
        path.write_bytes(b"stale")
        self.assertEqual(edits.forecast(self.rev,self.rev)["unverified_motion"],["shot002"])

    def test_forecast_warns_once_for_an_oversized_resting_insert(self):
        name="shot001"
        clip=dict(op="take",item="book",at="desk",before=dict(holders=dict(book="desk")))
        dump(self.rev/"blocking.json",dict(shots=[dict(id=name,physical=clip)]))
        dump(self.rev/"opening-frames.json",dict(shots={name:dict(start_from_layout=True),"end_"+name:{}}))
        take=dict(source="kept",sha256="known")
        dump(self.rev/"take-selection.json",dict(selected={name:0},attempts={name:[take]},plans=["old"]))
        dump(self.rev/"changes.json",dict(shots={name:{"action":"reuse"}}))
        before=dict(scale={"opening":dict(oversize=True)})
        with patch("takefive.reuse.checked_take",return_value=True):
            dump(self.rev/"transfer-review.json",{name:before})
            self.assertEqual(edits.forecast(self.rev,self.rev)["possible_motion"],[name])
            self.assertEqual(edits.forecast(self.rev,self.rev,{name})["possible_motion"],[])
            dump(self.rev/"transfer-review.json",{name:dict(before,scale_retry=dict(used=False))})
            self.assertEqual(edits.forecast(self.rev,self.rev)["possible_motion"],[])

    def test_a_previous_transfer_no_longer_in_the_scene_needs_no_size_check(self):
        name="shot001"
        dump(self.rev/"blocking.json",dict(shots=[dict(id=name)]))
        dump(self.rev/"opening-frames.json",dict(shots={name:{}}))
        dump(self.rev/"transfer-review.json",{name:dict(scale={"opening":dict(oversize=True)})})
        self.assertEqual(edits.pending_scale_checks(self.rev,self.rev),set())

    def test_forecast_counts_new_checks_on_early_speech_but_skips_locked_shots(self):
        name="shot001"
        (self.rev/"kept").mkdir()
        clip=self.rev/"kept"/(name+".mp4")
        clip.write_bytes(b"take")
        speech=dict(frames=37,voiced=27,mouth_lag_frames=-5,peak=.34,zero_lag=-.35,
                    quiet_median=.49,speech_median=.28)
        attempt=dict(source="kept",sha256=checksum(clip),inspection=dict(dialogue=speech))
        takes=dict(selected={name:0},attempts={name:[attempt]},plans=["old"])
        dump(self.rev/"motion.json",dict(shots={name:dict(model="ref2va",locked_camera=True,
            head=3,tail=8,guide=dict(source="same"),speech_retry="Speak.",photo_frames=[0,47])}))
        for action,onset,expected in [("reuse",None,[name]),("keep",None,[]),
                                      ("reuse",2,[]),("reuse",10,[name])]:
            if onset is not None:
                speech["first_voiced"]=onset
            dump(self.rev/"changes.json",dict(shots={name:{"action":action}}))
            dump(self.rev/"take-selection.json",takes)
            forecast=edits.forecast(self.rev,self.rev)
            self.assertEqual(forecast["possible_motion"],expected)
            self.assertFalse(forecast["unverified_motion"])
        # An older release could miss a cue altogether. A verified original
        # and its existing alternate already cover that comparison.
        attempt["source"]="generated"
        with patch("takefive.reuse.checked_take",return_value=clip):
            dump(self.rev/"take-selection.json",takes)
            self.assertEqual(edits.forecast(self.rev,self.rev)["possible_motion"],[name])
            takes["attempts"][name].append(attempt)
            dump(self.rev/"take-selection.json",takes)
            self.assertEqual(edits.forecast(self.rev,self.rev)["possible_motion"],[])

    def test_upgrade_checks_the_previous_eyeline_without_editing_its_report(self):
        import performance
        project=self.base/"new"
        project.mkdir()
        runtime=self.base/"runtime"/"sync"
        runtime.mkdir(parents=True)
        (runtime/"python.exe").touch()
        dump(self.rev/"production.json",{})
        old=self.rev/"visible-faces.json"
        dump(old,{"shot001":{"turn":.2}})
        before=old.read_bytes()
        dump(project/"opening-frames.json",dict(shots={"shot001":{},"shot002":{"import_sha256":"photo"}}))
        def assess(*args,report):
            self.assertTrue(report.is_relative_to(project))
            return {n:{"direction_warning":"wrong direction"} for n in ("shot001","shot002")}
        with patch.object(edits,"ROOT",self.base),patch.object(performance,"check_openings",side_effect=assess) as check:
            self.assertEqual(edits.earlier_eyelines(project,self.rev),{"shot001":"wrong direction"})
            self.assertEqual(before,old.read_bytes())
            dump(old,{"shot001":{"turn":.2,"signed_turn":-.2}})
            self.assertEqual(edits.earlier_eyelines(project,self.rev),{})
            check.assert_called_once()

    def test_rehearsal_does_not_promise_unchanged_clips_are_free(self):
        (self.rev/"take-selection.json").unlink()
        (self.rev/"run.json").unlink()
        dump(self.rev/"changes.json",dict(shots={"shot001":{"action":"reuse","why":[]},
             "shot002":{"action":"edit only","why":["post crop"]},"shot003":{"action":"keep"}}))
        estimate=edits.forecast(self.rev,self.rev)
        self.assertEqual(estimate["possible_motion"],["shot001","shot002"])
        self.assertEqual(estimate["unverified_motion"],estimate["possible_motion"])
        self.assertIn("no verified prior take",estimate["shots"]["shot002"]["why"])
        self.assertEqual(read_json(self.rev/"changes.json")["shots"]["shot001"]["action"],"reuse")
        self.assertIsNone(estimate["prior_motion_seconds"])

    def test_locked_photo_jump_warns_without_replacing_either_import(self):
        from PIL import Image
        a,b = self.base/"a.png",self.base/"b.png"
        Image.new("RGB",(180,320),"navy").save(a)
        Image.new("RGB",(360,640),"white").save(b)
        args = self.change(opening=["hall="+str(a)],ending=["hall="+str(b)],
                           photo_prompt=["hall=Dark walls."],ending_prompt=["hall=Door opens."])
        stills = {"shots":{"shot001":{"prompt":"Hall."},"end_shot001":{"prompt":"Exit."}}}
        motion = {"shots":{"shot001":{"locked_camera":True}}}
        (self.rev/"looks").mkdir()
        edits.apply_pictures(self.rev,args,stills,motion)
        dump(self.rev/"changes.json",{"shots":{"shot001":{"action":"check render cache"}}})
        dump(self.rev/"opening-frames.json",stills)
        dump(self.rev/"motion.json",motion)
        estimate = edits.forecast(self.rev,self.rev)
        self.assertEqual([w["shot"] for w in estimate["photo_warnings"]],["shot001"])
        self.assertIn("Possible jump",estimate["photo_warnings"][0]["issue"])
        self.assertIn("Dark walls.",stills["shots"]["shot001"]["prompt"])
        self.assertIn("Door opens.",stills["shots"]["end_shot001"]["prompt"])
        for name,path in (("shot001",a),("end_shot001",b)):
            self.assertEqual(stills["shots"][name]["import_sha256"],checksum(path))
            self.assertEqual(checksum(self.rev/"looks"/(name+".png")),checksum(path))
        motion["shots"]["shot001"]["locked_camera"]=False
        dump(self.rev/"motion.json",motion)
        self.assertEqual(edits.endpoint_warnings(self.rev),[])

    def test_estimated_partner_rechecked_when_the_actual_photo_arrives(self):
        from PIL import Image
        baseline = self.base/"prior"
        (baseline/"looks").mkdir(parents=True)
        (self.rev/"looks").mkdir()
        Image.new("RGB",(120,200),"white").save(baseline/"looks"/"shot001.png")
        end = self.rev/"looks"/"end_shot001.png"
        image = Image.new("RGB",(120,200),"black")
        image.save(end)
        dump(self.rev/"motion.json",{"shots":{"shot001":{"locked_camera":True}}})
        dump(self.rev/"opening-frames.json",{"shots":{"shot001":{},"end_shot001":{"import_sha256":checksum(end)}}})
        self.assertEqual(edits.endpoint_warnings(self.rev),[])
        self.assertIn("previous photo",edits.endpoint_warnings(self.rev,baseline)[0]["issue"])
        image.paste("white",(5,5,65,105))
        image.save(self.rev/"looks"/"shot001.png")
        self.assertEqual(edits.endpoint_warnings(self.rev,baseline),[])
        self.assertEqual(edits.endpoint_warnings(self.rev),[])
