import unittest

from takefive.prop_library import catalog, family, placement
from takefive.screenplay import screenplay, prose_input


class LibraryTests(unittest.TestCase):
    def test_every_portable_display_name_is_searchable(self):
        db = catalog()
        self.assertEqual(len(db.assets), 100)
        for key, item in db.assets.items():
            self.assertEqual(db.model(key)["revision"], item["revision"])
            if item["category"] != "Furniture":
                self.assertEqual(db.candidates("object", item["name"])[0], key)

    def test_story_vocabulary(self):
        db = catalog()
        for name, phrase, expected in (
            ("token", "brass hotel key with a red leather fob", "hotel_key"),
            ("key", "A vintage brass key on a long scarlet diamond-shaped fob", "hotel_key"),
            ("room_key", "a brass key", "hotel_key"),
            ("beep", "front desk bell", "bell"), ("coffee", "a teal ceramic mug", "mug"),
            ("present", "A closed velvet ring case", "ring_box"),
            ("blue", "A closed silver laptop", "laptop_closed"),
            ("board", "A computer keyboard", "keyboard"),
            ("call", "a telephone receiver", "handset")):
            self.assertEqual(db.candidates(name, phrase)[0], expected)
        self.assertFalse(db.candidates("miracle", "a brass orrery"))
        self.assertIn("open_ring_box", family("ring_box"))

    def test_scale_all_attachment_coordinates(self):
        db = catalog()
        original = db.model("tray")
        wide = db.model("tray", [92.42,32.25,7.8785])
        self.assertAlmostEqual(wide["anchors"]["left"][0], 2*original["anchors"]["left"][0])
        self.assertAlmostEqual(wide["surfaces"]["inside"][3], .8568)
        self.assertAlmostEqual(wide["surfaces"]["inside"][2], .01749)
        self.assertAlmostEqual(db.model("bookcase")["clearance"]["shelf_2"], .32)

    def test_notes_begin_at_the_next_beat(self):
        story = """Prop proposal: Velvet ring case
Asset proposal: ring_box
INT. Study
Place proposal: desk.top left
The @proposal rests here.
State @proposal: open_ring_box
The @proposal reveals a diamond.
"""
        first,second = screenplay(story)["shots"]
        self.assertEqual(first["prop_notes"]["proposal"],
                         dict(asset="ring_box",place=placement("desk.top left")))
        self.assertEqual(second["prop_notes"]["proposal"],dict(state="open_ring_box"))
        body,prior = prose_input("Prop mug: a mug\nAsset mug: mug\nRay takes @mug.",None)
        self.assertEqual(prior["prop_notes"]["mug"],dict(asset="mug"))
        self.assertEqual(body,"Ray takes @mug.")

    def test_bad_writer_instructions_are_errors(self):
        for row in ("Asset case: surprise", "Asset case: desk", "Place case: desk",
                    "Place case: desk.top diagonal", "Asset missing: radio",
                    "Place case: desk.top\nPlace case: table.top"):
            with self.assertRaisesRegex(ValueError, "Line"):
                screenplay(f"Prop case: Velvet ring box\n{row}\nINT. Office\nThe @case rests here.")
