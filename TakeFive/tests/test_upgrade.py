"""Acceptance checks for editorial changes crossing pipeline boundaries."""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"generation"))
import episodes
from media_cache import content_graph
from takefive.screenplay import screenplay
from takefive.scene_director import direct
from takefive.script import dump
from takefive.reuse import guide_compatible
from takefive.story_audio import write_performances, performance, RATE
from takefive.audio import resample, save_wav, read_wav
import h3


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
    def test_casting_header_resolves_the_saved_voice_and_views_without_cli_flags(self):
        from takefive.casting import save_actor, freeze
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            library = root/"actors"
            (root/"looks").mkdir()
            original = screenplay("Cast Tim (Ryan): Silver hair\nINT. Room\nTim: Please.")
            episodes.cast(original,library,{}, {})
            (root/"looks"/"face_tim.png").write_bytes(b"portrait")
            freeze(root,original,["face_tim"])
            who = save_actor(root,library,"Tim","the-baker")
            args = SimpleNamespace(cast=[],voice=[],library=library,seed=4101)
            story = ("Actor Ben: the-baker\nPortraits: Ben\nWardrobe Ben: Raincoat\n"
                     "INT. Office\nBen: Wait.\n")
            plan,sources = episodes.compile_script(story,args,None)
            person = plan["state"]["people"]["Ben"]
            self.assertEqual((person["actor"],person["wardrobe"],person["appearance"]),(who,"Raincoat","Silver hair"))
            self.assertEqual(set(person["views"]),{"left","right"})
            self.assertEqual(plan["shots"][0]["lines"][0]["voice"],"Ryan")
            self.assertEqual(sources["face_ben"].read_bytes(),b"portrait")
            pinned = story.replace("the-baker",who)
            self.assertEqual(episodes.compile_script(pinned,args,None),(plan,sources))
            args.cast = ["Ben="+who]
            args.voice = ["Ben=Kristin"]
            override,_ = episodes.compile_script(story.replace("the-baker","missing"),args,None)
            self.assertEqual(override["shots"][0]["lines"][0]["voice"],"Kristin")
            args.cast = []
            with self.assertRaisesRegex(ValueError,"list-actors"):
                episodes.compile_script(story.replace("the-baker","missing"),args,None)
            with self.assertRaisesRegex(ValueError,"declares Ben twice"):
                episodes.compile_script("Cast Ben (Kristin): Wrong\n"+story,args,None)

    def test_casting_notes_keep_prose_and_prop_syntax_separate(self):
        from takefive.screenplay import casting_notes, is_screenplay, prose_input
        body = 'Ava takes the @ring. Ava asks, "Who gave it to you?"'
        text = "Actor Ava: the-baker@abcd1234abcd1234\nPortraits: Ava, Tom\nProp ring: Gold\n\n"+body
        self.assertTrue(is_screenplay(text))
        story,assigned,views = casting_notes(text)
        plain,prior = prose_input(story,None)
        self.assertEqual(plain,body)
        self.assertEqual(prior["props"]["ring"]["appearance"],"Gold")
        self.assertEqual(assigned,{"Ava":"the-baker@abcd1234abcd1234"})
        self.assertEqual(views,["Ava","Tom"])
        for bad in ("Actor Ava: ../other","Actor Ava: baker@bad","Actor Ava: a\nActor Ava: b",
                    "INT. Room\nPortraits: all","Portraits: Ava,","Portraits: all, Ava","Portraits: all\nPortraits: Ava"):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                casting_notes(bad)

    def test_script_can_select_staging_and_takes_on_a_drop(self):
        text = ("Cast Ann (Kristin): Red hair\nINT. Office\n[beat:door]\n"
                "Opening seed: 3520274338\nMotion guide: Blender\nAnn: Wait.\n\n"
                "[beat:answer]\nAnn turns back.\nMotion seed: 306\n")
        plan = screenplay(text)
        args = SimpleNamespace(sample=None)
        episodes.bind_shots(plan,args)
        self.assertEqual((args.restage,args.guide,args.retake),
                         (["shot001=3520274338"],["shot001=blender"],["shot002=306"]))
        self.assertTrue(all("production" not in s for s in plan["shots"]))
        trial = SimpleNamespace(sample=None,restage=["door=17"],guide=["door=my.mp4"],keep=["answer"])
        episodes.bind_shots(screenplay(text),trial)
        self.assertEqual((trial.restage,trial.guide,trial.retake),(["shot001=17"],["shot001=my.mp4"],[]))
        natural = SimpleNamespace(sample=None)
        episodes.bind_shots(screenplay(text.replace("guide: Blender","guide: Off")),natural)
        self.assertEqual(natural.guide,["shot001=off"])
        for value in ("Motion seed: 1","Opening seed: -1","Motion guide: arbitrary.mp4","Motion seed: 281474976710656"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                screenplay(text+value)

    def test_sequel_distinguishes_revisions_with_identical_story_state(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            args = SimpleNamespace(cast=[],voice=[],seed=4102,library=root)
            plans = []
            for name in ("abc","def"):
                previous = root/name
                previous.mkdir()
                dump(previous/"continuity.json",screenplay(SCENE)["state"])
                plan,_ = episodes.compile_script("INT. Club\nAl: What did she say?",args,previous)
                plans.append(plan)
            self.assertEqual([p.pop("continued_from") for p in plans],["abc","def"])
            self.assertEqual(plans[0],plans[1])

    def test_checked_in_bakery_direction_is_replayable_with_no_model_or_cache(self):
        folder = ROOT/"examples"/"second-slice"
        args = SimpleNamespace(reuse_direction=folder/"01-direction.json",director_model=None,seed=4101,
                               cast=[],voice=[],library=ROOT)
        with patch("takefive.director.ask",side_effect=AssertionError("Offline replay requested")):
            first,_ = episodes.compile_script((folder/"01.txt").read_text(encoding="utf8"),args,None)
            direct(first,args)
        self.assertEqual(first["scene_direction"]["revised"],[])
        by_beat = {s["beat_id"]:s for s in first["shots"]}
        self.assertEqual(len(by_beat),18)
        self.assertEqual(by_beat["same"]["partner"],"Mara")
        self.assertEqual(by_beat["same"]["lines"][0]["cut_before"],"my wife again.")
        self.assertEqual(by_beat["order"]["props"],{"invitation":"Bakery"})
        self.assertEqual(by_beat["memory"]["lens"],"locked tripod, gaze right")
        with tempfile.TemporaryDirectory() as directory, patch(
                "takefive.director.ask",side_effect=AssertionError("Offline sequel requested")):
            prior = Path(directory)
            dump(prior/"continuity.json",first["state"])
            args.seed,args.reuse_direction = 4102,folder/"02-direction.json"
            second,_ = episodes.compile_script((folder/"02.txt").read_text(encoding="utf8"),args,prior)
            direct(second,args)
        self.assertEqual(second["scene_direction"]["revised"],[])
        for role in ("Mara","Cal","Alice"):
            self.assertEqual(set(second["state"]["people"][role]["views"]),{"left","right"})
        sequel = {s["beat_id"]:s for s in second["shots"]}
        self.assertEqual(len(sequel),18)
        self.assertEqual(sequel["flour"]["partner"],"Cal")
        self.assertEqual(sequel["outside"]["props"],by_beat["order"]["props"])
        self.assertEqual(sequel["consent"]["lines"][0]["cut_before"],"to bring him home.")
        self.assertEqual(sequel["guilt"]["visible"],["Cal"])
        for role in ("Mara","Cal"):
            self.assertEqual(first["state"]["people"][role]["voice"],second["state"]["people"][role]["voice"])

    def test_extension_smooths_only_quiet_unvoiced_edges_and_keeps_exact_clock(self):
        from takefive.extension import blend_room_tone
        left,right = (np.full(2000,x,dtype="<i2").tobytes() for x in (1200,-1200))
        out1,out2,count = blend_room_tone(left,right,[])
        self.assertEqual(count,960)
        self.assertEqual((len(out1),len(out2)),(len(left),len(right)))
        self.assertEqual((left[:-960],right[960:]),(out1[:-960],out2[960:]))
        self.assertLess(abs(np.diff(np.frombuffer(out1+out2,"<i2"))).max(),5)
        events = [dict(at_sample=1000,samples=960),dict(at_sample=2020,samples=800)]
        out1,out2,count = blend_room_tone(left,right,events)
        self.assertEqual(count,40)
        self.assertEqual((left[:-40],right[40:]),(out1[:-40],out2[40:]))
        for edge in [dict(at_sample=1990,samples=10),dict(at_sample=2000,samples=12),dict(at_sample=0)]:
            self.assertEqual(blend_room_tone(left,right,[edge]),(left,right,0))
        loud = np.full(2000,26000,dtype="<i2").tobytes()
        self.assertEqual(blend_room_tone(left,loud,[]),(left,loud,0))

    def test_script_controls_foreground_listener_and_native_speech_with_three_cast(self):
        from steering.episode import stage_plan
        from takefive.casting import cast
        from story_pictures import episode_recipes
        text = ("Cast Al (Ryan): Shaved head\nCast Bo (Kristin): Copper hair\nCast Cy (Ryan): Grey hair\n"
                "Wardrobe Cy: Blue shirt\nINT. Club\nBo sits quietly.\n\n"
                "Camera: shoulder over Cy, locked tripod\nAl: Is this your ring?\n")
        for directed in (False,True):
            plan = screenplay(text)
            cast(plan,ROOT,{}, {})
            if directed:
                direct(plan,SimpleNamespace(reuse_direction=None,director_model=None))
            shot = plan["shots"][1]
            self.assertEqual(shot["visible"],["Al"])
            self.assertEqual((shot["coverage"],shot["foreground"]),("shoulder","Blue shirt"))
            with tempfile.TemporaryDirectory() as tmp,patch("takefive.story_audio.performance",return_value=np.ones(RATE)*.12):
                folder = Path(tmp)
                clock,events = write_performances(plan["shots"],folder,folder/"cache",10)
                self.assertTrue(read_wav(folder/"shot002-camera.wav")[0].any())
            stage = stage_plan(plan,clock,events)["shots"][1]
            self.assertEqual(set(stage["actors"]),{"Al","Cy"})
            self.assertEqual(stage["actors"]["Al"]["face"],"Cy")
            self.assertEqual(stage["actors"]["Cy"]["action"],"listen")
            photos,motion,_ = episode_recipes(plan,clock,events,33,"film",dialogue_model="fl2va")
            self.assertIn("Blue shirt",photos["shots"]["shot002"]["prompt"])
            self.assertIn("only S1 speaks",motion["shots"]["shot002"]["prompt"])
        for wrong in ("Al","Stranger"):
            with self.assertRaisesRegex(ValueError,"known listener"):
                screenplay(text.replace("over Cy","over "+wrong))

    def test_reject_ambiguous_speech_instead_of_silently_omitting_the_guide(self):
        plan = screenplay(SCENE)
        plan["shots"][1]["visible"].append("Bo")
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError,"one speaking face"):
            write_performances(plan["shots"],Path(tmp),Path(tmp)/"cache",1)

    def test_compare_edits_tracks_actual_picture_after_insertion(self):
        from takefive.review import compare_edits
        with tempfile.TemporaryDirectory() as tmp:
            first,second = Path(tmp)/"first",Path(tmp)/"second"
            for p,beats,clips in [(first,["fly","land"],["a","b"]),(second,["wait","fly","land"],["c","a","d"])]:
                p.mkdir()
                shots = [dict(id=f"shot{i:03}",beat_id=b) for i,b in enumerate(beats,1)]
                dump(p/"scene.json",dict(shots=shots))
                dump(p/"run.json",dict(edit_sha256=dict(zip([s["id"] for s in shots],clips))))
            delta = compare_edits(first,second)
            self.assertEqual(delta["renumbered"],dict(shot001="shot002"))
            self.assertEqual(delta["changed"],["shot003"])
            self.assertEqual(delta["added"],["shot001"])

    def test_sequel_checks_actual_predecessor_and_visible_wardrobe(self):
        from takefive.review import compare_edits
        with tempfile.TemporaryDirectory() as tmp:
            first,second = Path(tmp)/"e01"/"a",Path(tmp)/"e02"/"b"
            for p in (first,second):
                p.mkdir(parents=True)
                dump(p/"run.json",dict(previous="a"))
                dump(p/"scene.json",dict(shots=[dict(id="shot001",visible=["A"],wardrobe=dict(A="blue"),
                     place="Cafe",props={"book":"A"},lines=[])]))
                dump(p/"opening-takes.json",dict(shot001=dict(references={"set_cafe":"d","blocking_shot001":"b"})))
                dump(p/"continuity.json",dict(people=dict(A=dict(voice="Ryan",portrait="face_a",wardrobe="red")),
                     props={"book":{}},places={"Cafe":{}},references=dict(face_a="c",set_cafe="d",prop_book="e")))
            delta = compare_edits(first,second)
            self.assertEqual(delta["review_changes"],["A wardrobe"])
            self.assertEqual(delta["matched"],["A portrait","A voice","Cafe set","@book"])
            self.assertEqual(delta["opening_images"],dict(reused=["set_cafe"],added=[]))
            dump(second/"opening-takes.json",dict(shot001=dict(references={"set_cafe":"other"})))
            with self.assertRaisesRegex(ValueError,"recorded set_cafe"):
                compare_edits(first,second)
            dump(second/"run.json",dict(previous="other"))
            with self.assertRaisesRegex(ValueError,"did not continue"):
                compare_edits(first,second)

    def test_actor_angles_are_verified_and_follow_recasting(self):
        from PIL import Image
        from takefive.casting import assign_views, cast, save_actor, load_actor, freeze
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            looks = root/"looks"
            looks.mkdir()
            library = root/"library"
            plan = screenplay("Cast Al (Ryan): Short hair\nINT. Bar\nAl: One please.")
            sources = cast(plan,library,{}, {})
            assign_views(plan,sources,["all"],{})
            for name,color in zip(("face_al","angle_al_left","angle_al_right"),("red","green","blue")):
                Image.new("RGB",(20,20),color).save(looks/(name+".png"))
            freeze(root,plan,["face_al","angle_al_left","angle_al_right"])
            who = save_actor(root,library,"Al","the-baker")
            other = screenplay("Cast Tom (Kristin): Blonde hair\nINT. Bus\nTom: Stop!")
            linked = cast(other,library,{"Tom":who},{})
            self.assertEqual(set(linked),{"face_tom","angle_tom_left","angle_tom_right"})
            self.assertEqual(other["state"]["people"]["Tom"]["views"]["left"],"angle_tom_left")
            with self.assertRaises(ValueError):
                assign_views(other,linked,[],{"Tom.front":looks/"face_al.png"})
            assign_views(other,linked,[],{"Tom.left":looks/"face_al.png"})
            self.assertEqual(linked["angle_tom_left"],(looks/"face_al.png").resolve())
            linked["angle_tom_right"].write_bytes(b"damage")
            with self.assertRaisesRegex(ValueError,"changed reference"):
                load_actor(library,who)

    def test_portraits_follow_projected_face_with_neutral_fallback(self):
        from takefive.casting import assign_views, cast, camera_view
        from story_pictures import episode_recipes
        plan = screenplay("Cast Al (Ryan): Bald\nWardrobe Al: Blue suit\nINT. Bar\nAl: Sir?")
        sources = cast(plan,ROOT,{}, {})
        assign_views(plan,sources,["Al"],{})
        person = plan["state"]["people"]["Al"]
        self.assertEqual([camera_view(person,{"yaw_deg":yaw}) for yaw in (13,28,-40,180)],
                         ["front","left","right","front"])
        timing = dict(starts=[0],lengths=[48])
        projection = {"shot001":{"projection":[{"people":{"Al":{"yaw_deg":-23}}}]}}
        stills,motion,assets = episode_recipes(plan,timing,[],12,"test",projections=projection)
        key = next(k for k in assets if k.startswith("look_al_right_"))
        self.assertIn(key,stills["shots"]["shot001"]["references"])
        self.assertEqual(stills["shots"][key]["references"][0],"angle_al_right")
        self.assertIn(key,motion["cast_crops"])

    def test_keep_uses_named_beat_and_checks_content(self):
        from takefive.reuse import keep_from
        from takefive.finishing import checksum
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            film = screenplay(SCENE)
            dump(folder/"director.json",film)
            clip = folder/"kept"/"shot003.mp4"
            clip.parent.mkdir()
            clip.write_bytes(b"selected bytes")
            receipt = dict(plans=["unused"],selected={"shot003":0},
                           attempts={"shot003":[dict(sha256=checksum(clip),source="kept")]})
            dump(folder/"take-selection.json",receipt)
            moved = screenplay(SCENE.replace("INT. Club","INT. Club\nCamera: insert\nA bell.\n"))
            (folder/"voices").mkdir()
            voice=folder/"voices"/"shot003-l1.wav"
            voice.write_bytes(b"original")
            pin=keep_from(folder,moved,["shot004"])["shot004"]
            self.assertEqual(pin["clip"],clip.resolve())
            self.assertEqual(pin["voices"],{"shot004-l1":voice.resolve()})
            dump(folder/"run.json",dict(voice_sha256={"shot003-l1":checksum(voice)}))
            voice.write_bytes(b"unexpected")
            with self.assertRaisesRegex(ValueError,"recording"):
                keep_from(folder,moved,["shot004"])
            voice.write_bytes(b"original")
            for changed in ("Copper hair","Ask his wife."):
                with self.assertRaisesRegex(ValueError,"changed"):
                    keep_from(folder,screenplay(SCENE.replace(changed,"Something different.")),["shot003"])
            clip.write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"Cannot verify"):
                keep_from(folder,moved,["shot004"])
            receipt["selected"]["shot003"] = -1
            dump(folder/"take-selection.json",receipt)
            with self.assertRaisesRegex(ValueError,"Missing selected"):
                keep_from(folder,moved,["shot004"])

    def test_kept_hand_insert_depends_on_both_sleeves_and_their_actors(self):
        from copy import deepcopy
        from takefive.reuse import keep_from
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            state=dict(places={"Lounge":dict(appearance="Small room")},people={
                "A":dict(appearance="Ada"),"B":dict(appearance="Bo")},props={})
            saved=dict(state=state,shots=[dict(id="shot002",visible=[],camera="insert",interval="pass",
                       costumes=dict(A="White",B="Red"),place="Lounge",lines=[],props={})],
                       production=dict(intervals=[dict(id="pass",op="give",actor="A",target="B")]))
            from takefive.script import dump
            dump(root/"director.json",saved)
            dump(root/"take-selection.json",{})
            for field in ("costume","performer"):
                edited=deepcopy(saved)
                if field=="costume":
                    edited["shots"][0]["costumes"]["B"]="Green"
                else:
                    edited["state"]["people"]["A"]["actor"]="new"
                with self.assertRaisesRegex(ValueError,"cast or wardrobe.*forget-edit keep=shot002"):
                    keep_from(root,edited,["shot002"])

    def test_keep_rejects_changed_audio_length_and_resolution(self):
        from takefive.reuse import stage_kept
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp)
            new = old/"new"
            new.mkdir()
            plan = dict(shots=[dict(id="shot001")])
            dump(old/"scene.json",plan)
            dump(old/"opening-takes.json",{})
            dump(old/"render.json",dict(width=360,height=640,timing={"lengths":[24]}))
            for root in (old,new):
                (root/"shot001-camera.wav").write_bytes(root.name.encode())
            for width,frames in ((576,24),(360,14),(360,24)):
                dump(new/"render.json",dict(width=width,height=640))
                with self.assertRaisesRegex(ValueError,"recording"):
                    stage_kept(new,{"shot001":dict(old="shot001",previous=old)},{"lengths":[frames]},plan)

    def test_editor_can_choose_specific_older_revisions_by_beat(self):
        plan = screenplay(SCENE)
        def bound(keep):
            args = SimpleNamespace(keep=keep,sample=None)
            episodes.bind_shots(plan,args)
            return args.keep_sources
        self.assertEqual(bound(["reply@abcdef1234567890","shot001"]),
                         {"shot003":"abcdef1234567890","shot001":""})
        for bad in [["reply@../other"],["reply","shot003@abcdef1234567890"],["reply@"]]:
            with self.assertRaisesRegex(ValueError,"--keep"):
                bound(bad)

    def test_director_trims_only_the_default_silent_prose_insert(self):
        from takefive.scene_director import shot_list
        plan = screenplay("""Cast Lea (Kristin): Short curls
Prop note: A sealed blue envelope
INT. Kitchen
Lea: This is yours.

Camera: insert
The @note lies flat on the counter.
Hold: 5
""")
        def length(classic=False,**settings):
            cut = deepcopy(plan)
            insert = cut["shots"][1]
            insert.update(settings)
            notes = direct(cut,SimpleNamespace(reuse_direction=None,director_model=None,classic_timing=classic))
            if insert["seconds"]==2:
                self.assertIn(" / same ",shot_list(cut))
                self.assertIn("opening photograph",notes[insert["id"]]["ending"])
                self.assertEqual(insert["end_frame_note"],"same")
                self.assertEqual(insert["lens"],"locked tripod")
                episodes.cast(cut,ROOT,{}, {})
                timing = dict(starts=[0,60],lengths=[60,48])
                motion = episodes.episode_recipes(cut,timing,[],5,"drama")[1]["shots"][insert["id"]]
                self.assertEqual(motion["photo_frames"],[0,47])
                self.assertTrue(motion["locked_camera"])
                self.assertNotIn("breathing",motion["prompt"])
            return insert["seconds"]
        self.assertEqual(length(),5)
        self.assertEqual(length(planned_duration=True),2)
        self.assertEqual(length(planned_duration=True,classic=True),5)
        self.assertEqual(length(planned_duration=True,seconds=8),8)
        self.assertEqual(length(planned_duration=True,cue="bell"),5)
        self.assertEqual(length(planned_duration=True,action="A hand slides the note across the counter."),5)
        self.assertEqual(length(planned_duration=True,stage_direction="The note lies still for five seconds."),5)
        self.assertEqual(length(planned_duration=True,stage_direction="The note lies still until a hand lifts it."),5)
        self.assertEqual(length(planned_duration=True,stage_direction="The camera pans to a note lying flat."),5)
        self.assertEqual(length(planned_duration=True,lens="slow push in"),5)
        self.assertEqual(length(planned_duration=True,lines=[dict(plan["shots"][0]["lines"][0],mode="offscreen")]),5)

    def test_reframed_single_uses_the_same_wall_as_a_later_closeup(self):
        from takefive.director import reverse_views
        from story_pictures import episode_recipes
        plan = screenplay(SCENE)
        _,opening,reverse,returning,other = plan["shots"]
        # A prose draft can start wide on a single speaker. The director
        # narrows it after a reverse wall has already been designed.
        opening["camera"] = "wide"
        returning.update(camera="close",camera_lock=True)
        with patch("takefive.director.ask",return_value=dict(
                wall="Pale blue",landmark="Clock",lighting="Morning sun")) as planner:
            reverse_views(plan,5,ROOT,use_planner=True)
        self.assertEqual(planner.call_count,1)
        self.assertIsNone(opening["view"])
        self.assertIn("Clock",returning["view"])
        direct(plan,SimpleNamespace(reuse_direction=None,director_model=None))
        self.assertIn(opening["camera"],("close","medium"))
        self.assertEqual(opening["view"],returning["view"])
        self.assertTrue(opening["countershot"])
        self.assertEqual(reverse["view"],other["view"])
        self.assertNotEqual(opening["view"],reverse["view"])
        episodes.cast(plan,ROOT,{}, {})
        timing = dict(starts=[0,48,96,144,192],lengths=[48]*5)
        photos = episode_recipes(plan,timing,[],5,"drama")[0]["shots"]
        wall = photos[opening["id"]]["references"][0]
        self.assertEqual(wall,photos[returning["id"]]["references"][0])
        self.assertIn("Clock",photos[wall]["prompt"])
        self.assertNotEqual(wall,photos[reverse["id"]]["references"][0])

    def test_local_model_can_only_write_changed_beats(self):
        from takefive.scene_director import specification
        args = SimpleNamespace(reuse_direction=None,director_model="local",seed=5)
        first = screenplay(SCENE)
        rules = specification(first)[2]
        visited = []
        def ask(skill,user,schema,seed,cache,tokens,validate):
            keys = list(schema["properties"])
            visited.append(keys)
            answer = {k:dict(rules[k],reason="Motivated by the visitor.") for k in keys}
            validate(answer)
            return answer
        with tempfile.TemporaryDirectory() as temp,patch("takefive.director.ask",side_effect=ask):
            direct(first,args)
            self.assertEqual(len(visited[0]),len(first["shots"]))
            args.reuse_direction = Path(temp)/"director.json"
            dump(args.reuse_direction,first)
            args.reuse_unchanged = True
            direct(screenplay(SCENE),args)
            self.assertEqual(len(visited),1)
            changed = screenplay(SCENE.replace("Cy walks inside.","Cy waits upstairs."))
            direct(changed,args)
            self.assertEqual(visited[-1],["shot001"])
            self.assertEqual(changed["scene_direction"]["decisions"]["shot003"],first["scene_direction"]["decisions"]["shot003"])

    def test_local_pose_cannot_contradict_speaking_singles_or_written_end(self):
        from takefive.scene_director import specification
        scene = screenplay(SCENE.replace("Bo: Ask his wife.","Bo: Ask his wife.\nEnd frame: Bo looks up."))
        rows = specification(scene)[2]
        def model(skill,user,schema,seed,cache,tokens,validate):
            for k in ("shot001","shot002"):
                rows[k].update(end="pose",ending="Al grabs her shoulder.")
            validate(rows)
            return rows
        with patch("takefive.director.ask",side_effect=model):
            notes = direct(scene,SimpleNamespace(reuse_direction=None,director_model="local",seed=2))
        self.assertEqual(scene["shots"][1]["end_frame_note"],"free")
        self.assertNotIn("grabs",notes["shot002"]["ending"])
        self.assertEqual(scene["shots"][2]["end_frame_note"],"Bo looks up.")
        self.assertIn("Cy walks inside",notes["shot001"]["ending"])
        self.assertNotIn("grabs",notes["shot001"]["ending"])

    def test_gpu_planner_setting_is_scoped(self):
        from takefive.director import LAYERS,acceleration
        with acceleration(99):
            self.assertEqual(LAYERS.get(),99)
        self.assertEqual(LAYERS.get(),0)
        with self.assertRaises(ValueError),acceleration(-1):
            self.fail()

    def test_local_review_escapes_script_and_never_links_a_different_take(self):
        from takefive.dailies import write,raw_take
        from takefive.finishing import checksum
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            plan = screenplay("Title: <script>bad()</script>\nCast May (Kristin): Black hair\nINT. Bar\n[beat:truth]\nMay: It's <mine>!")
            dump(folder/"director.json",plan)
            dump(folder/"scene.json",plan)
            dump(folder/"render.json",{"timing":{"starts":[0],"lengths":[24],"frames":24}})
            (folder/"film.mp4").write_bytes(b"stub")
            page = write(folder).read_text(encoding="utf8")
            self.assertNotIn("<script>bad()",page)
            self.assertIn("&lt;mine&gt;",page)
            self.assertIn("--retake truth=",page)
            self.assertNotIn("--keep truth@",page)
            self.assertNotIn("Cast someone in a new show",page)
            page = write(folder,selectors={"May":"the-baker@abcd1234abcd1234"}).read_text(encoding="utf8")
            self.assertIn("<code>Actor May: the-baker@abcd1234abcd1234</code>",page)
            plan["shots"][0]["planned_duration"] = True
            dump(folder/"scene.json",plan)
            dump(folder/"motion.json",{"shots":{"shot001":{"model":"ref2va"}}})
            take = dict(model="fl2va",seed=66,source="cache",seconds=0,sha256="stub")
            dump(folder/"take-selection.json",dict(selected={"shot001":0},attempts={"shot001":[take]}))
            prose = write(folder).read_text(encoding="utf8")
            self.assertIn("fl2va",prose)
            self.assertNotIn("Motion seed:",prose)
            self.assertIn("--guide truth=off",prose)
            outside = folder/"accepted/picture/shot001.mp4"
            outside.parent.mkdir(parents=True)
            outside.write_bytes(b"take")
            self.assertIsNone(raw_take({"plans":[str(folder/"plan.json")]},0,"shot001",checksum(outside)))

    def test_review_reports_ambiguous_mouth_tracking_and_zoom(self):
        from takefive.dailies import evidence
        shot = dict(visible=["Eli"],lines=[{"mode":"onscreen"}])
        facts,flags = evidence(dict(dialogue=dict(multiple_faces=12,mouth_lag_frames=-6,peak=.73),
                                    camera=dict(inspect="movement in locked shot")),shot)
        self.assertIn("check extra face",flags)
        self.assertIn("movement in locked shot",flags)
        self.assertIn("watch sync",flags)

    def test_conservative_second_take_preserves_good_motion(self):
        from inspect_take import concerns, defects, rank
        clean = dict(black=False,frozen=False,possible_cuts=[])
        uncertain = dict(clean,dialogue=dict(voiced=30,peak=.58,zero_lag=.54,mouth_lag_frames=-6))
        self.assertEqual(concerns(uncertain),[])
        lag = dict(clean,dialogue=dict(voiced=35,peak=.78,zero_lag=.05,mouth_lag_frames=6))
        self.assertEqual(concerns(lag),["speech timing"])
        bridge = dict(clean,dialogue=dict(voiced=18,peak=.679,zero_lag=.255,mouth_lag_frames=-7))
        self.assertEqual(concerns(bridge),["speech timing"])
        bridge["dialogue"]["voiced"] = 8
        self.assertFalse(concerns(bridge))
        zoom = dict(clean,camera={"max":1.23,"corner_delta_p90":25,"inspect":"movement"})
        self.assertLess(rank(clean),rank(zoom))
        self.assertLess(rank(zoom),rank(dict(clean,frozen=True)))
        self.assertFalse(any(defects(zoom)))

    def test_retry_selects_less_drift_when_both_locked_inserts_move(self):
        from inspect_take import rank
        def take(low,high,corner,locked=True):
            camera = dict(min=low,max=high,corner_delta_p90=corner)
            if locked:
                camera["inspect"] = "movement in locked shot"
            return dict(black=False,frozen=False,possible_cuts=[],camera=camera)
        first = take(.999,2.183,104.7)
        second = take(.978,1.147,22.3)
        self.assertLess(rank(second),rank(first))
        self.assertLess(rank(second),rank(take(.73,1.,25)))
        self.assertFalse(any(rank(take(1.,1.08,22))))
        self.assertFalse(any(rank(take(1.,2.183,104.7,False))))
        self.assertLess(rank(first),rank(dict(second,dialogue={"speech_warning":"no movement"})))

    def test_anchoring_a_prop_changes_only_its_direction_but_a_new_action_reaches_neighbors(self):
        from takefive.scene_director import specification, beat_dependencies
        script = """Cast Mara (Kristin): Short curls
Cast Cal (Ryan): Black hair
Location Bakery: A counter
Prop invitation: Blue envelope
INT. Bakery
Cal: What order?

Camera: insert, locked tripod
The @invitation lies flat on the counter.
Mara (off): Yours.
End frame: free

Mara: I saw it.
"""
        def keys(text):
            plan = screenplay(text)
            scene,schema,_ = specification(plan)
            return beat_dependencies(plan,scene,schema)
        before = keys(script)
        anchor = keys(script.replace("frame: free","frame: same"))
        moved = keys(script.replace("lies flat","slides"))
        self.assertEqual([k for k in before if before[k]!=anchor[k]],["shot002"])
        self.assertTrue(all(before[k]!=moved[k] for k in before))

    def test_locked_listener_keeps_coverage_when_the_preceding_confession_changes(self):
        from takefive.scene_director import revise_saved
        old = dict(coverage="angled")
        saved = dict(dependencies=dict(shot001="a",shot002="b"),beats=dict(shot001="truth",shot002="reaction"),
                     decisions=dict(shot001=old,shot002=old))
        schema = dict(properties={k:dict(properties=dict(coverage=dict(enum=["tight","angled"])))
                                  for k in ("shot002","shot003")})
        next_rows = dict.fromkeys(schema["properties"],dict(coverage="tight"))
        data,changed = revise_saved(saved,dict(shot002="c",shot003="d"),schema,next_rows,
                                    dict(shot002="truth",shot003="reaction"),locked=["shot003"])
        self.assertEqual(changed,["shot002"])
        self.assertEqual(data["shot003"],old)
        self.assertEqual(data["shot002"]["coverage"],"tight")

    def test_rooms_and_physical_scale_survive_continuation(self):
        from steering.episode import stage_plan
        scene = screenplay("Location Room: Old hotel\nKit Room: bedroom\nProp case: A suitcase\nSize @case: 34 x 9.5 x 50 cm\nINT. Room\nThe @case lies flat.")
        next_plan = screenplay("INT. Room\nThe @case lies flat.\n\nEXT. Market\nEmpty street.",scene["state"])
        stage = stage_plan(next_plan,{"starts":[0,48],"lengths":[48,48]},[])
        self.assertEqual(stage["sets"]["Room"]["kit"],"bedroom")
        self.assertEqual(stage["sets"]["Market"]["kind"],"street")
        self.assertEqual(stage["props"]["case"]["size_cm"],[34,9.5,50])
        for bad in ("Kit Room: kitchen","Kit Missing: office","Size case: 22x0x9 cm","Size case: 2 x 3 x 4 cm"):
            with self.assertRaises(ValueError):
                screenplay(bad+"\nINT. Room\nThat.",scene["state"])

    def test_third_actor_uses_free_mark_and_script_cuff(self):
        from steering.episode import stage_plan
        from takefive.casting import cast
        from story_pictures import episode_recipes,match_blocking
        script = ("Cast Al (Ryan): Bald\nCast Cy (Ryan): Grey hair\nCast Bo (Kristin): Brown skin\n"
                  "Location Suite: Hotel bedroom\nWardrobe Bo: Cobalt dress\nProp note: A folded note\n"
                  "INT. Suite\nAl: Hi.\n\nBo: Listen.\n\nCamera: insert\nBo slides @note across to Al.\n\n"
                  "EXT. Platform\nCy waits.")
        plan = screenplay(script)
        cast(plan,ROOT,{}, {})
        direct(plan,SimpleNamespace(reuse_direction=None,director_model=None))
        timing = {"starts":[0,48,96,144],"lengths":[48]*4}
        stage = stage_plan(plan,timing,[])
        a,b,c,d = stage["shots"]
        self.assertEqual((a["actors"]["Al"]["from"],a["actors"]["Bo"]["from"]),("staff","work"))
        self.assertEqual(b["actors"]["Bo"]["from"],"carry")
        self.assertEqual(stage["sets"]["Suite"]["kit"],"bedroom")
        self.assertEqual(stage["sets"]["Platform"]["kit"],"street")
        self.assertEqual(c["cuffs"]["Bo"],dict(coat="235DB5",skin="855444"))
        photos,motion,_ = episode_recipes(plan,timing,[],33,"film")
        with tempfile.TemporaryDirectory() as tmp,patch("story_pictures.subprocess.run"):
            path = Path(tmp)
            (path/"blocking").mkdir()
            dump(path/"blocking"/"guides.json",{"shots":{s["id"]:{"picture":"g"} for s in plan["shots"]}})
            match_blocking(path,stage,photos)
            self.assertIn("flat oak",photos["shots"]["shot003"]["prompt"])
            self.assertIn("blocking_shot004",photos["shots"]["shot004"]["references"])

    def test_word_alignment_falls_back_on_invalid_alias_or_endpoints(self):
        from takefive.alignment import boundary
        line = dict(text="You held my hand.",cut_before="my hand.")
        self.assertEqual(boundary(line,[0,7680,15360,25920],60231),15360)
        for words in ([0,14000],[0,1000,1200,36000],[0,18000,60000,60100]):
            self.assertIsNone(boundary(line,words,60231))

    def test_forced_word_timing_keeps_the_listener_silent(self):
        plan = screenplay("Cast May (Kristin): Dark hair\nCast Ren (Ryan): Bald\nINT. Shop\nMay: You held [cut] my hand.\n\nRen nods.")
        with tempfile.TemporaryDirectory() as tmp,patch("takefive.alignment.align",return_value={"shot001-l1":[0,7680,15360,25920]}),patch("takefive.story_audio.performance",return_value=np.ones(RATE)*.12):
            folder = Path(tmp)
            clock,events = write_performances(plan["shots"],folder,folder/"cache",10,align_words=True)
            self.assertEqual(events[0]["cut_method"],"whisper")
            self.assertEqual(events[0]["at_sample"]+15360,clock["starts"][1]*2000)
            self.assertFalse(read_wav(folder/"shot002-camera.wav")[0].any())
            from story_pictures import episode_recipes
            from takefive.casting import cast
            cast(plan,ROOT,{}, {})
            plan["shots"][0]["speech_handles"] = True
            for guided in ([],["shot001"]):
                _,motion,_ = episode_recipes(plan,clock,events,10,"cinema",True,
                                            dialogue_model="fl2va",guided=guided)
                first = motion["shots"]["shot001"]
                stop = (clock["lengths"][0]+first["head"])/24
                self.assertEqual(first["tail"],8)
                for prompt in (first["prompt"],first["speech_retry"]):
                    self.assertIn(f"-{stop:.2f}] S1 speaks",prompt)
                    self.assertIn("You held </d>",prompt)
                    self.assertNotIn("my hand.",prompt)
                self.assertEqual(events[0]["samples"],RATE)

    def test_native_short_reply_uses_recording_clock_and_respects_hold(self):
        plan = screenplay("Cast Itzel (Kristin): Grey hair\nEXT. Garden\nItzel: What?\n\nHold: 3.0\nItzel: Wait.")
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            raw = np.zeros(RATE*2)
            raw[RATE//2:RATE] = .2
            save_wav(folder/"reply.wav",raw)
            records = {s["lines"][0]["id"]:folder/"reply.wav" for s in plan["shots"]}
            timing,events = write_performances(plan["shots"],folder,folder/"cache",1,records)
            self.assertTrue(events[0]["exterior"])
            self.assertLess(timing["lengths"][0],48)
            self.assertEqual(timing["lengths"][1],72)
            self.assertAlmostEqual(events[0]["samples"]/RATE,.66,places=2)
            signal,_ = read_wav(folder/"shot001-camera.wav")
            self.assertGreater(signal.max(),.1)

    def test_resample_rejects_aliasing(self):
        t = np.arange(96000)/96000
        self.assertLess(np.std(resample(np.sin(2*np.pi*35000*t),96000)),.01)

    def test_kokoro_pace_and_reuse(self):
        from takefive.voices import studio
        with tempfile.TemporaryDirectory() as temp,patch("takefive.voices.signature",return_value=["a"]),patch("takefive.voices.server") as server:
            folder = Path(temp)
            save_wav(folder/"sample.wav",np.ones(24000)*.2,24000)
            synth = server.return_value.__enter__.return_value
            synth.return_value = (folder/"sample.wav").read_bytes()
            with studio() as session:
                for tone in ("slow","slow","quick"):
                    samples = performance(dict(text="Where?",voice="af_heart",tone=tone),folder,None,session)
                    self.assertEqual(len(samples),RATE)
            self.assertEqual(synth.call_count,2)
            self.assertLess(synth.call_args_list[0].args[2],synth.call_args_list[1].args[2])

    def test_locked_line_keeps_its_dry_voice_when_the_synth_changes(self):
        from takefive import voices
        from takefive.script import digest
        with tempfile.TemporaryDirectory() as tmp,patch.object(voices,"signature",return_value=["a"]), \
                patch.object(voices,"server") as server:
            root=Path(tmp)
            cache=root/"cache"
            original=root/"old"
            new=root/"new"
            cache.mkdir()
            original.mkdir()
            new.mkdir()
            shot=screenplay(SCENE)["shots"][2]
            line=shot["lines"][0]
            line.update(text="I know.",voice="af_heart")
            name=line["id"]
            raw=cache/(digest("kokoro-1",["a"],line["voice"],line["text"],1.)+".wav")
            save_wav(raw,.53*np.sin(np.arange(18000)*.06))
            with patch.object(voices,"kokoro_text",side_effect=lambda value:value):
                clock,events=write_performances([shot],original,cache,1)
            keep={name:original/"voices"/(name+".wav")}
            for cached in (True,False):
                if not cached:
                    raw.unlink()
                result=write_performances([shot],new,cache,1,kept_voices=keep)
                self.assertEqual(result,(clock,events))
                for f in ("voices/"+name+".wav",shot["id"]+"-camera.wav"):
                    self.assertEqual((original/f).read_bytes(),(new/f).read_bytes())
                if cached:
                    self.assertEqual((original/"mix.wav").read_bytes(),(new/"mix.wav").read_bytes())
            server.assert_not_called()
            # A newly supplied performance must reach the normal compatibility check.
            replacement=root/"replacement.wav"
            save_wav(replacement,.4*np.sin(np.arange(9200)*.08))
            write_performances([shot],new,cache,1,{name:replacement},kept_voices=keep)
            self.assertNotEqual((original/"voices"/(name+".wav")).read_bytes(),
                                (new/"voices"/(name+".wav")).read_bytes())

    def test_kokoro_pronounces_sentence_initial_i_without_changing_the_script(self):
        from takefive import voices
        from takefive.studio_data import audition
        from takefive.script import digest
        raw="I saw it. I sent it. “I thought so.”"
        spoken="i saw it. i sent it. “i thought so.”"
        self.assertEqual(voices.kokoro_text(raw),spoken)
        for original in ("I'm ready. I’ve arrived.", "No, I still have it.", "Read Act I again.",
                         "Which letter? I.", "I, too, remember.", "In the hall. Idle gossip."):
            self.assertEqual(voices.kokoro_text(original),original)
        with tempfile.TemporaryDirectory() as temp,patch.object(voices,"signature",return_value=["a"]), \
                patch.object(voices,"server") as server:
            folder=Path(temp)
            save_wav(folder/"clip.wav",np.ones(24000)*.2,24000)
            voice="af_sarah"
            old=folder/(digest(raw,voice,["a"])+".wav")
            old.write_bytes(b"old uncorrected audition")
            synth=server.return_value.__enter__.return_value
            synth.return_value=(folder/"clip.wav").read_bytes()
            line=dict(text=raw,voice=voice,tone="")
            sample=audition(line,folder)
            self.assertNotEqual(sample,old)
            with voices.studio() as speak:
                performance(line,folder,None,speak)
            synth.assert_called_once_with(voice,spoken,1.)
            self.assertEqual(line["text"],raw)
            self.assertEqual(old.read_bytes(),b"old uncorrected audition")

    def test_batch_order_does_not_change_edit_order(self):
        shots = {"a":{},"b":{"model":"fl2va"},"c":{"model":"ref2va"},"d":{"model":"fl2va"}}
        self.assertEqual(h3.batch_order({"shots":shots},list(shots)),["b","d","a","c"])
        self.assertEqual(list(shots),list("abcd"))

    def test_engine_reused_only_with_identical_sources(self):
        with patch.object(h3,"private_engine") as engine,h3.RenderSession() as session:
            for voice in ("one","one","changed"):
                session.acquire({},ROOT,ROOT,ROOT,{"shots":{"x":{"media":{"voice":voice}}}})
            self.assertEqual(engine.call_count,2)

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
