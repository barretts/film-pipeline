"""Exercise portrait mastering with real video and a continuous soundtrack."""
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

from takefive.audio import save_wav
from takefive.finishing import finish
from takefive.production import ffmpeg, verify_film
from takefive.script import dump


class VerticalEditTests(unittest.TestCase):
    def test_portrait_padding_is_trimmed_and_board_preserves_orientation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            names = ["speaker", "listener"]
            dump(root/"scene.json", {"shots": [{"id": key} for key in names]})
            timing = {"frames": 24, "lengths": [10,14], "starts": [0,10]}
            dump(root/"render.json", {"width": 180, "height": 320, "timing": timing, "shot_keys": {}})
            save_wav(root/"mix.wav", np.sin(2*np.pi*330*np.arange(48000)/48000) * .25)
            (root/"edit.ffconcat").write_text("ffconcat version 1.0\nfile shots/speaker.mp4\nfile shots/listener.mp4\n")
            footage = root/"raw.mp4"
            ffmpeg("-f", "lavfi", "-i", "testsrc2=size=176x320:rate=24", "-frames:v", "22",
                   "-c:v", "libx264", "-threads", "1", footage)
            takes = dict.fromkeys(names, footage)
            edit = finish(root,root/"edits",takes,"portrait test")
            self.assertEqual(verify_film(edit/"film.mp4",24,180,320)["seconds"], 1.0)
            with self.assertRaises(ValueError):
                verify_film(edit/"film.mp4",24,180)
            with Image.open(edit/"board.jpg") as board:
                self.assertEqual(board.size, (360,346))
            self.assertEqual(finish(root,root/"edits",takes,"portrait test"), edit)
