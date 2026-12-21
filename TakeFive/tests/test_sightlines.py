from copy import deepcopy
from math import pi
import unittest

from takefive import sightlines


class TravellingCamera(unittest.TestCase):
    def test_speaker_framing_includes_the_grip_on_either_side(self):
        self.assertEqual(sightlines.hand_pan(52,1.63,1.6,.1),0.)
        self.assertEqual(sightlines.hand_pan(52,1.63,-.5,-.3),0.)
        for sign in (-1,1):
            pan=sightlines.hand_pan(52,1.63,1.55,sign*.355)
            self.assertGreater(sign*pan,0.)
            half_width=1.63*10.125/52
            self.assertLessEqual(abs(pan),.44*half_width)
            horizontal=(sign*.355/1.55-pan/1.63)/(1+(sign*.355/1.55)*(pan/1.63))
            self.assertLess(abs(horizontal),.8*10.125/52)

    def setUp(self):
        self.room=dict(fixtures={
            "stock":dict(xy=[0,-2.35],size=[2.5,.40,2.1],form="display",yaw=.0,local_width=2.5,local_depth=.4),
            "table":dict(xy=[0,-.8],size=[3,.4,.88],form="table",yaw=.0,local_width=3,local_depth=.4)})
        self.marks=[((x,0,1.05),[(x,0,1.58),(x+.2,0,1.21)]) for x in (-1.9,-.8,0,.8,1.9)]

    def test_only_the_middle_of_a_camera_path_hits_a_fixture(self):
        camera=(0,-2.7,.5)
        before=deepcopy((self.room,self.marks))
        self.assertFalse(sightlines.choose(self.room,self.marks[::4],camera,38))
        chosen=sightlines.choose(self.room,self.marks,camera,38)
        self.assertEqual(chosen["clearance"]["obstacle"],"stock")
        self.assertLess(chosen["lens"],38)
        self.assertEqual((self.room,self.marks),before)
        for point,subjects in self.marks:
            eye=tuple(a+b for a,b in zip(point,chosen["track_offset"]))
            for subject in subjects:
                self.assertIsNone(sightlines.obstruction(eye,subject,list(sightlines.furniture(self.room))))
        self.assertEqual(sightlines.choose(self.room,self.marks,camera,38,locked=True)["lens"],38)

    def test_height_and_rotation_are_used(self):
        doorway=[("case",1.15,(0.,-1.,1.,.2,pi/4))]
        self.assertIsNone(sightlines.obstruction((0,-2,1.6),(0,0,1.25),doorway))
        self.assertEqual(sightlines.obstruction((0,-2,1.1),(0,0,1.0),doorway),"case")
        self.assertIsNone(sightlines.obstruction((1.2,-1.1,1),(1.2,0,1),doorway))

    def test_cannot_cover_an_actor_inside_a_cabinet(self):
        with self.assertRaisesRegex(ValueError,"stock"):
            sightlines.choose(self.room,[((0,-2.35,1.),[(0,-2.35,1.4)])],(0,-2,.5),38)
