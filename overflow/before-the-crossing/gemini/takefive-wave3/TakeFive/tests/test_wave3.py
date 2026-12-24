"""Unit tests for Wave 3 (Milestones 6 & 7): BudgetLedger, Local GGUF Director, Alignment, Turnarounds, Unsloth SFT."""
import json
from pathlib import Path
import tempfile
import unittest

from takefive.budget import BudgetExceededError, BudgetLedger
from takefive.local_director import (
    CUDA_LLAMA_DLL_PATTERNS,
    llama_command,
    replan_dirty_beats,
)
from takefive.alignment import WordSpan, find_cut_sample, phrase_timings_from_words
from takefive.turnarounds import build_actor_v2_manifest, resolve_actor_view, select_view_for_yaw
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
from export_unsloth_sft import collect_examples


class Wave3Tests(unittest.TestCase):
    def test_budget_ledger_reservation_settlement_and_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = BudgetLedger(Path(tmp) / "budget.json", cap_usd=1.00)
            t1 = ledger.reserve("api:openrouter", "director", 0.40)
            self.assertEqual(ledger.totals()["reserved_usd"], 0.40)
            ledger.settle(t1, 0.12, provider_receipt_id="gen-1")
            self.assertEqual(ledger.totals()["spent_usd"], 0.12)
            self.assertEqual(ledger.totals()["remaining_usd"], 0.88)

            with self.assertRaises(BudgetExceededError):
                ledger.reserve("api:image", "stills", 0.90)

            t2 = ledger.reserve("api:tts", "voice", 0.20)
            ledger.release(t2)
            self.assertEqual(ledger.totals()["committed_usd"], 0.12)

    def test_local_gguf_command_and_partial_dirty_beat_replanning(self):
        cmd = llama_command(Path("llama-completion.exe"), Path("qwen3-8b.gguf"), Path("s.json"), Path("p.txt"), gpu_layers=99)
        self.assertIn("-ngl", cmd)
        self.assertEqual(cmd[cmd.index("-ngl") + 1], "99")
        self.assertIn("ggml-cuda*.dll", CUDA_LLAMA_DLL_PATTERNS)

        beats = [{"id": "b1"}, {"id": "b2"}, {"id": "b3"}]
        schema = {"type": "object", "properties": {b["id"]: {"type": "object"} for b in beats}}
        saved = {
            "b1": {"coverage": "angled", "reason": "Frozen opening."},
            "b2": {"coverage": "shoulder", "reason": "Old b2."},
            "b3": {"coverage": "tight", "reason": "Frozen closing."},
        }
        seen_payloads = []

        def fake_planner(payload, sub_schema):
            seen_payloads.append((payload, sub_schema))
            return {"b2": {"coverage": "tight", "reason": "Updated b2."}}

        merged = replan_dirty_beats(beats, schema, saved, ["b2"], fake_planner)
        self.assertEqual(merged["b1"], saved["b1"])
        self.assertEqual(merged["b3"], saved["b3"])
        self.assertEqual(merged["b2"]["reason"], "Updated b2.")
        self.assertEqual(set(seen_payloads[0][0]["frozen_neighbor_decisions"]), {"b1", "b3"})
        self.assertEqual(list(seen_payloads[0][1]["properties"]), ["b2"])

    def test_whisper_word_alignment_for_cut_and_captions(self):
        words = [
            WordSpan("You", 0.10, 0.25),
            WordSpan("held", 0.28, 0.52),
            WordSpan("my", 0.60, 0.78),
            WordSpan("hand.", 0.80, 1.15),
        ]
        # Midpoint between "held" end (0.52s) and "my" start (0.60s) is 0.56s = 26,880 samples
        cut = find_cut_sample("You held my hand.", "my hand.", words, total_samples=48000 * 2)
        self.assertEqual(cut, round(0.56 * 48000))

        timings = phrase_timings_from_words(["You held", "my hand."], words, clip_start_sample=48000, clip_end_sample=105600)
        self.assertEqual(len(timings), 2)
        self.assertAlmostEqual(timings[0][0], 1.10, places=2)
        self.assertAlmostEqual(timings[1][0], 1.60, places=2)

    def test_turnaround_v2_manifest_and_yaw_view_selection(self):
        self.assertEqual(select_view_for_yaw(10.0), "front")
        self.assertEqual(select_view_for_yaw(-42.0), "three_quarter")
        self.assertEqual(select_view_for_yaw(80.0), "profile")

        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            front = d / "portrait.png"
            tq = d / "three_quarter.png"
            prof = d / "profile.png"
            voice = d / "voice_ref.wav"
            for p in (front, tq, prof, voice):
                p.write_bytes(p.name.encode("utf-8"))
            m = build_actor_v2_manifest(
                appearance="Copper bob", voice="Kristin",
                front_png=front, three_quarter_png=tq, profile_png=prof, voice_ref_wav=voice,
            )
            self.assertEqual(m["format"], 2)
            self.assertEqual(resolve_actor_view(d, m, 5.0), front)
            self.assertEqual(resolve_actor_view(d, m, 45.0), tq)
            self.assertEqual(resolve_actor_view(d, m, -85.0), prof)

    def test_unsloth_sft_exporter_harvests_approved_runs_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            rev = Path(tmp) / "spare-key" / "e01" / "abc123"
            rev.mkdir(parents=True)
            (rev / "run.json").write_text(json.dumps({"sha256": "ok"}), encoding="utf-8")
            (rev / "director.json").write_text(json.dumps({
                "title": "The Guest",
                "state": {"people": {"June": {}, "Eli": {}}},
                "shots": [{"id": "b1", "place": "Lobby", "visible": ["June"], "action": "Smiles.", "camera": "close", "lines": []}],
                "scene_direction": {"model": "deepseek/deepseek-v4-flash-0731", "decisions": {"b1": {"coverage": "angled"}}},
            }), encoding="utf-8")
            rows = collect_examples(Path(tmp), "System prompt")
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["messages"][0]["role"], "system")
            self.assertIn("angled", rows[0]["messages"][2]["content"])


if __name__ == "__main__":
    unittest.main()
