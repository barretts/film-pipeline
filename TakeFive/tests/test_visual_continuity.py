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

    def test_actor_obscuring_contact_changes_camera_once_and_never_moves_the_hand(self):
        shot=dict(id="a",camera=dict(view="insert",framing="detail"),props={"key":"person"},
                  physical={"contact":.48},actors={})
        timeline={"a":{"projection":[dict(objects={"key":[.5,.5,1.]},obstructions={"key":"K / Hair"})]*3}}
        stage=dict(shots=[shot])
        self.assertEqual(episode.verify_framing(stage,timeline,True),["a"])
        self.assertEqual(shot["camera"]["framing"],"overhead")
        self.assertEqual(shot["physical"],{"contact":.48})
        with self.assertRaisesRegex(ValueError,"hidden"):
            episode.verify_framing(stage,timeline,True)
