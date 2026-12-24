"""Unit tests for Wave 2 (Milestones 4 & 5): IR, Asset DAG, Image Providers, Sets Kits, Dailies, Doctor."""
import json
from pathlib import Path
import tempfile
import unittest

from takefive.ir import AssetNode, EyelineVector, StillIntent, resolve_asset_dag, export_json_schema
from takefive.image_providers import (
    ComfyWorkflowTemplateProvider,
    Flux2KleinLocalProvider,
    compile_prompt,
    get_image_provider,
)
from steering.sets_kits import compute_eyeline_vector, infer_prop_shape, infer_room_kit
from takefive.dailies import build_review_html
from takefive.doctor import run_doctor


class Wave2Tests(unittest.TestCase):
    def test_asset_dag_topological_order_and_cycle_rejection(self):
        assets = {
            "cabin": AssetNode(id="cabin", kind="location", label="Cabin", description="Polar room", references=["desk"]),
            "desk": AssetNode(id="desk", kind="prop", label="Desk", description="Birch desk"),
            "charger": AssetNode(id="charger", kind="prop", label="Charger", description="Cradle", parent="desk", references=["walkie"]),
            "walkie": AssetNode(id="walkie", kind="prop", label="Walkie", description="Handheld radio"),
        }
        order = resolve_asset_dag(assets)
        self.assertLess(order.index("desk"), order.index("cabin"))
        self.assertLess(order.index("walkie"), order.index("charger"))
        self.assertLess(order.index("desk"), order.index("charger"))

        assets["walkie"] = AssetNode(id="walkie", kind="prop", label="Walkie", description="Radio", references=["charger"])
        with self.assertRaisesRegex(ValueError, "Cyclic"):
            resolve_asset_dag(assets)

    def test_still_intent_and_flux_graph_decoupling(self):
        intent = StillIntent(
            beat_id="suite_reveal",
            width=576,
            height=1024,
            seed=4105,
            style="35mm drama",
            location_name="Suite",
            location_description="Hotel bedroom at midnight",
            framing="medium close-up",
            action_pose="June holds the envelope",
            visible_cast=["June"],
            eyeline=EyelineVector(horizontal_deg=-18.0, vertical_deg=-10.0, screen_side="left", target_name="Eli"),
            location_plate="set_suite.png",
            cast_refs=["look_june.png"],
        )
        prompt, refs = compile_prompt(intent)
        self.assertIn("screen left", prompt)
        self.assertIn("downward", prompt)
        self.assertEqual(len(refs), 2)

        provider = Flux2KleinLocalProvider()
        graph, save_node, _ = provider.build_graph(intent)
        self.assertEqual(graph[save_node]["class_type"], "SaveImage")
        self.assertIn("properties", export_json_schema(StillIntent))

    def test_comfy_workflow_template_provider_substitutes_placeholders(self):
        with tempfile.TemporaryDirectory() as tmp:
            tpl = Path(tmp) / "custom_depth.json"
            tpl.write_text(json.dumps({
                "1": {"class_type": "CLIPTextEncode", "inputs": {"text": "{{prompt}}"}},
                "2": {"class_type": "LoadImage", "inputs": {"image": "{{depth_image}}"}},
                "3": {"class_type": "RandomNoise", "inputs": {"noise_seed": "{{seed}}"}},
                "save": {"class_type": "SaveImage", "inputs": {"filename_prefix": "out"}},
            }), encoding="utf-8")
            provider = get_image_provider("local:comfy-workflow", workflow_path=tpl)
            self.assertIsInstance(provider, ComfyWorkflowTemplateProvider)
            intent = StillIntent(
                beat_id="corridor_01", width=576, height=1024, seed=77,
                style="35mm", location_name="Corridor", location_description="Dark hall",
                framing="close", action_pose="Eli pauses", blender_depth="depth_01.png",
            )
            graph, _ = provider.materialize_graph(intent)
            self.assertIn("Eli pauses", graph["1"]["inputs"]["text"])
            self.assertEqual(graph["2"]["inputs"]["image"], "depth_01.png")
            self.assertEqual(graph["3"]["inputs"]["noise_seed"], 77)

    def test_room_kits_and_3d_eyelines(self):
        self.assertEqual(infer_room_kit("Suite", "Carved walnut bed and nightstand"), "bedroom")
        self.assertEqual(infer_room_kit("Corridor", "Upstairs hallway"), "corridor")
        self.assertEqual(infer_room_kit("Lobby", "Walnut reception desk"), "counter_lobby")
        self.assertEqual(infer_room_kit("Platform", "Wet paving stones outside"), "exterior")
        self.assertEqual(infer_prop_shape("room_key", "brass key on red fob"), "small_hardware")
        self.assertEqual(infer_prop_shape("walkie", "handheld radio"), "handset")

        # Camera at (0, -2, 1.5) looking +Y at subject at (0, 0, 1.6); partner is to the right (+X) and seated lower
        eye = compute_eyeline_vector((0, -2, 1.5), (0, 0, 1.6), (0, 0, 1.6), (1.2, 0.2, 1.15), "Kate")
        self.assertEqual(eye["screen_side"], "right")
        self.assertGreater(eye["horizontal_deg"], 15.0)
        self.assertLess(eye["vertical_deg"], -10.0)

    def test_dailies_html_and_doctor(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "scene.json").write_text(json.dumps({
                "title": "The Spare Key — Ep 5",
                "shots": [{"id": "beat_suite_01", "place": "Suite", "camera": "close", "action": "June reads."}]
            }), encoding="utf-8")
            (proj / "run.json").write_text(json.dumps({
                "gpu_board_wh": 12.4, "peak_board_mib": 14800, "api_cost_usd": 0.012, "lip_sync": "native"
            }), encoding="utf-8")
            html_path = build_review_html(proj)
            text = html_path.read_text(encoding="utf-8")
            self.assertIn("The Spare Key — Ep 5", text)
            self.assertIn("beat_suite_01", text)
            self.assertIn("--retake beat_suite_01=", text)

            report = run_doctor(proj)
            self.assertIn("checks", report)


if __name__ == "__main__":
    unittest.main()
