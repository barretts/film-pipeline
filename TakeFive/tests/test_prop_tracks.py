from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from steering.furniture import layout
from takefive.prop_library import catalog
from takefive.prop_tracks import stage_objects
from takefive.screenplay import screenplay

TRAY = Path(__file__).with_name("tray.txt").read_text("utf8")

LOBBY = """Cast June (Kristin): A woman with brown skin
Cast Eli (Ryan): A man with dark hair
Prop coffee: A teal ceramic mug
Prop room_key: A brass hotel key with a scarlet tag
Place coffee: reception.ledge left
Place room_key: reception.ledge center
INT. Hotel Lobby
Eli approaches the front desk. June waits behind the desk.

Camera: insert
June slides @room_key across the counter toward Eli.

June: Take it.

Camera: insert
Eli picks up @room_key and examines it.

Eli: Thank you.
"""


def compile_story(story, previous=None, args=None):
    plan = screenplay(story,previous)
    stage_objects(plan,args)
    return plan


class TrackTests(unittest.TestCase):
    def test_handoff_then_explicit_landing(self):
        s = compile_story("""Cast June (Kristin): Short curly hair
Cast Eli (Ryan): Long dark hair
Prop key: A hotel key
Holder key: June
INT. Hotel Lobby
Camera: insert
June hands Eli the @key.

Place key: reception.ledge right
Camera: insert
Eli sets the @key down.
""")["shots"]
        a,b = [shot["objects"]["key"] for shot in s]
        self.assertEqual((a["start"]["holder"],a["end"]["holder"]),("June","Eli"))
        self.assertEqual(a["end"],b["start"])
        self.assertEqual(b["end"]["side"],"right")
        self.assertTrue(b["end"]["pinned"])

    def test_story_state_progression(self):
        plan = compile_story("""Prop book: A journal
INT. Study
The @book opens.

The @book closes.
""")
        self.assertEqual([s["objects"]["book"]["end"]["asset"] for s in plan["shots"]],
                         ["open_journal","journal"])

    def test_prose_camera_words_do_not_change_a_held_prop(self):
        shots = compile_story("""Cast Mina (Kristin): Dark hair
Cast Owen (Ryan): Grey suit
Prop case: A closed velvet ring box
Asset case: ring_box
INT. Office
An insert shows Mina picking up @case.

An insert shows Mina handing @case to Owen.

Cut to a close-up of Owen looking down at @case.

Close on Owen opening @case.

In close up Owen looks at @case.
""")["shots"]
        tracks = [s["objects"]["case"] for s in shots]
        self.assertEqual([item["interaction"] for item in tracks],["lift","handoff","keep","change","keep"])
        self.assertEqual([item["end"]["asset"] for item in tracks],["ring_box"]*3+["open_ring_box"]*2)
        self.assertEqual([item["end"]["holder"] for item in tracks],["Mina"]+["Owen"]*4)

    def test_repeated_flips_follow_current_face_across_batches_and_episodes(self):
        for first in ("Asset mobile: phone_down\n",""):
            plan = compile_story("Cast Ben (Ryan): Short hair\nProp mobile: A face down phone\n"+
                                 first+"INT. Office\n"+ "\n\n".join(
                                     ["Ben flips @mobile.", "Ben turns the @mobile over."]*3+
                                     ["Ben turns over @mobile."]))
            moves = [s["objects"]["mobile"] for s in plan["shots"]]
            self.assertEqual(moves[0]["start"]["asset"],"phone_down")
            self.assertEqual([m["end"]["asset"] for m in moves],["phone_up","phone_down"]*3+["phone_up"])
            sequel = compile_story("INT. Office\nBen flips @mobile.",plan["state"])
            self.assertEqual(sequel["state"]["props"]["mobile"]["physical"]["asset"],"phone_down")

    def test_holder_declarations_can_preassign_another_room(self):
        plan = compile_story("""Location Suite: Bedroom
Prop note: A sealed envelope
Holder note: Suite
INT. Corridor
Sunlight crosses the doors.

INT. Suite
The @note lies on the nightstand.
""")
        first,second = plan["shots"]
        self.assertNotIn("note",first.get("objects",{}))
        self.assertEqual(second["objects"]["note"]["end"]["support"],"nightstand")
        self.assertEqual(plan["state"]["props"]["note"]["owner"],"Suite")

    def test_room_and_holder_survive_cuts_and_continue_in_a_new_episode(self):
        first = compile_story(LOBBY)
        room = first["state"]["places"]["Hotel Lobby"]
        self.assertEqual(set(room["furniture"]), {"reception","bench","console"})
        a,b,c,d,e = [s["objects"]["room_key"] for s in first["shots"]]
        self.assertEqual(a["end"]["asset"],"hotel_key")
        self.assertEqual(a["end"],b["start"])
        self.assertEqual(b["interaction"],"slide")
        self.assertEqual((b["actor"],b["recipient"]),("June","Eli"))
        self.assertLess(b["end"]["xyz"][1],a["end"]["xyz"][1])
        self.assertEqual(b["end"],c["end"])
        self.assertEqual(c["end"],d["start"])
        self.assertEqual(d["end"]["holder"],"Eli")
        self.assertEqual(e["end"],d["end"])
        coffee = [s["objects"]["coffee"]["end"] for s in first["shots"]]
        self.assertEqual(coffee,[coffee[0]]*5)
        self.assertEqual(coffee[0]["xyz"][2],1.10)
        self.assertLess(coffee[0]["xyz"][0],a["end"]["xyz"][0])
        original = deepcopy(first["state"])
        later = compile_story("INT. Hotel Suite\nEli carries @room_key.\n\nEli sets @room_key on the nightstand.",original)
        self.assertEqual(first["state"],original)
        a,b = later["shots"]
        self.assertNotIn("coffee",a["objects"])
        self.assertEqual(a["objects"]["room_key"]["start"]["hand"],e["end"]["hand"])
        self.assertEqual(b["objects"]["room_key"]["end"]["support"],"nightstand")
        self.assertEqual(later["state"]["props"]["room_key"]["owner"],"Hotel Suite")

    def test_author_changes_take_effect_in_order_and_pair_base_stays_put(self):
        a,b,c = compile_story("""Prop promise: A box
Asset promise: ring_box
Place promise: nightstand.top center
INT. Bedroom
The @promise sits here.

State promise: open_ring_box
The @promise reveals a ring.

Asset promise: gift
The @promise sits here.
""")["shots"]
        x,y,z = [s["objects"]["promise"]["end"] for s in (a,b,c)]
        self.assertEqual((x["asset"],y["asset"],z["asset"]),("ring_box","open_ring_box","gift"))
        def base(p):
            offset = catalog().model(p["asset"])["anchors"]["base"]
            return [round(u+v,6) for u,v in zip(p["xyz"],offset)]
        self.assertEqual(base(x),base(y))
        self.assertEqual(x["source"],"writer")

    def test_nested_tray_and_dock(self):
        shot = compile_story("""Prop tray: A tray
Prop coffee: Ceramic mug
Prop phone: A telephone base
Asset phone: phone_base
Prop receiver: A handset
Asset receiver: handset
Place coffee: tray.inside center
Place tray: desk.top left
Place receiver: phone.dock
Place phone: desk.top right
INT. Office
The @coffee rests beside the telephone.
""")["shots"][0]
        items = {n:obj["end"] for n,obj in shot["objects"].items()}
        self.assertAlmostEqual(items["coffee"]["xyz"][2],.76749)
        self.assertAlmostEqual(items["phone"]["xyz"][0]-.0571,items["receiver"]["xyz"][0])
        self.assertAlmostEqual(items["receiver"]["xyz"][2],.80825)

    def test_carry_a_loaded_tray_across_rooms_and_lower_it_on_another_surface(self):
        plan = compile_story(TRAY)
        start,lift,carry,land = (s["objects"]["cup"] for s in plan["shots"])
        self.assertEqual(start["end"],lift["start"])
        self.assertEqual(carry["start"]["place"],"Suite")
        self.assertNotIn("xyz",carry["end"])
        self.assertEqual(land["start"],carry["end"])
        pose = plan["state"]["props"]["cup"]["physical"]
        self.assertEqual(pose,land["end"])
        self.assertEqual(pose["support"],"tray")
        self.assertEqual(pose["place"],"Suite")
        self.assertAlmostEqual(pose["xyz"][2],.59+.01749)

    def test_no_overlap_fallback_then_fail_explicit_conflicts(self):
        story = """Prop one: Diner mug
Prop two: Diner mug
INT. Office
The @one sits next to @two.
"""
        a,b = compile_story(story)["shots"][0]["objects"].values()
        self.assertNotEqual(a["end"]["slot"],b["end"]["slot"])
        for instructions,problem in (
                ("Place one: desk.top\nPlace two: desk.top","cannot fit"),
                ("Place one: desk.shelf","valid surface"),
                ("Place one: ghost.top","No support"),
                ("Place one: two.top\nPlace two: one.top","Circular"),
                ("State one: open_ring_box","cannot change"),
                ("Size one: 22x20x34 cm\nPlace one: bookcase.shelf_1","too tall")):
            with self.assertRaisesRegex(ValueError,problem):
                compile_story(story.replace("INT.",instructions+"\nINT."))

    def test_seats_persist_across_reverses_and_release_on_standing(self):
        story = Path(__file__).with_name("apartment.txt").read_text("utf8")
        plan = compile_story(story+"""

Ada: How long?

Ben: All night.

Ada stands up.
""")
        a,b,c,d,e = plan["shots"]
        self.assertEqual(a["seats"],d["seats"])
        self.assertNotEqual(a["seats"]["Ada"],a["seats"]["Ben"])
        self.assertNotIn("Ada",e["seats"])
        self.assertIn("Ben",e["seats"])
        self.assertIn("Ada",e["up"])
        self.assertEqual(plan["state"]["places"]["Loft"]["seats"],e["seats"])
        self.assertEqual(b["objects"]["mug"]["start"]["support"],"dining_table")
        self.assertEqual(b["objects"]["bag"]["start"]["asset"],"duffel")
        self.assertGreater(b["objects"]["bag"]["start"]["xyz"][1],b["objects"]["mug"]["start"]["xyz"][1])
        self.assertEqual(c["objects"],d["objects"])

    def test_do_not_seat_a_performer_on_a_bag_or_teleport_them_after_a_reverse(self):
        for kit,surface,free,anchor in (("office","chair.seat","chair_2","sit"),
                                       ("living","sofa.seat_2","armchair","sit"),
                                       ("street","bench.seat left","bench","right")):
            plan = compile_story(f"""Cast Ada (Kristin): A dark haired woman
Location Room: An empty space
Kit Room: {kit}
Prop bag: A leather handbag
Place bag: {surface}
INT. Room
Ada sits down. The @bag rests beside her.
""")
            spot = dict(support=free,anchor=anchor)
            self.assertEqual(plan["shots"][0]["seats"]["Ada"],spot)
            self.assertEqual(plan["state"]["places"]["Room"]["seats"]["Ada"],spot)
        with self.assertRaisesRegex(ValueError,"Ada is sitting there.*Place bag"):
            compile_story("INT. Room\nPlace bag: bench.seat right\nThe @bag rests there.",plan["state"])

    def test_trim_only_an_automatic_single_action_insert(self):
        from takefive.prop_tracks import endpoints
        from steering.episode import apply_cuts
        def timed(*,edited=False,**settings):
            plan = compile_story("""Cast Ben (Ryan): Short hair
Prop key: A brass key
INT. Office
Camera: insert
Hold: 5
Ben picks up @key.
""")
            shot = plan["shots"][0]
            shot.update(settings)
            if edited:
                apply_cuts(plan,dict(shots=[dict(id=shot["id"],set=shot["place"],actors={},
                                                frames=120,source_frames=72)]))
            endpoints(plan,{},set())
            return shot["seconds"]
        self.assertEqual(timed(planned_duration=True),3)
        self.assertEqual(timed(planned_duration=True,stage_direction="Ben slowly lifts the key."),5)
        self.assertEqual(timed(planned_duration=True,seconds=8),8)
        self.assertEqual(timed(planned_duration=True,classic=True),5)
        self.assertEqual(timed(planned_duration=True,edited=True),5)
        self.assertEqual(timed(),5)

    def test_physical_click_and_a_knock_before_a_reply_follow_the_film_clock(self):
        import numpy as np
        from takefive.story_audio import write_performances, practical, RATE
        from takefive.prop_library import MOVE_END
        shot = compile_story("""Cast Ben (Ryan): Short hair
Prop key: A brass key
INT. Suite
Camera: insert
Cue: click
Ben sets @key on the nightstand.
""")["shots"][0]
        track = np.zeros(3*RATE)
        practical(track,shot,0,len(track),np.random.default_rng(3))
        onset = np.where(np.abs(track)>.001)[0][0]/RATE
        self.assertAlmostEqual(onset,MOVE_END*(3-1/24),places=3)
        for delivery in ("beat","tight"):
            plan = compile_story(f"""Cast Ben (Ryan): Short hair
INT. Suite
Cue: knock
Ben ({delivery}): Hello?
""")
            with tempfile.TemporaryDirectory() as temp, patch("takefive.story_audio.speech") as voice:
                voice.return_value = (None,np.sin(.1*np.arange(RATE)),[])
                _,events = write_performances(plan["shots"],Path(temp),Path(temp)/"cache",4)
            start = events[0]["at_sample"]/RATE
            if delivery=="beat":
                self.assertGreater(start,1.16)
            else:
                self.assertLess(start,.45)

    def test_all_room_layouts_clear_door_and_stay_inside_walls(self):
        for kit in ("living","office","cafe","reception","bedroom","kitchen"):
            for obj in layout(kit).values():
                x,y,_ = obj["xyz"]
                w,d,_ = catalog().model(obj["asset"])["size"]
                if obj["angle"] in (-90,90):
                    w,d = d,w
                self.assertLess(abs(x)+w/2,5.85)
                self.assertLess(y+d/2,1.60)
                self.assertFalse(abs(x+1.65)<.85+w/2 and y+d/2>-.5)

    def test_unsupported_id_keeps_legacy_proxy_with_visible_warning(self):
        plan = compile_story("Prop relic: A brass orrery\nINT. Study\nThe @relic gleams.")
        self.assertIn("stand-in",plan["prop_direction"]["warnings"][0])
        self.assertNotIn("physical",plan["state"]["props"]["relic"])

    def test_select_from_bounded_local_prompt_then_replay_without_inference(self):
        args = SimpleNamespace(scene_director=True,director_model="local",seed=9)
        def ask(skill, text, schema, seed, cache, tokens, check, *, attempts):
            self.assertEqual(attempts,2)
            self.assertNotIn("coordinates",text)
            data = json.loads(text)
            self.assertLessEqual(len(data),6)
            self.assertTrue(all(len(row["candidates"])<=4 for row in data.values()))
            answer = {k:v["suggested"] for k,v in data.items()}
            check(answer)
            return answer
        with patch("takefive.director.ask",side_effect=ask) as mock:
            plan = compile_story(LOBBY,args=args)
            self.assertTrue(mock.called)
        with tempfile.TemporaryDirectory() as temp:
            args.reuse_direction = Path(temp)/"director.json"
            args.reuse_direction.write_text(json.dumps(plan))
            with patch("takefive.director.ask",side_effect=AssertionError("unexpected model")):
                other = compile_story(LOBBY,args=args)
        self.assertTrue(all(r["source"]=="saved" for r in other["prop_direction"]["decisions"].values()))

    def test_remote_prop_pass_shares_the_scene_budget_and_retries_invalid_choices_once(self):
        model = "deepseek/test"
        args = SimpleNamespace(scene_director=True,director_model=model,seed=24,
                               director_key_file=None,director_budget=.35)
        calls = []
        def ask(skill,text,schema,seed,cache,tokens,check,*,budget):
            self.assertEqual(cache.name,"camera-notes")
            self.assertEqual(budget,args.director_budget)
            calls.append(text)
            if len(calls)==1:
                raise ValueError("Director returned an incomplete or invalid plan: unknown asset")
            self.assertIn("Correct the previous error",text)
            data = json.loads(text.splitlines()[0])
            answer = {k:v["suggested"] for k,v in data.items()}
            check(answer)
            return answer
        with patch("steering.openrouter_client.OpenRouter"), patch("steering.openrouter_client.CloudPlanner") as planner:
            planner.return_value.ask.side_effect = ask
            planner.return_value.receipts = [{"id":"test","usage":{"cost":.01}}]
            report = compile_story(LOBBY,args=args)["prop_direction"]
            self.assertEqual(len(calls),2)
            self.assertTrue(all(row["source"]==model for row in report["decisions"].values()))
            self.assertEqual(report["receipts"][0]["usage"]["cost"],.01)
            planner.return_value.ask.reset_mock(side_effect=True)
            planner.return_value.ask.side_effect = ValueError("Director budget exceeded")
            report = compile_story(LOBBY,args=args)["prop_direction"]
            self.assertEqual(planner.return_value.ask.call_count,1)
            self.assertIn("budget exceeded",report["warnings"][0])
            self.assertTrue(all(row["source"]=="rules" for row in report["decisions"].values()))

    def test_invalid_model_selection_does_not_get_to_blender(self):
        args = SimpleNamespace(scene_director=True,director_model="local",seed=9)
        with patch("takefive.director.ask",return_value={"p0":{"asset":"invented"}}):
            plan = compile_story(LOBBY,args=args)
        self.assertIn("rule-based",plan["prop_direction"]["warnings"][0])
        self.assertEqual(plan["state"]["props"]["room_key"]["physical"]["asset"],"hotel_key")
