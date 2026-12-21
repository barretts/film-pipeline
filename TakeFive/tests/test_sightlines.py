from copy import deepcopy
from math import pi
import unittest

from takefive import sightlines


class ContactCamera(unittest.TestCase):
    def test_preserve_clear_angles_and_expose_counter_space_between_objects(self):
        from takefive.workshop import blueprint
        from math import atan2, degrees, hypot
        objects={k:dict(form=f,model=blueprint(dict(form=f,color="blue")))
                 for k,f in (("drink","cylinder"),("device","reader"))}
        world=dict(room=dict(fixtures={"desk":dict(yaw=0.)}),objects=objects)
        clip=dict(at="desk",target="device",item="card")
        state=dict(items={k:dict(holder="desk",yaw=0.,xyz=[x,y,1.035])
                          for k,x,y in [("drink",-.036,-.075),("device",.148,-.163)]})
        original=deepcopy(state)
        primary=(1.,-.28,.61)
        alternate=(1.,-.51,.99)
        aim=(.104,-.224,1.218)
        def select(view):
            return sightlines.contact_angle(world,clip,state,aim,.909,32,view,1)
        def gap(view):
            bounds=[sightlines.silhouette(objects[n],v) for n,v in state["items"].items()]
            return 384*sightlines.projected_gap(*bounds,aim,.909,view,32)
        self.assertLess(gap(primary),0.)
        clear=select(primary)
        self.assertGreater(gap(clear),8.)
        self.assertTrue(20.<degrees(atan2(clear[2],hypot(*clear[:2])))<48.)
        self.assertEqual(select(alternate),alternate)
        self.assertEqual(state,original)
        state["items"]["drink"]["holder"]="A"
        self.assertEqual(select(primary),primary)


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
