"""Regressions for Last Gear direction, its spending limits and resumable Ume photographs."""
from decimal import Decimal
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"generation"))
import flux3
from takefive.script import dump


def reply(answer, cost=0.01):
    content = answer if isinstance(answer, str) else json.dumps(answer)
    return {"choices": [{"message": {"content": content}, "finish_reason": "stop"}], "usage": {"cost": cost}}


class Router:
    """Stand in for OpenRouter with a queue of chat replies."""
    replies, sent = [], []

    def __init__(self, env_file=None):
        pass

    def json(self, path):
        return {"data": [{"id": flux3.MODEL, "context_length": 100000,
                          "supported_parameters": ["max_completion_tokens"],
                          "pricing": {"prompt": "0.0000001", "completion": "0.0000002"}}]}

    def open(self, path, payload, timeout=None):
        Router.sent.append(payload)
        return io.BytesIO(json.dumps(Router.replies.pop(0)).encode())


class Workspace(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.folder = self.root/"film"
        self.folder.mkdir()
        self.library = self.root/"library"
        self.library.mkdir()
        dump(self.library/"continuity.json", {"references": {}})


class DirectionRequestTests(Workspace):
    def setUp(self):
        super().setUp()
        self.brief = self.root/"brief.md"
        self.brief.write_text("Direct the photographs.", encoding="utf8")
        self.args = SimpleNamespace(direct_sequence=True, direct_photos=False, env_file=None,
                                    budget_usd=None, max_output_tokens=None)
        Router.replies, Router.sent = [], []
        router = patch.object(flux3, "OpenRouter", Router)
        router.start()
        self.addCleanup(router.stop)

    def ask(self, stage="photo"):
        return flux3.ask(self.folder, stage, self.brief, {"script": "A Jeep crosses a ford."}, self.args)

    def test_an_unusable_paid_reply_is_set_aside_and_asked_again(self):
        Router.replies = [reply('{"shot001": "A rear-ri'), reply({"shot001": "ok"})]
        with self.assertRaisesRegex(ValueError, "unusable photo reply"):
            self.ask()
        self.assertFalse((self.folder/"photo-response.json").exists())
        self.assertEqual(len(list(self.folder.glob("photo-rejected-*.json"))), 1)
        self.assertEqual(self.ask(), {"shot001": "ok"})
        self.assertEqual(self.ask(), {"shot001": "ok"})
        self.assertEqual(len(Router.sent), 2)
        # Without a cap the request is the one earlier productions saved.
        self.assertEqual(Router.sent[0]["provider"], {"allow_fallbacks": False})
        self.assertNotIn("max_completion_tokens", Router.sent[0])

    def test_a_bad_reply_cached_by_an_earlier_version_no_longer_blocks_the_run(self):
        self.args.direct_sequence = False
        with self.assertRaisesRegex(ValueError, "Review photo-request.json"):
            self.ask()
        dump(self.folder/"photo-response.json", {"error": {"message": "Provider returned error"}, "usage": None})
        self.args.direct_sequence = True
        Router.replies = [reply({"shot001": "ok"})]
        self.assertEqual(self.ask(), {"shot001": "ok"})
        self.assertEqual(len(list(self.folder.glob("photo-rejected-*.json"))), 1)

    def test_changed_inputs_still_protect_a_paid_reply(self):
        Router.replies = [reply({"shot001": "ok"})]
        self.ask()
        self.brief.write_text("Direct something else.", encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Changed photo inputs"):
            self.ask()

    def test_the_budget_covers_the_whole_sequence(self):
        self.args.budget_usd = Decimal("0.05")
        Router.replies = [reply({"a": "b"}, 0.03), reply({"c": "d"}, 0.015)]
        self.ask("photo")
        self.ask("motion")
        self.assertEqual([sent["max_completion_tokens"] for sent in Router.sent], [99999, 50000])
        self.assertIn("max_price", Router.sent[0]["provider"])
        self.assertEqual(Router.sent[0]["response_format"], {"type": "json_object"})
        with self.assertRaisesRegex(ValueError, "cap does not cover"):
            self.ask("review")
        self.assertEqual(len(Router.sent), 2)
        # A saved reply stays valid when a later run brings a different cap.
        self.args.budget_usd = Decimal("9")
        self.assertEqual(self.ask("photo"), {"a": "b"})

    def test_a_token_limit_applies_without_a_budget(self):
        self.args.max_output_tokens = 4000
        Router.replies = [reply({"a": "b"})]
        self.ask()
        self.assertEqual(Router.sent[0]["max_completion_tokens"], 4000)


class OrientationTests(unittest.TestCase):
    def test_parts_and_longer_words_are_not_camera_claims(self):
        views = {"Jeep": {"camera_side": "rear-right"}, "car": {"camera_side": "front-left"}}
        text = "Rear-right view of the Jeep. Its front-left headlight glints. Lena wears a scarf."
        self.assertEqual(flux3.orientation_conflicts(text, views), [])

    def test_a_contradicting_side_is_still_reported(self):
        views = {"Jeep": {"camera_side": "rear-right"}}
        self.assertEqual(flux3.orientation_conflicts("Front-left view of the Jeep.", views),
                         ["Jeep requires rear-right, prompt states ['front-left']"])
        self.assertEqual(flux3.orientation_conflicts("The Jeep hits the ford.", views),
                         ["Jeep requires rear-right, prompt states []"])

    def test_a_moving_shot_may_name_the_side_it_ends_on(self):
        opening = {"Jeep": {"camera_side": "rear-right"}}
        ending = {"Jeep": {"camera_side": "front-right"}}
        text = "Rear-right view of the Jeep. The camera swings to a front-right view of the Jeep."
        self.assertTrue(flux3.orientation_conflicts(text, opening))
        self.assertEqual(flux3.orientation_conflicts(text, opening, ending), [])
        self.assertTrue(flux3.orientation_conflicts(text+" Then a rear-left view of the Jeep.", opening, ending))


def recipes(assets=()):
    """Bind two cast entries that share one photograph to every beat."""
    def fake(plan, *args, **options):
        shots = {beat["id"]: {"cast": ["look", "look"], "labels": ["road", "Lena", "Finn"]}
                 for beat in plan["shots"]}
        return {}, {"shots": shots}, set(assets)
    return fake


class ReviewedDirectionTests(Workspace):
    def setUp(self):
        super().setUp()
        dump(self.root/"recipe.json", {"example": "", "references": []})
        pose = {"subject_views": {"Jeep": {"camera_side": "rear-right"}}}
        self.manifest = {"fps": 24, "shots": [dict(id=name, frames=72, first=pose, last=pose, label=name)
                                              for name in ("shot001", "shot002")]}
        photo = "Rear-right view of the Jeep. " + " ".join(f"<ref_image_{i}>" for i in range(6))
        self.photos = {name: photo for name in ("shot001", "end_shot001", "shot002", "end_shot002")}
        motion = "Rear-right view of the Jeep. Follow <Video 1> with <Picture 1> and <Picture 2>."
        self.reviewed = self.root/"reviewed"
        self.reviewed.mkdir()
        dump(self.reviewed/"prompts.json", self.photos)
        dump(self.reviewed/"motion-prompts.json", {"shot001": motion, "shot002": motion})
        self.args = SimpleNamespace(flux3=self.root/"recipe.json", photo_library=self.library,
                                    reviewed_prompts=self.reviewed, direct_sequence=False, direct_photos=False,
                                    seed=None, style="", preview=True, sample=None)

    def direct(self, assets=()):
        with patch("story_pictures.episode_recipes", recipes(assets)):
            return flux3.direct(self.folder, self.manifest, "", self.args, {"shots": [{"id": "shot001"}]})

    def test_one_beat_covers_several_cuts_and_every_cast_entry_is_numbered(self):
        photos, motion = self.direct()
        self.assertEqual(set(photos), set(self.photos))
        self.assertEqual(set(motion), {"shot001", "shot002"})

    def test_a_reference_missing_from_the_library_is_named(self):
        with self.assertRaisesRegex(ValueError, "no frozen photograph for prop_canteen"):
            self.direct({"prop_canteen"})

    def test_an_incomplete_reviewed_folder_is_reported(self):
        del self.photos["end_shot002"]
        dump(self.reviewed/"prompts.json", self.photos)
        with self.assertRaisesRegex(ValueError, "Missing or extra photos directions"):
            self.direct()


class Ume:
    """Stand in for the Ume queue. A job finishes as soon as it is submitted."""

    def __init__(self, root):
        self.root, self.posts, self.history, self.down = root, [], {}, False

    def __call__(self, route, body=None):
        if route == "queue":
            return {"queue_running": [], "queue_pending": []}
        if route == "prompt":
            name = body["prompt"]["16"]["inputs"]["filename_prefix"].split("/")[-1]
            self.posts.append(name)
            output = self.root/"output"
            output.mkdir(exist_ok=True)
            (output/(name+".png")).write_bytes(name.encode())
            pid = f"job{len(self.posts)}"
            self.history[pid] = {"status": {"status_str": "success"},
                                 "outputs": {"16": {"images": [{"subfolder": "", "filename": name+".png"}]}}}
            return {"prompt_id": pid}
        if route.startswith("history/"):
            if self.down:
                raise RuntimeError("interrupted")
            pid = route.split("/")[1]
            return {pid: self.history[pid]} if pid in self.history else {}
        return {}


class PhotographTests(Workspace):
    def test_an_interrupted_job_is_collected_without_a_second_request(self):
        dump(self.root/"recipe.json", {"references": [],
                                       "graph": {"4": {"inputs": {}}, "6": {"inputs": {}}, "16": {"inputs": {}}}})
        (self.folder/"looks").mkdir()
        for name in ("open.png", "end.png"):
            (self.folder/name).write_bytes(name.encode())
        manifest = {"shots": [dict(id="shot001", opening="open.png", ending="end.png", first={}, last={}, label="")]}
        args = SimpleNamespace(flux3=self.root/"recipe.json", photo_library=self.library,
                               endpoints={"shot001": "opening", "end_shot001": "ending"})
        ume = Ume(self.root)
        with patch.object(flux3, "UME", self.root), patch.object(flux3, "api", ume), \
                patch.object(flux3.time, "sleep"):
            ume.down = True
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                flux3.photographs(self.folder, manifest, args, [])
            ume.down = False
            flux3.photographs(self.folder, manifest, args, [])
            self.assertEqual(ume.posts, ["shot001", "end_shot001"])
            self.assertEqual((self.folder/"looks"/"shot001.png").read_bytes(), b"shot001")
            flux3.photographs(self.folder, manifest, args, [])
            self.assertEqual(ume.posts, ["shot001", "end_shot001"])


if __name__ == "__main__":
    unittest.main()
