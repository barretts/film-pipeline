"""A visual assessment should point to the retained frames and never confer acceptance."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from generation import visual_review as review
from takefive.casting import read_json
from takefive.script import dump


class PerformanceReview(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project=Path(temp.name)
        dump(self.project/"production.json",{})
        self.takes={}
        rows=[]
        for i,name in enumerate(("a","b")):
            path=self.project/(name+".mp4")
            path.write_bytes(name.encode())
            self.takes[name]=path
            rows.append(dict(id=name,frames=51,start=i*51,physical=dict(actor="Nia",item="book",
                             action="Nia closes the book",op="touch",contact=.62)))
        dump(self.project/"blocking.json",dict(shots=rows))

    def test_unavailable_never_marks_as_inspected(self):
        with patch.object(review,"engine",return_value=None):
            self.assertIn("unavailable",review.check_performance(self.project,self.takes)[0]["issue"])
        r=read_json(self.project/"performance-review.json")
        self.assertEqual((r["status"],r["shots"]),("unavailable",{}))

    def test_missing_item_flags_footage_and_preserves_observations(self):
        model=SimpleNamespace(model=Path("local.gguf"))
        results=({"observed":dict(comparison="mismatch",continuity="No book in frame")},
                 {"observed":dict(comparison="uncertain",continuity="Object is hidden")})
        def frames(clip,target,indices):
            self.assertEqual(indices,[0,25,31,50])
            target.write_bytes(clip.read_bytes())
        with patch.object(review,"strip",frames),patch.object(review,"observe",side_effect=results) as ask:
            flags=review.check_performance(self.project,self.takes,model=model)
        self.assertEqual([row["shot"] for row in flags],["a","b"])
        self.assertIn("No book",flags[0]["issue"])
        self.assertEqual(len(ask.call_args_list[1].args[1]),2)
        r=read_json(self.project/"performance-review.json")
        self.assertEqual(r["status"],"inspected")
        self.assertEqual(r["shots"]["b"]["start"],51)
        self.assertEqual((self.project/r["shots"]["b"]["strip"]).read_bytes(),b"b")
