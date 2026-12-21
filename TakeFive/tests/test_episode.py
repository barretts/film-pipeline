"""The text -> clocks -> prompt -> H3 path without a model in the test runner."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"generation"))
import h3
from takefive.director import draft, hand_props, reverse_views
from takefive.review import check_dialogue, costs, prop_cuts, prop_sheet
from story_pictures import episode_recipes, tripod_direction
from takefive.audio import save_wav,read_wav
from takefive.casting import cast, read_json
from takefive.screenplay import screenplay, from_draft, prose_input
from takefive.script import dump
from takefive.story_audio import write_performances, RATE, FRAME
from takefive.reuse import changes, check_openings, compare


class EpisodeTests(unittest.TestCase):
    def test_prop_review_checks_reference_at_the_cut_not_only_in_the_final_state(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            scene = {"shots":[{"id":"s1","props":{}},{"id":"s2","place":"Lobby","props":{"key":"June"}}]}
            timing = {"starts":[0,48],"lengths":[48,20]}
            state = {"references":{"prop_key":"c"*64},"props":{"key":{"owner":"Corridor"}}}
            dump(root/"opening-takes.json",{"s2":{"references":state["references"]}})
            info = prop_cuts(root,scene,timing,state,"key")
            self.assertEqual(info["cuts"],[dict(shot="s2",frame=58,holder="June",location="Lobby")])
            with self.assertRaisesRegex(ValueError,"No shots"):
                prop_cuts(root,scene,timing,state,"ring")
            dump(root/"opening-takes.json",{"s2":{"references":{"prop_key":"d"*64}}})
            with self.assertRaisesRegex(ValueError,"s2 has no matching"):
                prop_cuts(root,scene,timing,state,"key")
            with self.assertRaisesRegex(ValueError,"reference changed"):
                prop_sheet([root,root],[{"prop":info},{"prop":dict(info,reference_sha256="d"*64)}],root/"proof.jpg")

    def test_legacy_photo_cost_requires_matching_image_bytes(self):
        from takefive.script import digest
        from takefive.review import legacy_photo_cost
        from takefive.finishing import checksum
        with tempfile.TemporaryDirectory() as folder:
            new = Path(folder)/"new"
            new.mkdir()
            dump(new/"graph.json",dict(graph={"1":"test"},references={}))
            old = Path(folder)/digest({"1":"test"},{})[:18]
            photo = old/"accepted"/"look"/"first.png"
            photo.parent.mkdir(parents=True)
            photo.write_bytes(b"first photo")
            dump(old/"cost.json",{"seconds":3.8})
            self.assertEqual(legacy_photo_cost(new,checksum(photo)),3.8)
            self.assertIsNone(legacy_photo_cost(new,"bad"))

    def test_selected_job_costs_use_accepted_take_and_are_separate_from_warm_run(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            cache = root/("a"*64)
            cache.mkdir()
            dump(cache/"cost.json", {"seconds":81.4})
            dump(root/"opening-takes.json", {"shot":{"key":"b"*64, "seconds":7.1}})
            dump(root/"take-selection.json", {
                "selected":{"shot":1}, "attempts":{"shot":[
                    {"source":"generated", "seconds":44.2},
                    {"source":"job", "graph_key":cache.name, "seconds":0}]}})
            dump(root/"performances.json", {"shot":{"action":"reused","seconds":5.8},
                                            "listener":{"action":"original"}})
            run = {"frames_seconds":.1,"motion_seconds":.6,"performance_seconds":.1,"gpu_board_wh":.002}
            result = costs(root,run,{"seconds":3.4},motion=root)
            self.assertEqual(result["selected_job_seconds"],{"stills":7.1,"motion":81.4,"speech":5.8})
            self.assertEqual((result["motion_reused"],result["run_stage_seconds"],result["run_board_wh"],
                              result["export_seconds"]),(1,.8,.002,3.4))
            missing = costs(root,{},motion=root/"empty")
            self.assertEqual(missing["missing_job_times"],["motion/shot"])
            self.assertIsNone(missing["selected_job_seconds"]["motion"])
            self.assertIsNone(missing["run_stage_seconds"])
            self.assertIsNone(missing["run_board_wh"])

    def test_interrupted_and_completed_stages_count_once_without_guessing_missing_energy(self):
        from takefive import studio_data
        from takefive.review import recorded_stages
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            self.assertIsNone(recorded_stages(root))
            log=root/"costs.jsonl"
            log.write_text('{"seconds":12.3,"board_wh":1.2345,"finished":false}\n'
                           '{"seconds":10,"board_wh":0.8,"finished":true}\n',encoding="utf8")
            self.assertEqual(studio_data.costs(root)["recorded_stages"],
                             dict(stages=2,interrupted=1,seconds=22.3,board_wh=2.0345,missing=0))
            with log.open("ab") as out:
                out.write(b'{"seconds":2,"board_wh":null,"finished":true}\n{"stage":')
            self.assertEqual(recorded_stages(root),
                             dict(stages=3,interrupted=1,seconds=24.3,board_wh=None,missing=2))

    def test_preflight_alternate_is_an_edit_even_if_the_shot_recipe_matched(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            old = root/"first"
            old.mkdir()
            dump(old/"opening-takes.json",{"same":{"sha256":"x"},"new":{"sha256":"y"}})
            dump(root/"opening-takes.json",{"same":{"sha256":"x"},"new":{"sha256":"z"}})
            dump(root/"changes.json",{"compared_to":"first","shots":{
                 name:{"why":[],"action":"reuse"} for name in ("same","new")}})
            check_openings(root,old)
            rows = read_json(root/"changes.json")["shots"]
            self.assertEqual(rows["same"],{"why":[],"action":"reuse"})
            self.assertEqual(rows["new"],{"why":["selected opening"],"action":"check render cache"})

    def test_explicit_camera_lock_preserves_scale_without_restricting_a_dolly(self):
        for lens in ("locked camera, chest up","static shot","still camera","camera still","no camera movement"):
            words = tripod_direction({"lens":lens,"visible":["June"]})
            self.assertIn("Locked tripod camera",words)
            self.assertIn("subject size",words)
        self.assertEqual(tripod_direction({"lens":"locked insert","visible":[]}),"")
        self.assertIn("Only the specified action",tripod_direction({"lens":"locked tripod","visible":[]}))
        for lens in ("slight dolly right","slow push in","rain reflected in her eyes",""):
            self.assertEqual(tripod_direction({"lens":lens,"visible":["June"]}),"")

    def test_locked_prop_holds_framing_without_directing_a_face(self):
        for lens in ("locked overhead","fixed overhead on oak","fixed on the lock","tight on a fob, still"):
            self.assertIn("camera locked off",tripod_direction({"camera":"insert","visible":[],"lens":lens}))
        for lens in ("fixed focus, slow push in","overhead","dolly right"):
            self.assertFalse(tripod_direction({"camera":"insert","visible":[],"lens":lens}))
        plan = screenplay("""Title: The phone
Cast Ann (Kristin): Copper bob
Location Theatre: A red carpet beside a glass door.
Prop key: A single brass key on a red fob.
Holder key: Theatre
INT. Theatre
Camera: insert, locked overhead
The red fob on the brass @key trembles.
Ann (off): Listen.
Hold: 2.0
""")
        cast(plan,ROOT,{}, {})
        _,motion,_ = episode_recipes(plan,{"starts":[0],"lengths":[48]},[],7,
                                     "Warm light, true skin texture, expressive eyes, grain.",True)
        cut = motion["shots"]["shot001"]
        self.assertTrue(cut["locked_camera"])
        self.assertIn("trembles",cut["prompt"])
        self.assertNotRegex(cut["prompt"],r"eyes|breathing|blinking|mouth")
        self.assertEqual(cut["photo_frames"],[0])

    def test_native_dialogue_keeps_voices_singles_and_deliberate_moves_separate(self):
        plan = screenplay("""Title: The message
Cast Ann (Kristin): Copper bob
Cast Tom (Ryan): Dark hair
INT. Theatre
Ann looks up.
Ann (beat, quietly): He's here.
Ann: Go.

Camera: close, slow push in
Tom: Now?

Ann listens.
Tom (off): I see him.
""")
        cast(plan,ROOT,{}, {})
        with tempfile.TemporaryDirectory() as folder, patch("takefive.story_audio.speech") as voice:
            voice.return_value = (None,np.sin(.1*np.arange(RATE)),[])
            timing,events = write_performances(plan["shots"],Path(folder),Path(folder)/"voices",3)
        args = (plan,timing,events,3,"cinematic",True)
        photos,old,_ = episode_recipes(*args)
        reused,motion,_ = episode_recipes(*args,dialogue_model="fl2va")
        self.assertEqual(reused,photos)
        first,push,listener = motion["shots"].values()
        self.assertEqual(first["model"],"fl2va")
        self.assertEqual(first["photo_frames"],[0])
        self.assertTrue(first["locked_camera"])
        self.assertIn("Static shot, camera locked off, no camera movement.",first["prompt"])
        self.assertIn("integrated_multimodal_description:",first["prompt"])
        self.assertIn("[0.78-1.78]",first["prompt"])
        self.assertIn("<d>[English] He's here. </d>",first["prompt"])
        self.assertIn("<d>[English] Go. </d>",first["prompt"])
        self.assertNotIn("Now?",first["prompt"])
        self.assertIn("[0.32-1.32]",push["prompt"])
        self.assertIn("slow push in",push["prompt"])
        self.assertNotIn("no camera movement",push["prompt"])
        self.assertFalse(push["locked_camera"])
        self.assertEqual(listener,old["shots"]["shot003"])
        self.assertNotIn("I see him",listener["prompt"])
        _,motion,_ = episode_recipes(*args,dialogue_model="fl2va",guided={"shot001"})
        guide = motion["shots"]["shot001"]
        self.assertEqual(guide["model"],"ref2va")
        self.assertFalse(guide["locked_camera"])
        self.assertEqual(motion["shots"]["shot002"],push)
        self.assertNotIn("photo_retry",guide)
        _,automatic,_ = episode_recipes(*args,dialogue_model="fl2va",guided={"shot001"},
                                       photo_retries={"shot001"})
        retry = automatic["shots"]["shot001"]["photo_retry"]
        self.assertEqual(retry,{k:first[k] for k in ("prompt","model","locked_camera")})
        self.assertNotIn("<Video 1>",retry["prompt"])
        _,refs,_ = episode_recipes(*args,dialogue_model="ref2va",guided={"shot001"},
                                   photo_retries={"shot001"})
        self.assertNotIn("photo_retry",refs["shots"]["shot001"])
        _,motion,_ = episode_recipes(*args,dialogue_model="ref2va")
        self.assertEqual(motion["shots"]["shot001"],dict(first,model="ref2va"))

    def test_dialogue_retry_keeps_turn_and_exact_words_on_the_original_clock(self):
        from story_pictures import dialogue_direction
        shot = {"action":"Leon turns toward the lift and whispers", "camera":"close", "visible":["Leon"]}
        line = {"text":"Your sister.","at_sample":15360,"samples":33398,"tone":""}
        first,locked,retry = dialogue_direction(shot,["Leon"],"Lobby","cinema",[line],0,5*RATE,False)
        self.assertTrue(locked)
        for prompt in (first,retry):
            self.assertEqual(prompt.count("<d>[English] Your sister. </d>"),1)
            self.assertIn("[0.32-1.02]",prompt)
        self.assertIn("[1.27-5.00] After speaking, S1 turns toward the lift in silence.",retry)
        self.assertNotIn("whispers",retry)

    def test_camera_lock_in_action_prose_follows_the_camera_and_respects_lens_notes(self):
        pilot = screenplay((ROOT/"examples/spare-key/01.txt").read_text(encoding="utf-8"))
        shot = pilot["shots"][3]
        self.assertIn("Locked tripod camera", tripod_direction(shot))
        for action in ("The camera is fixed.", "The camera remains stationary.", "No camera movement."):
            self.assertIn("Locked tripod camera", tripod_direction(dict(shot, action=action)))
        for action in ("Eli stays still.", "Eli looks toward the camera and remains still.",
                       "The camera still follows Eli when he turns."):
            self.assertEqual(tripod_direction(dict(shot, action=action)), "")
        self.assertEqual(tripod_direction(dict(shot, lens="slow push in")), "")

    def test_extension_reports_retained_shots_and_changes_to_the_same_append(self):
        with tempfile.TemporaryDirectory() as work, patch("takefive.reuse.dependencies") as inputs:
            folder = Path(work)
            prior = folder/"first"
            prior.mkdir()
            dump(prior/"director.json",{})
            base = ({"sha256":"original"},None,{"shots":[{"id":"shot001"}]})
            inputs.side_effect = lambda p: {"shot002":{"visible speech":p.name,"duration":50}}
            self.assertEqual(compare(folder,prior,base)["shot002"]["action"],"new shot")
            self.assertEqual(read_json(folder/"changes.json")["retained_shots"],["shot001"])
            dump(prior/"extension.json",{"film_sha256":"original"})
            self.assertEqual(compare(folder,prior,base)["shot002"]["why"],["visible speech"])
            dump(prior/"extension.json",{"film_sha256":"different"})
            self.assertEqual(compare(folder,prior,base)["shot002"]["action"],"new shot")

    def test_ticket_passes_to_the_passenger_on_the_platform(self):
        path = ROOT/"examples"/"continuity"
        first = screenplay((path/"booking-hall.txt").read_text(encoding="utf-8"))
        second = screenplay((path/"platform.txt").read_text(encoding="utf-8"),first["state"],offset=3)
        self.assertEqual(first["shots"][-1]["props"],{"ticket":"Nora"})
        shot, = second["shots"]
        self.assertEqual(shot["id"],"shot004")
        self.assertEqual(shot["place"],"Platform")
        self.assertEqual(shot["props"],{"ticket":"Owen"})
        self.assertEqual(shot["wardrobe"], first["shots"][1]["wardrobe"])

    def test_prose_director_sees_cast_actor_and_requested_framing(self):
        def ask(system,user,schema,*_):
            if "people" in schema["properties"]:
                return {"title":"The clerk","places":[{"name":"Hall","appearance":"Stone walls"}],
                        "people":[{"name":"Iris","appearance":"Invented hair","voice":"Ryan","wardrobe":"Navy"}]}
            import json
            self.assertEqual(json.loads(user)["cast_and_locations"]["people"][0],
                             {"name":"Iris","appearance":"Copper hair","voice":"Kristin","wardrobe":"Navy"})
            self.assertEqual(schema["properties"]["shot01"]["properties"]["camera"]["enum"],["close"])
            return {"shot01":{"visible":[],"camera":"close","mode":"onscreen","speaker":"Iris"}}
        with patch("takefive.director.ask",side_effect=ask):
            result = draft('In a close-up Iris says "Wait."',1,3,ROOT,continuity={},
                           performers={"Iris":{"appearance":"Copper hair","voice":"Kristin"}})
        self.assertEqual(result["shots"][0]["visible"],["Iris"])
        self.assertEqual(result["shots"][0]["line"],"Wait.")

    def test_spoken_paragraphs_retain_their_action_props_and_each_line_once(self):
        prior = screenplay("""Cast Iris (Kristin): Copper hair
Cast Peter (Ryan): Dark hair
Prop ticket: A single blue rail ticket
Holder ticket: Iris
INT. Hall
Iris waits.
""")["state"]
        story = ('A small station at night.\n\nIn a medium tracking shot Iris walks with the ticket. '
                 'Iris says, "Stay."\n\nThe bell rings. In close-up Peter replies, "No."')
        def ask(system,user,schema,*_):
            if "people" in schema["properties"]:
                return {"title":"The station","places":[{"name":"Hall","appearance":"Station"}],
                        "people":[dict(name=name,**p) for name,p in prior["people"].items()]}
            fields = schema["properties"]
            self.assertEqual(list(fields),["shot01","shot02"])
            self.assertEqual(fields["shot01"]["properties"]["camera"]["enum"],["medium"])
            self.assertEqual(fields["shot01"]["properties"]["speaker"]["enum"],["Iris"])
            self.assertEqual(fields["shot02"]["properties"]["cue"]["enum"],["bell"])
            return {k:dict(place="Hall",visible=[who],camera="medium",opening=who+" waits.",
                           action=who+' says, "'+line+'"',mode="onscreen",speaker=who,
                           delivery="early",seconds=5,cue="bell")
                    for k,who,line in (("shot01","Iris","Stay."),("shot02","Peter","No."))}
        with patch("takefive.director.ask",side_effect=ask):
            plan = from_draft(draft(story,None,3,ROOT,continuity=prior),prior)
        a,b = plan["shots"]
        self.assertIn("Iris walks",a["stage_direction"])
        self.assertEqual(a["props"],{"ticket":"Iris"})
        self.assertEqual(b["props"],{})
        self.assertEqual([a["cue"],b["cue"]],["none","bell"])
        self.assertEqual([s["lines"][0]["text"] for s in (a,b)],["Stay.","No."])
        self.assertNotIn("Stay.",a["action"])

    def test_prose_insert_keeps_the_object_and_written_camera_through_scene_direction(self):
        from takefive.director import camera_choices
        from takefive.scene_director import specification
        from steering.rooms import kit_for
        self.assertGreater(len(camera_choices("Insert the key into the lock.")),1)
        self.assertEqual(camera_choices("An insert of the brass key."),["insert"])
        text = ('Prop invitation: Blue sealed envelope.\n\nA bakery at dawn.\n\n'
                'In close-up Mara asks, "Did you open it?"\n\n'
                'An insert shows only the @invitation lying flat on the marble.\n\n'
                'A tight insert of the @invitation. Cal says, "I never touched it."')
        story,prior = prose_input(text,None)
        def ask(system,user,schema,*_):
            fields = schema["properties"]
            if "people" in fields:
                return dict(title="Bakery",places=[dict(name="Bakery",appearance="Marble island")],
                            people=[dict(name=n,appearance="Short hair",voice="Ryan") for n in ("Mara","Cal")])
            for key in ["shot02","shot03"]:
                self.assertEqual(fields[key]["properties"]["camera"]["enum"],["insert"])
                self.assertEqual(fields[key]["properties"]["visible"]["maxItems"],0)
            self.assertEqual(fields["shot03"]["properties"]["mode"]["enum"],["offscreen"])
            return {k:dict(place="Bakery",visible=["Mara","Cal"],speaker=who,camera="medium",
                           action="Both stand at the counter.",opening="Both look down.",
                           mode="onscreen",seconds=5,cue="none",delivery="early")
                    for k,who in zip(fields,("Mara","none","Cal"))}
        with patch("takefive.director.ask",side_effect=ask):
            plan = from_draft(draft(story,None,3,ROOT,continuity=prior),prior)
        self.assertEqual(kit_for("Bakery",plan["state"]["places"]["Bakery"]),"kitchen")
        a,b,c = plan["shots"]
        self.assertEqual([a["camera"],b["camera"],c["camera"]],["close","insert","insert"])
        self.assertEqual(b["visible"],[])
        self.assertEqual(c["visible"],[])
        self.assertEqual(c["lines"][0]["mode"],"offscreen")
        self.assertEqual(b["place"],"Bakery")
        self.assertEqual(b["props"],{"invitation":""})
        self.assertNotIn("Both",b["opening"])
        _,schema,_ = specification(plan)
        for shot in (a,b,c):
            self.assertEqual(schema["properties"][shot["id"]]["properties"]["coverage"]["enum"],["written"])

    def test_long_prose_keeps_one_cast_and_handoff_across_local_planner_calls(self):
        import json
        setup = "A station at midnight."
        beats = [f'Iris says, “Number {n}.”' for n in range(1,18)]
        beats[8:11] = ["An insert of the @ticket.",
                       'Iris holds out the @ticket. Iris says, “Take it.”',
                       'Peter takes the @ticket. Peter asks, “Why?”']
        story,prior = prose_input("Prop ticket: Blue ticket\n\n"+"\n\n".join([setup,*beats]),None)
        requests = []
        def ask(system,user,schema,seed,cache,tokens,check):
            if "people" in schema["properties"]:
                result = dict(title="Train",places=[dict(name="Hall",appearance="Stone walls")],
                              people=[dict(name=n,appearance="Short hair",voice="Ryan") for n in ("Iris","Peter")])
            else:
                batch = json.loads(user)
                requests.append(batch)
                self.assertEqual(list(schema["properties"]),batch["shot_order"])
                self.assertEqual(list(batch["beats"]),batch["shot_order"])
                self.assertEqual(list(batch["timed_lines"]),batch["shot_order"])
                self.assertTrue(batch["story"].startswith(setup))
                result = {}
                for key,fields in schema["properties"].items():
                    who = fields["properties"]["speaker"]["enum"][0]
                    result[key] = dict(place="Hall",visible=[],speaker=who,seconds=5,
                                      camera="insert" if who=="none" else "medium",cue="none",delivery="early",
                                      mode="silent" if who=="none" else "onscreen",
                                      opening=who+" waits.",action="Looks down.")
            check(result)
            return result
        with patch("takefive.director.ask",side_effect=ask) as planner:
            plan = from_draft(draft(story,None,3,ROOT,continuity=prior),prior)
        self.assertEqual(planner.call_count,3)
        self.assertEqual(requests[1]["preceding_shot"]["line"],"Take it.")
        self.assertNotIn("Number 17.",requests[0]["story"])
        self.assertNotIn("Number 1.",requests[1]["story"])
        self.assertEqual([s["id"] for s in plan["shots"]],[f"shot{i:03}" for i in range(1,18)])
        self.assertEqual(plan["shots"][8]["lines"],[])
        self.assertEqual([s["props"] for s in plan["shots"][9:11]],[{"ticket":"Iris"},{"ticket":"Peter"}])
        self.assertEqual(plan["state"]["props"]["ticket"]["owner"],"Peter")
        history, = plan["state"]["history"]
        self.assertEqual([line for _,line in history["dialogue"]],[b.split("“")[1][:-1] for b in beats if "“" in b])

    def test_long_unstructured_brief_requests_paragraphs_before_running_the_model(self):
        with patch("takefive.director.ask") as planner, self.assertRaisesRegex(ValueError,"paragraph"):
            draft('Iris says, "Wait." '*17,None,3,ROOT,continuity={})
        planner.assert_not_called()

    def test_prose_handoff_keeps_the_original_reference_and_disregards_quoted_objects(self):
        prior = screenplay("""Cast Iris (Kristin): Copper hair
Cast Peter (Ryan): Dark hair
Prop ticket: Blue ticket
Holder ticket: Iris
INT. Hall
Iris waits.
""")["state"]
        actions = ["Iris holds the ticket.", "Peter looks up.", "Peter takes the ticket."]
        shots = [dict(place="Hall",camera="medium",visible=[name],stage_direction=action,action=action,
                      opening=action,seconds=3,cue="none",line="")
                 for name,action in zip(["Iris","Peter","Peter"],actions)]
        answer = {"props":[dict(name=name,appearance="Invented metal finish",
                  appearances=[dict(shot="shot01",holder="Iris"),dict(shot="shot02",holder="Peter"),
                               dict(shot="shot03",holder="Peter")]) for name in ("Ticket","coin")]}
        with patch("takefive.director.ask",return_value=answer) as ask:
            self.assertFalse(hand_props('Iris says "He holds the coin."',shots,prior,1,ROOT))
            ask.assert_not_called()
            props = hand_props(" ".join(actions)+' "I want the coin."',shots,prior,1,ROOT)
        plan = from_draft(dict(title="Ticket",shots=shots,people=[],places=[],props=props),prior)
        self.assertEqual([s["props"] for s in plan["shots"]],[{"ticket":"Iris"},{},{"ticket":"Peter"}])
        self.assertEqual(plan["state"]["props"],{"ticket":{"appearance":"Blue ticket","owner":"Peter"}})
        self.assertEqual(prior["props"]["ticket"]["owner"],"Iris")

    def test_descriptions_and_pronoun_bind_to_one_object_after_a_reverse(self):
        actions = ("Iris holds a single ivory envelope.", "Peter looks down.",
                   "Iris holds out the sealed envelope.", "Peter takes it.")
        shots = [dict(stage_direction=a,opening=a,action="Looks up.",visible=[a.split()[0]],
                      camera="medium",seconds=4,place="Lobby",cue="none",line="") for a in actions]
        answer = {"props":[dict(name="ivory envelope",appearance="with a red seal",
                                appearances=[dict(shot="shot01",holder="Iris")])]}
        with patch("takefive.director.ask",return_value=answer):
            props = hand_props(" ".join(actions),shots,{},1,ROOT)
        draft = dict(title="The will",shots=shots,props=props,places=[dict(name="Lobby",appearance="Lobby")],
                     people=[dict(name=name,appearance="Dark hair",voice="Kristin") for name in ("Iris","Peter")])
        plan = from_draft(draft)
        self.assertEqual([s["props"] for s in plan["shots"]],
                         [{"envelope":"Iris"},{},{"envelope":"Iris"},{"envelope":"Peter"}])
        self.assertEqual(plan["state"]["props"]["envelope"]["owner"],"Peter")
        self.assertEqual(plan["state"]["props"]["envelope"]["appearance"],"ivory envelope with a red seal")
        # A second mentioned item makes "it" ambiguous.
        draft["props"].append(dict(name="key",appearance="Brass key"))
        shots[2]["stage_direction"] = "Iris holds out the envelope and the key."
        self.assertEqual(from_draft(draft)["shots"][-1]["props"],{})

    def test_writer_ids_survive_a_silent_insert_and_override_the_planners_object_guess(self):
        brief,prior = prose_input("""Prop room_key: A brass key with a scarlet fob
Prop desk_key: The tiny silver office key

A hotel lobby. Nora waits for Peter.

Nora lifts the @room_key. Nora says, "I found it."

An insert shot of the @desk_key on the counter.

Peter takes the @room_key. Peter says, "Too late."
""",None)
        def ask(system,user,schema,*_):
            if "people" in schema["properties"]:
                return dict(title="Hotel",places=[dict(name="Lobby",appearance="Stone walls")],
                            people=[dict(name=n,appearance="Short dark hair",voice="Ryan") for n in ("Nora","Peter")])
            self.assertEqual(schema["properties"]["shot02"]["properties"]["mode"]["enum"],["silent"])
            return {f"shot{i:02}":dict(place="Lobby",visible=["Nora"],speaker=who,seconds=5,
                    camera="insert" if i==2 else "medium",opening="The desk key.",action="The desk key.",
                    cue="none",mode="silent" if i==2 else "onscreen",delivery="early")
                    for i,who in enumerate(("Nora","none","Peter"),1)}
        with patch("takefive.director.ask",side_effect=ask) as call:
            plan = from_draft(draft(brief,None,41,ROOT,continuity=prior),prior)
        self.assertEqual(call.call_count,2)
        a,b,c = plan["shots"]
        self.assertEqual([s["props"] for s in (a,b,c)],
                         [{"room_key":"Nora"},{"desk_key":""},{"room_key":"Peter"}])
        self.assertEqual((b["visible"],b["lines"]),([],[]))
        self.assertEqual([a["lines"][0]["text"],c["lines"][0]["text"]],["I found it.","Too late."])
        self.assertNotIn("@",a["stage_direction"])
        self.assertEqual(a["opening"],"Nora lifts the room key.")
        self.assertEqual(c["action"],"Peter takes the room key.")
        self.assertIn("desk key",b["action"])
        self.assertEqual(plan["state"]["props"]["room_key"]["owner"],"Peter")
        with self.assertRaisesRegex(ValueError,"Unknown prop @bad"):
            prose_input("Nora has the @bad.",plan["state"])

    def test_screenplay_ids_recall_the_object_in_a_later_episode(self):
        a = screenplay("""Cast Iris (Kristin): Copper bob
Prop room_key: A brass key
Holder room_key: Iris
INT. Hall
Iris holds the @room_key.
Iris: I have it.
""")
        b = screenplay("INT. Lobby\nIris raises the @room_key.",a["state"])
        self.assertEqual(b["shots"][0]["action"],"Iris raises the room key.")
        self.assertEqual(b["shots"][0]["props"],{"room_key":"Iris"})
        with self.assertRaisesRegex(ValueError,"Unknown prop @room_keey"):
            screenplay("Iris raises @room_keey.",a["state"])
        with self.assertRaisesRegex(ValueError,"put @prop IDs"):
            screenplay("Iris: Give me @room_key.",a["state"])

    def test_edit_decisions_distinguish_visible_speech_from_offscreen_audio(self):
        before = {"a":{"visible speech":"stop","soundtrack":"stop"},
                  "b":{"visible speech":"","soundtrack":"go"},
                  "c":{"wardrobe":{"Ann":"red"},"opening picture":"hat","duration":56},
                  "d":{"duration":90},"e":{"duration":100}}
        after = {"a":{"visible speech":"here","soundtrack":"here"},
                 "b":{"visible speech":"","soundtrack":"still"},
                 "c":{"wardrobe":{"Ann":"blue"},"opening picture":"suit","duration":56},
                 "d":{"duration":90}}
        decision = changes(before,after)
        self.assertEqual(decision["a"]["action"],"check render cache")
        self.assertEqual(decision["b"]["action"],"edit only")
        self.assertIn("wardrobe",decision["c"]["why"])
        self.assertEqual(decision["d"]["action"],"reuse")
        self.assertEqual(decision["e"]["action"],"omit")

    def test_prose_singles_use_distinct_plates_even_when_the_next_scene_opens_in_reverse(self):
        first = screenplay("""Cast Tim (Ryan): Dark curls
Cast Jan (Kristin): Short blonde hair
Location Lobby: Lift doors, warm light.
INT. Lobby
Tim: Wait.
Jan: Why?
Tim: Your bag.
Jan: Leave it.
""")
        with patch("takefive.director.ask",return_value=dict(wall="Oak",
                   landmark="A black telephone",lighting="A brass lamp")) as planner:
            reverse_views(first,5,ROOT,use_planner=True)
            second = screenplay("INT. Lobby\nJan: Wait.\nTim: What?",first["state"])
            reverse_views(second,6,ROOT,use_planner=True)
        self.assertEqual(planner.call_count,1)
        a,b,c,d = first["shots"]
        self.assertIsNone(a["view"])
        self.assertEqual(c["view"],a["view"])
        self.assertIn("telephone",b["view"])
        self.assertIn("from one side",planner.call_args.args[0])
        self.assertIn("tilted slightly down",b["view"])
        self.assertEqual(d["view"],b["view"])
        self.assertEqual([s["view"] for s in second["shots"]],[b["view"],a["view"]])
        cast(first,ROOT,{}, {})
        timing = {"starts":[0,48,96,144],"lengths":[48]*4}
        stills,_,_ = episode_recipes(first,timing,[],5,"drama")
        images = stills["shots"]
        backgrounds = [images[s["id"]]["references"][0] for s in first["shots"]]
        self.assertEqual(backgrounds[:2],backgrounds[2:])
        self.assertNotEqual(*backgrounds[:2])
        self.assertIn("Lift doors",images[backgrounds[0]]["prompt"])
        self.assertNotIn("Lift doors",images[backgrounds[1]]["prompt"])
        self.assertIn("telephone",images[backgrounds[1]]["prompt"])
        self.assertEqual(images[backgrounds[1]]["references"],[])
        self.assertIn("screen left",images["shot002"]["prompt"])

    def test_screenplay_countershot_needs_no_model_and_respects_a_later_view(self):
        first = screenplay("""Cast Sam (Ryan): Short hair
Cast Amy (Kristin): Curls
INT. Booth
Sam: Here?
Amy: Here.
""")
        with patch("takefive.director.ask") as planner:
            reverse_views(first,1,ROOT,use_planner=False)
            other = screenplay("INT. Booth\nView Amy: A blue window\nAmy: Now.\nSam: When?",first["state"])
            reverse_views(other,2,ROOT,use_planner=False)
        planner.assert_not_called()
        self.assertIn("Reverse angle",first["shots"][1]["view"])
        self.assertIn("from one side",first["shots"][1]["view"])
        self.assertIn("tilted slightly down",first["shots"][1]["view"])
        self.assertEqual(other["shots"][0]["view"],"A blue window")
        self.assertIsNone(other["shots"][1]["view"])

    def test_reverse_view_insert_and_performance_notes_are_persistent(self):
        plan = screenplay("""Cast Jim (Ryan): Bald
Cast Ann (Kristin): Long dark hair
Prop pin: A silver pin
Holder pin: Jim
INT. Landing
View Jim: Backlit rain on the window.
View Ann: Blue elevator doors.

Camera: close, static camera
Jim (slow, afraid): Is this yours?

Camera: insert, low angle
Cue: click
The pin catches the light.
Ann (off, quick): I lost that.

Ann: Where was it?
""")
        cast(plan,ROOT,{}, {})
        with tempfile.TemporaryDirectory() as work, patch("takefive.story_audio.speech") as voice:
            voice.return_value = (None,np.sin(.1*np.arange(RATE)),[])
            timing,events = write_performances(plan["shots"],Path(work),Path(work)/"cache",5)
            self.assertEqual([c.args[0]["length_scale"] for c in voice.call_args_list],[1.15,.91,1.])
        photo,motion,_ = episode_recipes(plan,timing,events,3,"film")
        first,insert,reverse = plan["shots"]
        self.assertEqual(insert["visible"],[])
        self.assertEqual(insert["cue"],"click")
        self.assertEqual(motion["shots"]["shot002"]["cast"],["prop_pin"])
        self.assertEqual(photo["shots"]["shot002"]["references"],["prop_pin"])
        self.assertNotIn("Held by",motion["shots"]["shot002"]["prompt"])
        self.assertIn("static camera",motion["shots"]["shot001"]["prompt"])
        self.assertEqual(motion["shots"]["shot001"]["photo_frames"],[0,round((timing["lengths"][0]-1)*2/3)])
        self.assertEqual(motion["shots"]["shot002"]["photo_frames"],[0])
        self.assertNotEqual(photo["shots"]["shot001"]["references"][0],
                            photo["shots"]["shot003"]["references"][0])
        state = plan["state"]
        continuing = screenplay("Jim: Upstairs.",state)
        self.assertEqual(continuing["shots"][0]["view"],first["view"])
        self.assertEqual(state["history"][-1]["dialogue"][1],["Ann","I lost that."])
        for bad in ("Camera: insert","Camera: wavy","Cue: impossible"):
            with self.assertRaises(ValueError):
                screenplay(bad+"\nJim: Wait.",state)

    def test_mp3_recording_drives_the_visible_guide_and_edit_on_the_same_clock(self):
        from takefive.production import ffmpeg
        plan = screenplay("""Title: Last call
Cast Ann (Kristin): Copper bob
INT. Theatre
Ann: It's time.
""")
        cast(plan,ROOT,{}, {})
        with tempfile.TemporaryDirectory() as folder, patch("takefive.story_audio.speech") as speak:
            root = Path(folder)
            source = root/"voice take.MP3"
            ffmpeg("-f","lavfi","-i","sine=frequency=550:sample_rate=32000:duration=1.5",
                   "-ac","2","-c:a","libmp3lame",source)
            line = plan["shots"][0]["lines"][0]["id"]
            timing,events = write_performances(plan["shots"],root,root/"cache",12,{line:source})
            speak.assert_not_called()
            self.assertEqual(events[0]["source"],"recording")
            self.assertEqual(events[0]["samples"],round(RATE*1.5))
            mix,_ = read_wav(root/"mix.wav")
            self.assertEqual(check_dialogue(root,plan,timing,mix)["speaking_shots"],1)
            source.write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError,"Cannot decode MP3 for shot001-l1"):
                write_performances(plan["shots"],root,root/"cache",12,{line:source})

    def test_multiple_lines_and_offscreen_speech_across_cut(self):
        plan = screenplay("""Cast Mae (Kristin): Black bob
Cast Roy (Ryan): Silver hair
INT. Studio
Mae: First.
Mae (bridge): Second.

Roy reacts.
Mae (off): Third.
""")
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            wav = folder/"speech.wav"
            # A chirp identifies the onset uniquely even with a whole frame of delay.
            t = np.arange(RATE)/RATE
            save_wav(wav,.25*np.sin(2*np.pi*(210*t+180*t**2)))
            data = {line["id"]:wav for shot in plan["shots"] for line in shot["lines"]}
            timing,events = write_performances(plan["shots"],folder,folder/"cache",3,data)
            self.assertEqual([e["text"] for e in events],["First.","Second.","Third."])
            first,second,third = events
            cut = timing["starts"][1]*FRAME
            self.assertLess(second["at_sample"],cut)
            self.assertGreater(second["at_sample"]+second["samples"],cut)
            self.assertGreater(third["at_sample"],second["at_sample"]+second["samples"])
            mix,_ = read_wav(folder/"mix.wav")
            self.assertGreater(abs(mix[cut:cut+RATE//5]).max(),.05)
            a,_ = read_wav(folder/"shot001-camera.wav")
            b,_ = read_wav(folder/"shot002-camera.wav")
            self.assertEqual(abs(b).max(),0)
            self.assertGreater(abs(a[-100:]).max(),.05)
            self.assertEqual(len(a)+len(b),len(mix))
            self.assertEqual(len(mix),timing["frames"]*FRAME)
            checked = check_dialogue(folder,plan,timing,mix)
            self.assertEqual(checked["bridges"],["shot001-l2"])
            self.assertEqual(checked["speaking_shots"],1)
            with self.assertRaisesRegex(ValueError,"mistimed audio at shot001-l1"):
                check_dialogue(folder,plan,timing,np.roll(mix,FRAME))
            b[:80] = .4
            save_wav(folder/"shot002-camera.wav",b)
            with self.assertRaisesRegex(ValueError,"visible speech on shot002"):
                check_dialogue(folder,plan,timing,mix)
            cast(plan,folder,{},{})
            _,motion,_ = episode_recipes(plan,timing,events,1,"live action",True)
            prompt = motion["shots"]["shot001"]["prompt"]
            self.assertIn("Second.",prompt)
            self.assertNotIn("Third.",motion["shots"]["shot002"]["prompt"])
            _,native,_ = episode_recipes(plan,timing,events,1,"live action",True,dialogue_model="fl2va")
            self.assertIn(f'-{cut/RATE:.2f}] S1',native["shots"]["shot001"]["prompt"])
            self.assertEqual(native["shots"]["shot002"],motion["shots"]["shot002"])

    def test_portrait_and_ref_inputs_survive_wardrobe_change(self):
        plan = screenplay("""Cast India (Kristin): Bright red hair
Wardrobe India: Yellow dress
INT. Theatre
India: One.
Wardrobe India: Blue gown
India: Two.
""")
        cast(plan,ROOT,{},{})
        photos,motion,assets = episode_recipes(plan,{"lengths":[120]*2,"starts":[0,120]},[],9,"style")
        a,b = motion["shots"].values()
        self.assertNotEqual(a["cast"], b["cast"])
        for shot in (a,b):
            ref = shot["cast"][0]
            self.assertEqual(photos["shots"][ref]["references"],["face_india"])
            self.assertIn(ref,assets)
        graph,_ = h3.graph_for(motion,"shot001",a,124,{})
        ref = next(n["inputs"] for n in graph.values() if n["class_type"]=="MiniMaxH3ReferenceToVideo")
        self.assertEqual((ref["width"],ref["height"]),(576,1024))
        self.assertIn("ref_images.ref_image_0",ref)

    def test_script_has_no_dependency_on_cast_or_production_assets(self):
        path = ROOT/"examples"/"spare-key"
        first = screenplay((path/"01.txt").read_text(encoding="utf-8"))
        second = screenplay((path/"02.txt").read_text(encoding="utf-8"),first["state"])
        self.assertEqual(first["state"]["people"],second["state"]["people"])
        self.assertEqual(second["state"]["props"]["key"]["owner"],"June")
        self.assertEqual(second["shots"][3]["visible"],["June"])
        self.assertEqual(second["shots"][3]["lines"][0]["mode"],"offscreen")
