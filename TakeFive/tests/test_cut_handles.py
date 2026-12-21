"""Editorial changes use retained native frames and preserve the production clock."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

from takefive import handles


class TestCut(unittest.TestCase):
    def setUp(self):
        self.clock=dict(starts=[0,42,100],lengths=[42,58,54],frames=154,rate=48000,fps=24)
        self.media={"a":dict(head=2,tail=4),"b":dict(head=3,tail=6),"c":dict(head=5,tail=9)}

    def test_handles_move_both_joins_without_moving_the_scene_clock(self):
        timing,windows=handles.cuts(list("abc"),self.clock,{"a":-3,"b":5},self.media)
        self.assertEqual(timing["lengths"],[39,66,49])
        self.assertEqual(timing["starts"],[0,39,105])
        self.assertEqual(self.clock["lengths"],[42,58,54])
        self.assertEqual(sum(timing["lengths"]),self.clock["frames"])
        self.assertEqual([windows[n]["first"] for n in "abc"],[0,0,5])
        self.assertTrue(windows["b"]["expanded"])
        self.assertFalse(windows["c"]["expanded"])
        with self.assertRaisesRegex(ValueError,"a has 4 tail frames.*needs 3 additional"):
            handles.cuts(list("abc"),self.clock,{"a":7},self.media)
        with self.assertRaisesRegex(ValueError,"b has 3 head"):
            handles.cuts(list("abc"),self.clock,{"a":-4},self.media)
        with self.assertRaisesRegex(ValueError,"No cut follows"):
            handles.cuts(list("abc"),self.clock,{"c":2},self.media)

    def test_capture_preserves_batch_index_and_uses_same_decoded_output(self):
        graph={"1":dict(class_type="VAEDecode",inputs={}),
               "2":dict(class_type="ImageFromBatch",inputs=dict(image=["1",0],batch_index=5,length=54))}
        record=handles.capture(graph,"test")
        self.assertEqual(record,dict(head=5,length=54,output="4"))
        self.assertEqual(graph["3"]["inputs"]["images"],["1",0])
        self.assertEqual(graph["4"]["class_type"],"SaveVideo")
        self.assertEqual(len([n for n in graph.values() if n["class_type"]=="VAEDecode"]),1)

    @patch.object(handles,"count",return_value=64)
    def test_changed_source_is_never_used_as_a_handle(self,count):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            cut,full=root/"cut.mp4",root/"long.mp4"
            cut.write_bytes(b"cut")
            full.write_bytes(b"full")
            handles.remember(cut,full,dict(head=4,length=54),root)
            retained,h,t=handles.window(cut,54,root)
            self.assertEqual((h,t),(4,6))
            self.assertEqual(retained.read_bytes(),b"full")
            retained.write_bytes(b"unexpected")
            count.return_value=54
            self.assertEqual(handles.window(cut,54,root),(cut,0,0))

    def test_only_camera_stems_trim_and_pad_at_the_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            for name,length in zip("abc",self.clock["lengths"]):
                with wave.open(str(folder/(name+"-camera.wav")),"wb") as f:
                    f.setparams((1,2,48000,0,"NONE",""))
                    f.writeframes(b"".join(bytes([i+1])*4000 for i in range(length)))
            clock,_=handles.cuts(list("abc"),self.clock,{"a":-3,"b":5},self.media)
            handles.camera_stems(folder,list("abc"),dict(timing=clock,source_timing=self.clock))
            for name,length in zip("abc",clock["lengths"]):
                with wave.open(str(folder/(name+"-camera.wav")),"rb") as f:
                    self.assertEqual(f.getnframes(),length*2000)
                    data=f.readframes(f.getnframes())
                    if name=="b":
                        self.assertEqual(data[:12000],bytes(12000))
                        self.assertEqual(data[12000],1)
                        self.assertEqual(data[-20000:],bytes(20000))
                    if name=="c":
                        self.assertEqual(data[0],6)
