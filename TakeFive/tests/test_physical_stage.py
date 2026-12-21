"""Physical positions are evaluated in metres, independently of images or camera descriptions."""
from copy import deepcopy
from math import dist
import unittest

from takefive import acting, choreography as movement, workshop


def specimen():
    cast = {"Iris":dict(station="Arch",side="outside"),"Ben":dict(station="Bench",side="behind")}
    design = dict(initial=cast,size="medium",walls={"back":"painting","left":"clock","right":"large window"},
                  fixtures={"Arch":dict(form="portal",area="near left"),
                            "Case":dict(form="display",area="back"),"Bench":dict(form="worktop",area="near right")})
    props = {}
    for label,form,owner,use in (("Bottle","can","Case","handheld"),("Badge","flat_card","Iris","carried"),
                             ("Meter","hand_tool","Ben","handheld"),("Pad","reader","Bench","fixed")):
        model = workshop.blueprint(dict(form=form,color="green"))
        props[label] = dict(form=form,model=model,use=use,start=owner)
    design["objects"] = props
    steps = []
    def event(actor,op,at,item="none",target="none"):
        steps.append(dict(id=str(len(steps)),actor=actor,op=op,at=at,item=item,target=target,cue="none",action=op))
    event("Iris","enter","Arch")
    event("Iris","take","Case","Bottle")
    event("Iris","carry","Bench","Bottle")
    event("Ben","aim","Bench","Meter","Bottle")
    event("Iris","say","none")
    event("Iris","touch","Bench","Badge","Pad")
    event("Iris","take","Bench","Bottle")
    event("Iris","exit","Arch")
    room,clips = movement.block(design,steps)
    shots = [dict(id="shot"+str(i),frames=50,start=i*50,physical=c,camera=dict(lens=42)) for i,c in enumerate(clips)]
    world = dict(room=room,objects=props)
    acting.prepare_contacts(world,shots)
    return world,shots


class ActionTest(unittest.TestCase):
    def test_exit_times_the_door_from_the_walk_and_keeps_the_other_hand_in_view(self):
        from math import hypot
        from takefive import sightlines
        world,shots=specimen()
        shot=shots[-1]
        c=shot["physical"]
        shot.update(camera=dict(move="track",lens=38),props={"Bottle":"Iris"})
        initial=deepcopy(c)
        hands=acting.check_contacts(world,shots)[-1]["hands"]
        self.assertEqual(hands["R"]["prop"],"Bottle")
        self.assertEqual(hands["L"]["prop"],"Arch")
        self.assertEqual(hands["L"]["weight"],1.)
        sightlines.fit(world,shot)
        self.assertEqual(initial,c)
        for t in (0.,.5,c["contact"],1.):
            state=acting.sample(world,c,t)
            x,y=state["people"]["Iris"]["xy"]
            u,v,_=state["items"]["Bottle"]["xyz"]
            a,b,_=sightlines.track_offset(shot["camera"],t,c["contact"])
            self.assertGreater(((v-y)*a-(u-x)*b)/hypot(a,b),.18)
        c["contact"]=.14
        with self.assertRaisesRegex(ValueError,"door cue"):
            acting.check_contacts(world,[shot])

    def test_small_handoff_stays_in_hand_and_has_two_reachable_grips(self):
        small=dict(form="key",asset="build",color="gold",start="A",use="handheld")
        small["model"]=workshop.blueprint(small)
        spec=dict(size="compact",walls={},initial={n:dict(station="Desk",side=side)
                  for n,side in (("A","behind"),("B","front"))},
                  fixtures=dict(Desk=dict(form="worktop",area="center")),objects=dict(token=small))
        events=[dict(id=str(i),op=op,actor=actor,at="Desk",item=item,target=target,
                     action=op,cue="none") for i,(op,actor,item,target) in enumerate((
                        ("give","A","token","B"),("say","A","none","none"),("take","B","token","none")))]
        room,clips=movement.block(spec,events)
        world=dict(room=room,objects=spec["objects"])
        shots=[dict(id=c["id"],frames=45,start=i*45,physical=c) for i,c in enumerate(clips)]
        acting.prepare_contacts(world,shots)
        contacts=acting.check_contacts(world,shots)
        self.assertEqual(contacts[0]["recipient"],"B")
        self.assertEqual(contacts[0]["receiving_hands"]["R"]["point"],contacts[0]["hands"]["R"]["point"])
        self.assertTrue(clips[-1]["regrip"])
        for i,t in ((0,1),(1,0),(1,.5),(2,0),(2,1)):
            sample=acting.sample(world,clips[i],t)
            self.assertEqual(sample["people"]["B"]["hands"]["R"]["prop"],"token")
            self.assertGreater(sample["items"]["token"]["xyz"][2],1.1)
        away=deepcopy(shots)
        away[0]["physical"]["before"]["people"]["B"]["xy"]=[2.,2.]
        with self.assertRaisesRegex(ValueError,"cannot reach"):
            acting.check_contacts(world,away)
        spec["objects"]["token"]["start"]="B"
        with self.assertRaisesRegex(ValueError,"different recipient"):
            movement.block(spec,events)

    def test_attention_does_not_reset_at_reverse_cuts_or_move_the_actor(self):
        from math import atan2,pi
        people=dict(A=dict(xy=[.215,.595],yaw=-pi/2),B=dict(xy=[-.215,-.595],yaw=pi/2))
        before=deepcopy(people)
        shots=[dict(physical=dict(op=op)) for op in ("place","say","say","take")]
        for name in people:
            aimed=atan2(-1.19,-.43)+pi/2
            for index,phase in ((0,1),(1,0),(1,.5),(1,1),(2,0),(2,.5),(2,1),(3,0)):
                self.assertAlmostEqual(acting.eyeline(people,name,shots,index,phase),aimed)
            self.assertEqual(acting.eyeline(people,name,shots,0,.4),0.)
            self.assertEqual(acting.eyeline(people,name,shots,3,.5),0.)
        self.assertEqual(people,before)
        people["B"]["yaw"]=-pi/2
        self.assertEqual(acting.eyeline(people,"B",shots,2,.5),0.)
        self.assertEqual(acting.eyeline({"B":people["B"]},"B",shots,2,.5),0.)

    def test_pressed_tool_has_a_flat_base_and_makes_vertical_contact(self):
        world,shots=specimen()
        tool=world["objects"]["Meter"]
        optical=tool["model"]
        tool["model"]=workshop.check_model(workshop.blueprint(dict(form="hand_tool",color="red"),
                                                               operations={"press"}))
        self.assertNotEqual(tool["model"]["revision"],optical["revision"])
        self.assertTrue(any(p.get("indicator") for p in optical["parts"]))
        self.assertFalse(any(p.get("indicator") for p in tool["model"]["parts"]))
        self.assertEqual(tool["model"]["anchors"]["grip"][:2],[0.,0.])
        world["objects"]["Bottle"]["model"]=workshop.blueprint(dict(form="book",color="blue",asset="build"))
        clip=shots[3]["physical"]
        clip.update(op="press",contact=.5)
        self.assertEqual(acting.check_contacts(world,shots)[3]["clearance_m"],0.)
        points=[acting.sample(world,clip,t)["items"]["Meter"]["xyz"] for t in (.36,.5,.75)]
        for point in (points[0],points[2]):
            self.assertLess(dist(point[:2],points[1][:2]),.0001)
            self.assertGreater(point[2]-points[1][2],.11)

    def test_the_hand_can_cross_the_camera_axis_during_a_turn(self):
        from takefive.sightlines import grip_side
        theta=-.8648
        actor=[.8102,.2723]
        self.assertEqual(grip_side(theta,actor,[1.32,.473,1.035]),1)
        self.assertEqual(grip_side(theta,actor,[.8126,.65,1.135]),-1)
        self.assertEqual(grip_side(0,[0,0],[.3,-.4,1.2]),1)

    def test_departure_does_not_spin_to_an_arrival_pose(self):
        from math import sin,cos
        world,shots=specimen()
        clip=shots[-1]["physical"]
        a,b=clip["path"][-2:]
        angle=acting.body(world,clip,clip["actor"],1.)["yaw"]
        self.assertGreater((b[0]-a[0])*cos(angle)+(b[1]-a[1])*sin(angle),.99*dist(a,b))

    def test_continuity_between_sweeps(self):
        world,shots = specimen()
        contacts = acting.check_contacts(world,shots)
        self.assertAlmostEqual(contacts[5]["clearance_m"],.008)
        self.assertEqual(contacts[5]["frame"],276)
        self.assertEqual(contacts[5]["actor"],"Iris")
        self.assertEqual(shots[-1]["physical"]["after"]["holders"]["Bottle"],"Iris")
        for a,b in zip(shots,shots[1:]):
            tail = acting.sample(world,a["physical"],1)
            head = acting.sample(world,b["physical"],0)
            for name in tail["items"]:
                self.assertLess(dist(tail["items"][name]["xyz"],head["items"][name]["xyz"]),1e-4)

    def test_lens_and_framing_do_not_move_the_subjects(self):
        world,shots = specimen()
        before = acting.check_contacts(world,shots)
        for shot in shots:
            shot["camera"] = dict(lens=70,framing="overhead")
        self.assertEqual(acting.check_contacts(world,shots),before)

    def test_pivot_and_grip_are_shared_at_the_cut(self):
        world,shots=specimen()
        pickup,travel=(shots[i]["physical"] for i in (1,2))
        middle=acting.sample(world,pickup,.49)
        last=acting.sample(world,pickup,1.)
        following=acting.sample(world,travel,0.)
        self.assertNotAlmostEqual(middle["people"]["Iris"]["yaw"],last["people"]["Iris"]["yaw"])
        self.assertAlmostEqual(last["people"]["Iris"]["yaw"],following["people"]["Iris"]["yaw"])
        self.assertEqual(last["items"]["Bottle"],following["items"]["Bottle"])
        for shot in (shots[0],shots[-1]):
            for frame in range(51):
                p=acting.sample(world,shot["physical"],frame/50)["people"]["Iris"]
                if "L" in p["hands"]:
                    shoulder=acting.offset(p["xy"],p["yaw"],0,.235,1.43)
                    self.assertLessEqual(dist(p["hands"]["L"]["point"],shoulder),.72)

    def test_missing_or_displaced_placement_fails(self):
        world,shots = specimen()
        world["room"]["fixtures"]["Bench"]["xy"][0] += 1.25
        with self.assertRaisesRegex(ValueError,"cannot reach"):
            acting.check_contacts(world,shots)
        world,shots = specimen()
        shots[6]["physical"]["after"]["holders"]["Bottle"]="Case"
        with self.assertRaisesRegex(ValueError,"continuity"):
            acting.check_contacts(world,shots)

    def test_only_hand_and_instrument_move_during_measurement(self):
        world,shots = specimen()
        c = shots[3]["physical"]
        beginning = acting.sample(world,c,0)
        middle = acting.sample(world,c,c["contact"])
        self.assertEqual(beginning["items"]["Bottle"]["xyz"],middle["items"]["Bottle"]["xyz"])
        self.assertNotEqual(beginning["items"]["Meter"]["xyz"],middle["items"]["Meter"]["xyz"])
        self.assertEqual(middle["people"]["Ben"]["hands"]["R"]["prop"],"Meter")
        self.assertEqual(middle["people"]["Iris"]["hands"],{})

    def test_contact_returns_personal_item_to_actor(self):
        world,shots = specimen()
        c = shots[5]["physical"]
        saved = deepcopy(c)
        for f in (0,.5,1):
            state = acting.sample(world,c,f)
            self.assertEqual(state["items"]["Badge"]["holder"],"Iris")
            self.assertEqual(state["people"]["Iris"]["hands"]["R"]["prop"],"Badge")
        self.assertEqual(c,saved)

    def test_cue_frame_is_held_in_both_directions(self):
        world,shots = specimen()
        for shot in (shots[0],shots[-1]):
            c = shot["physical"]
            door = c["at"]
            at_rest = acting.sample(world,c,0.)["doors"][door]
            open_angle = acting.sample(world,c,c["contact"]+.12)["doors"][door]
            self.assertEqual(at_rest,0.)
            self.assertGreater(abs(open_angle),1.)
