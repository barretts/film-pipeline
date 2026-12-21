"""Only retry a likely copied final photo when the stage requires a substantial change."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from PIL import Image

from generation import physical_photos as photos
from takefive.script import dump
from takefive.casting import read_json


class ObjectTransferTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)
        (self.path/"looks").mkdir()
        self.shot=dict(id="lift",camera=dict(view="insert"),physical=dict(op="take",item="book"))
        self.specs=dict(shots=dict(lift={},end_lift=dict(prompt="Grip",seed=7)))
        self.frames=[dict(objects=dict(book=[x,.5,1.])) for x in (.15,.5,.76)]
        self.picture("lift",72)
        self.picture("end_lift",75)
        dump(self.path/"opening-takes.json",dict(end_lift=dict(key="old")))
        self.render=Mock()

    def picture(self,key,value):
        Image.new("RGB",(90,160),(value,)*3).save(self.path/"looks"/(key+".png"))

    def review(self,locked=()):
        return photos.review_transfers(self.path,None,dict(shots=[self.shot]),self.specs,
                                       dict(lift=dict(projection=self.frames)),locked,self.render)

    def test_one_retry_stores_original_and_new_recipe(self):
        self.render.side_effect=lambda *a,**kw:self.picture("end_lift",200)
        self.assertEqual(self.review(),[])
        self.render.assert_called_once()
        self.assertEqual(list(self.render.call_args.kwargs["replacements"]),["end_lift"])
        row=read_json(self.path/"transfer-review.json")["lift"]
        self.assertEqual(row["replaced"],dict(key="old"))
        self.assertNotEqual(row["recipe"]["seed"],7)
        self.assertFalse(row["selected"]["near_copy"])
        self.assertEqual(self.specs["shots"]["end_lift"]["seed"],7)

    def test_second_copy_is_flagged_not_retried_again(self):
        self.assertEqual(self.review()[0]["shot"],"lift")
        self.render.assert_called_once()

    def test_a_little_finger_movement_does_not_count_as_an_object_transfer(self):
        im=Image.new("RGB",(180,320),(72,)*3)
        im.paste((180,)*3,(0,0,180,14))
        im.save(self.path/"looks"/"end_lift.png")
        self.assertTrue(self.review())
        self.render.assert_called_once()

    def test_never_replace_manual_or_imported_poses(self):
        self.assertEqual(self.review({"lift"})[0]["shot"],"lift")
        self.specs["shots"]["end_lift"]["import_sha256"]="user"
        self.assertTrue(self.review())
        self.render.assert_not_called()

    def test_excludes_returning_taps_occlusions_small_displacement_and_distinct_photos(self):
        self.shot["physical"]["op"]="touch"
        self.assertEqual(self.review(),[])
        self.shot["physical"]["op"]="place"
        target=self.frames[-1]["objects"]["book"]
        for x in (.18,1.2):
            target[0]=x
            self.assertEqual(self.review(),[])
        target[0]=.75
        target[2]=-1
        self.assertEqual(self.review(),[])
        target[2]=1
        self.picture("end_lift",170)
        self.assertEqual(self.review(),[])
        self.render.assert_not_called()
