"""Unit tests for Wave 1 (Milestones 1, 2 & 3): Audio/Voice Providers, H3 Batching, Beat IDs, Framing Rescue."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from takefive.voice_providers import (
    RATE,
    FRAME,
    natural_shot_frames,
    normalize_voice_level,
    resample_48k,
    should_apply_room_echo,
    trim_silence,
    write_wav_mono,
    read_wav_mono,
)
from takefive.motion_providers import (
    batch_h3_shots,
    comfy_engine_flags,
    h3_profile_for_shot,
    resolve_motion_provider,
)
from takefive.beat_ids import (
    assign_beat_ids,
    per_shot_guide_compatible,
    scene_active_cast,
    stable_seed,
)
from takefive.framing_rescue import active_framing_for_takes, load_framing_overrides


class Wave1Tests(unittest.TestCase):
    def test_polyphase_resample_and_silence_trim(self):
        # 1.0s sine at 22050 Hz padded with 0.3s leading/trailing silence
        sr = 22050
        t = np.arange(sr) / sr
        tone = 0.25 * np.sin(2 * np.pi * 440.0 * t)
        padded = np.concatenate([np.zeros(int(sr * 0.3)), tone, np.zeros(int(sr * 0.3))])
        up = resample_48k(padded, sr, RATE)
        self.assertAlmostEqual(len(up), int(RATE * 1.6), delta=10)
        trimmed = trim_silence(up, RATE, lead_ms=35.0, tail_ms=70.0)
        # Should be ~1.105s (1.0s tone + 0.035s lead + 0.070s tail), not 1.6s
        self.assertLess(len(trimmed), int(RATE * 1.15))
        self.assertGreater(len(trimmed), int(RATE * 1.05))
        normed = normalize_voice_level(trimmed)
        self.assertLessEqual(float(np.max(np.abs(normed))), 0.87)

        with tempfile.TemporaryDirectory() as tmp:
            wav_path = Path(tmp) / "test.wav"
            write_wav_mono(wav_path, normed, RATE)
            back, back_sr = read_wav_mono(wav_path)
            self.assertEqual(back_sr, RATE)
            self.assertEqual(len(back), len(normed))

    def test_natural_pacing_drops_legacy_floor_and_echo_skips_exteriors(self):
        # Short 0.6s reply ("I know.") should pace at ~1.4s (34 frames), not 4.2s (101 frames)
        frames = natural_shot_frames(int(0.6 * RATE), has_lines=True)
        self.assertEqual(frames, 34)
        # Long 3.5s line expands naturally to fit speech + lead + release
        long_frames = natural_shot_frames(int(3.5 * RATE), has_lines=True)
        self.assertGreaterEqual(long_frames, 96)
        self.assertFalse(should_apply_room_echo("EXT. Platform", "onscreen"))
        self.assertFalse(should_apply_room_echo("INT. Lobby", "radio"))
        self.assertTrue(should_apply_room_echo("INT. Lobby", "onscreen"))

    def test_h3_batching_and_profiles_and_no_cache_none(self):
        direction = {
            "s1": {"model": "ref2va"},
            "s2": {"model": "fl2va"},
            "s3": {"model": "ref2va", "adapter": {"name": "realism.safetensors"}},
            "s4": {"model": "fl2va"},
            "s5": {"model": "ref2va"},
        }
        ordered = batch_h3_shots(["s1", "s2", "s3", "s4", "s5"], direction)
        self.assertEqual(ordered, ["s2", "s4", "s1", "s5", "s3"])

        flags = comfy_engine_flags(cpu=False, reserve_vram_gb=1.0)
        self.assertNotIn("--cache-none", flags)
        self.assertIn("--lowvram", flags)

        voiced_ref = h3_profile_for_shot({"model": "ref2va"}, has_onscreen_speech=True)
        silent_ref = h3_profile_for_shot({"model": "ref2va"}, has_onscreen_speech=False)
        self.assertGreater(voiced_ref.steps, silent_ref.steps)
        self.assertLess(voiced_ref.sparsity, silent_ref.sparsity)
        self.assertEqual(resolve_motion_provider("b1", {"b1": "api:openrouter:kling"}), "api:openrouter:kling")

    def test_stable_beat_ids_survive_insertion_and_scene_scoped_cast_handles_3_characters(self):
        base_shots = [
            {"place": "Lobby", "visible": ["June"], "action": "June looks up.", "lines": [{"speaker": "June", "mode": "onscreen", "text": "Your wife checked in."}]},
            {"place": "Lobby", "visible": ["Eli"], "action": "Eli freezes.", "lines": [{"speaker": "Eli", "mode": "onscreen", "text": "I buried Rose."}]},
            {"place": "Suite", "visible": ["June"], "action": "June reads.", "lines": []},
            {"place": "Suite", "visible": ["Eli"], "action": "Eli listens.", "lines": []},
            {"place": "Corridor", "visible": ["Bellhop"], "action": "Bellhop knocks.", "lines": []},
        ]
        assign_beat_ids(base_shots)
        eli_id_before = base_shots[1]["beat_id"]
        eli_seed_before = stable_seed(4101, "motion", eli_id_before)

        # Insert a brand-new reaction beat right after Beat 0
        inserted = {"place": "Lobby", "visible": ["June"], "action": "June blinks.", "lines": [], "beat_anchor": "june_blink"}
        edited_shots = [dict(base_shots[0]), inserted, *[dict(s) for s in base_shots[1:]]]
        for s in edited_shots:
            s.pop("beat_id", None)
        assign_beat_ids(edited_shots)

        self.assertEqual(edited_shots[1]["beat_id"], "june_blink")
        self.assertEqual(edited_shots[2]["beat_id"], eli_id_before)
        self.assertEqual(stable_seed(4101, "motion", edited_shots[2]["beat_id"]), eli_seed_before)

        # Even though the episode has 3 characters (June, Eli, Bellhop), the Suite scene has only 2
        self.assertEqual(scene_active_cast(base_shots, 2), ["June", "Eli"])
        self.assertEqual(scene_active_cast(base_shots, 4), ["Bellhop"])

    def test_per_shot_guide_reuse_ignores_unrelated_new_prop(self):
        prior_stage = {
            "width": 216, "height": 384, "fps": 24,
            "sets": {"Lobby": {"kind": "interior"}},
            "cast": {"June": {"coat": "107555"}},
            "props": {"key": {"shade": "B92432"}},
        }
        new_stage = {
            **prior_stage,
            "props": {"key": {"shade": "B92432"}, "envelope": {"shade": "F3EAD9"}},
        }
        shot = {"set": "Lobby", "actors": {"June": {}}, "props": {"key": "June"}}
        self.assertTrue(per_shot_guide_compatible(prior_stage, new_stage, shot, shot))

    def test_framing_rescue_matches_take_hash_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "framing.json").write_text(json.dumps({
                "s1": {"for_take": "aaa", "moving_region": [[0, 0], [1, 0], [1, 1]]},
                "s2": {"for_take": "old_hash", "crop": [0, 0, 1, 1]},
            }), encoding="utf-8")
            overrides = load_framing_overrides(proj)
            active = active_framing_for_takes(overrides, {"s1": "aaa", "s2": "new_hash"})
            self.assertEqual(list(active), ["s1"])


if __name__ == "__main__":
    unittest.main()
