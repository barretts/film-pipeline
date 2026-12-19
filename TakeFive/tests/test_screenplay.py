from pathlib import Path
import tempfile
import unittest

from PIL import Image

from takefive.casting import cast, freeze, load_actor, materialize, read_json, save_actor
from takefive.screenplay import is_screenplay, screenplay

STORY = """Title: Platform Six
Cast Inez (Kristin): Dark curly hair.
Wardrobe Inez: Red coat.
Cast Glen (Ryan): Shaved head and moustache.
Location Hall: White marble lobby
Prop ticket: Gold paper ticket
Holder ticket: Inez
INT. Hall
Inez (bitter): I paid for it.
Inez (bridge): You were never here.
Glen (beat): You knew?

Inez passes Glen the ticket.
Holder ticket: Glen
EXT. Station
Glen holds the ticket.
Inez (off): I signed it.
"""


class ScreenplayTests(unittest.TestCase):
    def test_end_frame_is_visual_only_and_scoped_to_one_cut(self):
        story = "Cast June (Kristin): Red hair.\nINT. Lobby\nJune waves.\nEnd frame: Hand at rest.\n\nJune: Hi."
        a,b = screenplay(story)["shots"]
        self.assertEqual(a["end_frame_note"],"Hand at rest.")
        self.assertNotIn("Hand at rest",a["action"])
        self.assertNotIn("end_frame_note",b)

    def test_front_desk_timing_and_guide(self):
        from unittest.mock import patch
        import numpy as np
        from takefive.story_audio import write_performances, FRAME, RATE
        from takefive.audio import read_wav
        from steering.episode import stage_plan

        script = Path(__file__).resolve().parents[1]/"examples/spare-key/01-front-desk.txt"
        plan = screenplay(script.read_text(encoding="utf8"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            tone = np.full(RATE//2,.1)
            with patch("takefive.story_audio.performance",return_value=tone):
                clock,events = write_performances(plan["shots"],path,path/"cache",41)
            shots = stage_plan(plan,clock,events)["shots"]
            self.assertEqual(shots[0]["actors"]["Eli"]["to"],"work")
            self.assertEqual(shots[0]["camera"]["focus"],"Eli")
            june = shots[0]["actors"]["June"]
            self.assertEqual((june["from"],june["to"]),("staff_back","staff"))
            self.assertGreater(june["smile"],0)
            self.assertNotIn("smile",shots[0]["actors"]["Eli"])
            self.assertEqual(shots[1]["actors"]["June"]["from"],"carry")
            self.assertEqual(shots[1]["actors"]["June"]["smile"],0)
            self.assertNotIn("smile",shots[2]["actors"]["June"])
            self.assertTrue(shots[2]["actors"]["June"]["typing"])
            self.assertEqual(shots[5]["hands"],["June","Eli"])
            self.assertTrue(shots[5]["slide"])
            self.assertEqual(shots[5]["placement"],"table")
            self.assertEqual(shots[3]["actors"]["Eli"]["from"],"carry")
            self.assertEqual(shots[4]["actors"]["June"]["from"],"carry")
            self.assertIn("brass grid",plan["shots"][1]["view"])
            self.assertIn("glass entrance",plan["shots"][3]["view"])
            self.assertEqual(events[1]["at_sample"],(clock["starts"][2]+2)*FRAME)
            self.assertEqual(events[3]["at_sample"]-events[2]["at_sample"],len(tone)+3*FRAME)
            dry,_ = read_wav(path/"shot003-camera.wav")
            mix,_ = read_wav(path/"mix.wav")
            a = clock["starts"][2]*FRAME
            self.assertGreater(np.max(abs(mix[a:a+2*FRAME])),.02)
            self.assertEqual(np.max(abs(dry[:2*FRAME])),0)
            self.assertTrue(np.allclose(dry[2*FRAME:2*FRAME+len(tone)],tone,atol=.0001))

    def test_serial_keeps_the_two_roles_and_changes_one_look_after_the_cut(self):
        root = Path(__file__).resolve().parents[1]/"examples"/"spare-key"
        state = None
        for episode in range(1,5):
            result = screenplay((root/f"{episode:02}.txt").read_text(encoding="utf-8"),state)
            state = result["state"]
            self.assertEqual(len(state["history"]),episode)
            self.assertEqual({k:v["voice"] for k,v in state["people"].items()},
                             {"Eli":"Ryan","June":"Kristin"})
            if episode==3:
                prior = state
        self.assertEqual(len(result["shots"]),21)
        self.assertEqual(sum(len(s["lines"]) for s in result["shots"]),29)
        memory, reaction = result["shots"][5:7]
        self.assertEqual(memory["camera"], "insert")
        self.assertEqual(memory["props"], {"pendant": "Memory"})
        self.assertEqual(memory["visible"], [])
        self.assertEqual([line["mode"] for line in memory["lines"]], ["offscreen", "offscreen"])
        self.assertEqual(memory["lines"][-1]["delivery"], "across_cut")
        self.assertEqual((reaction["place"], reaction["visible"]), ("Corridor", ["June"]))
        self.assertEqual(result["shots"][1]["wardrobe"]["Eli"],prior["people"]["Eli"]["wardrobe"])
        self.assertNotEqual(result["shots"][3]["wardrobe"]["Eli"],prior["people"]["Eli"]["wardrobe"])
        self.assertEqual(prior["people"]["June"],state["people"]["June"])
        self.assertEqual(prior["props"]["key"]["owner"],"June")
        self.assertEqual(result["shots"][9]["props"],{"key":"Corridor"})
        self.assertEqual(state["props"]["key"]["owner"],"Corridor")
        self.assertEqual(state["props"]["envelope"]["owner"],"June")
        self.assertEqual(state["places"]["Landing"],prior["places"]["Landing"])
        self.assertEqual(result["shots"][13]["lines"][-1]["spoken_text"],"Ee-lie's father made me choose.")

    def test_continuation_needs_no_repeat_cast_or_scene_heading(self):
        prior = screenplay(STORY)["state"]
        for text in ("Inez: Hello.", " Glen (off): Wait.", "Wardrobe Glen: Suit\nGlen walks in.",
                     "  Camera: close\nGlen listens."):
            self.assertTrue(is_screenplay(text, prior))
        self.assertFalse(is_screenplay('Glen turns to Inez and says, "Wait."', prior))
        self.assertFalse(is_screenplay("It is 7:15 in the morning."))

    def test_pronunciation_travels_with_series_without_changing_printed_words(self):
        plan = screenplay("Cast Kay (Kristin): Dark hair\nPronounce Eli: Ee-lie\nINT. Room\nKay: Eli, is that Elisa?")
        line = plan["shots"][0]["lines"][0]
        self.assertEqual(line["text"],"Eli, is that Elisa?")
        self.assertEqual(line["spoken_text"],"Ee-lie, is that Elisa?")
        later = screenplay("Kay: Eli.",plan["state"])
        self.assertEqual(later["shots"][0]["lines"][0]["spoken_text"],"Ee-lie.")

    def test_story_state_and_camera_follow_the_script(self):
        plan = screenplay(STORY)
        first, reverse, transfer, station = plan["shots"]
        self.assertEqual(first["visible"],["Inez"])
        self.assertEqual(first["lines"][1]["delivery"],"across_cut")
        self.assertEqual(reverse["visible"],["Glen"])
        self.assertEqual(transfer["props"],{"ticket":"Inez"})
        self.assertEqual(station["props"],{"ticket":"Glen"})
        self.assertEqual(station["visible"],["Glen"])
        later = screenplay("Wardrobe Inez: Blue jacket.\nInez holds out her hand.\nInez: The ticket, please.",
                           plan["state"], offset=4)
        self.assertEqual(later["shots"][0]["wardrobe"]["Inez"],"Blue jacket.")
        self.assertEqual(later["shots"][0]["place"],"Station")
        self.assertEqual(later["shots"][0]["id"],"shot005")
        self.assertEqual(plan["state"]["people"]["Inez"]["wardrobe"],"Red coat.")

    def test_bad_names_are_rejected_before_render(self):
        for extra in ["Unknown: What?", "Holder ticket: Nobody", "Voice Glen: Someone", "Hold: -3"]:
            with self.subTest(extra=extra),self.assertRaises(ValueError):
                screenplay(STORY+"\n"+extra)

    def test_recast_keeps_face_and_voice_but_leaves_film_state_behind(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder)
            library = project/"library"
            plan = screenplay(STORY)
            cast(plan,library,{},{})
            (project/"looks").mkdir()
            for person in ("inez","glen"):
                Image.new("RGB",(8,12),"red").save(project/"looks"/f"face_{person}.png")
            freeze(project,plan,["face_inez","face_glen"])
            version = save_actor(project,library,"Inez","star")
            self.assertEqual(load_actor(library,"star")[0], version)
            other = screenplay("Cast Kay (Ryan): New face\nWardrobe Kay: Green suit\nINT. Bank\nKay: Hello.")
            sources = cast(other,library,{"Kay":version},{})
            self.assertEqual(set(sources),{"face_kay"})
            self.assertEqual(other["shots"][0]["lines"][0]["voice"],"Kristin")
            self.assertEqual(other["state"]["people"]["Kay"]["appearance"],"Dark curly hair.")
            self.assertEqual(other["shots"][0]["wardrobe"]["Kay"],"Green suit")
            self.assertEqual(other["state"]["props"],{})
            second = project/"second"
            second.mkdir()
            materialize(second,sources)
            freeze(second,other,sources)
            old = read_json(second/"continuity.json")
            sources["face_kay"].write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"changed reference"):
                load_actor(library,"star")
            episode = screenplay("Kay: Again.",old)
            inherited = cast(episode,library,{},{"Kay":"Ryan"},second)
            self.assertEqual(episode["shots"][0]["lines"][0]["voice"],"Ryan")
            self.assertEqual(set(inherited),{"face_kay"})
