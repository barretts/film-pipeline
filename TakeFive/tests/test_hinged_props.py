"""A hinge has a fixed base, a moving edge, an operating hand and a persistent pose."""
from copy import deepcopy
from math import dist
import unittest

from generation.physical_photos import direction
from takefive import acting, choreography, stage_edits, workshop


def stage(operations=("open","look","close"),form="small_case",holder="Stand",**values):
    p = dict(form=form,asset="build",color="blue",start=holder,use="handheld",contents="empty",**values)
    p["model"] = workshop.check_model(workshop.blueprint(p,operations=operations))
    spec = dict(size="compact",walls={},fixtures={"Stand":dict(form="counter",area="center")},
                initial={"A":dict(station="Stand",side="behind"),"B":dict(station="Stand",side="front")},
                objects={"Object":p})
    events=[dict(id=str(i),actor="A",op=op,at="Stand",item="Object" if op!="look" else "none",
                 target="none",cue="none",action=op) for i,op in enumerate(operations)]
    room,clips=choreography.block(spec,events)
    shots=[dict(id=f"shot{i:03}",start=i*60,frames=60,physical=c) for i,c in enumerate(clips)]
    world=dict(room=room,objects=spec["objects"])
    acting.prepare_contacts(world,shots)
    return world,shots


class HingedPropTest(unittest.TestCase):
    def test_only_lid_moves_and_empty_lining_survives_the_reverse(self):
        world,shots=stage()
        case=world["objects"]["Object"]
        self.assertTrue(any(p.get("lid") for p in case["model"]["parts"]))
        opens,reverse,closes=[s["physical"] for s in shots]
        def sample(clip,t):
            return acting.sample(world,clip,t)["items"]["Object"]
        closed=sample(opens,0.)
        opened=sample(opens,1.)
        self.assertEqual(closed["lid"],0.)
        self.assertLess(opened["lid"],-1.57)
        for t in (0.,.5,1.):
            self.assertEqual(sample(opens,t)["xyz"],closed["xyz"])
            self.assertEqual(sample(reverse,t),opened)
        self.assertEqual(sample(closes,0.),opened)
        self.assertEqual(sample(closes,1.),closed)
        evidence=acting.check_contacts(world,shots)
        self.assertGreater(evidence[0]["travel_m"],.085)
        self.assertTrue(evidence[0]["opened"])
        self.assertFalse(evidence[-1]["opened"])
        self.assertNotIn("R",evidence[1]["hands"])
        self.assertIn("empty",direction(opens,world["objects"])[2].lower())
        self.assertIn("closed",direction(closes,world["objects"])[2].lower())

    def test_lip_and_hand_travel_on_the_same_arc_even_if_retimed(self):
        world,shots=stage(form="box")
        model=world["objects"]["Object"]["model"]
        stage_edits.prop(model,world["objects"]["Object"],"Object",dict(prop_scale={"Object":.85}))
        clip=shots[0]["physical"]
        clip["contact"]=.61
        radius=dist(model["anchors"]["hinge"],model["anchors"]["pull"])
        for t in (.61,.68,.75,.82):
            pose=acting.sample(world,clip,t)
            item=pose["items"]["Object"]
            hand=pose["people"]["A"]["hands"]["R"]
            self.assertAlmostEqual(hand["weight"],1.)
            pivot=[a+b for a,b in zip(item["xyz"],acting.offset((0,0),item["yaw"],*model["anchors"]["hinge"]))]
            self.assertAlmostEqual(dist(pivot,hand["point"]),radius)
        self.assertEqual(acting.sample(world,clip,.25)["items"]["Object"]["lid"],0.)
        acting.check_contacts(world,shots)

    def test_a_glance_uses_the_actual_object_and_releases_to_the_next_line(self):
        world,shots=stage()
        looks=shots[1]["physical"]
        looks["target"]="Object"
        def focus(t):
            return acting.sample(world,looks,t)["people"]["A"]["glance"]
        self.assertEqual(focus(0.)[2],0.)
        self.assertGreater(focus(.5)[1],.32)
        self.assertEqual(focus(.5)[2],1.)
        self.assertEqual(focus(1.)[2],0.)
        looks.update(also=[deepcopy(looks)],op="say",target="none")
        self.assertEqual(focus(.17)[2],1.)
        self.assertEqual(focus(.5)[2],0.)

    def test_held_case_keeps_a_supporting_hand(self):
        world,shots=stage(holder="A")
        hands=acting.check_contacts(world,shots)[0]["hands"]
        self.assertEqual(set(hands),{"L","R"})
        self.assertGreater(dist(hands["L"]["point"],hands["R"]["point"]),.012)

    def test_first_close_infers_an_open_book_and_rejects_a_false_second_close(self):
        world,shots=stage(("close",),form="book")
        self.assertLess(acting.sample(world,shots[0]["physical"],0.)["items"]["Object"]["lid"],-1.57)
        with self.assertRaisesRegex(ValueError,"already"):
            stage(("close","close"))
        with self.assertRaisesRegex(ValueError,"already"):
            stage(("open",),opened=True)

    def test_wrong_support_or_broken_hinge_stops_before_photography(self):
        with self.assertRaisesRegex(ValueError,"holding|reach"):
            stage(holder="B")
        world,shots=stage()
        broken=deepcopy(shots)
        broken[1]["physical"]["before"]["opened"]["Object"]=False
        with self.assertRaisesRegex(ValueError,"continuity"):
            acting.check_contacts(world,broken)
        with self.assertRaisesRegex(ValueError,"hinge"):
            stage(form="bottle")


if __name__=="__main__":
    unittest.main()
