"""Continue a performance through new words, a changed shot and a return to a dressed room."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from generation.physical_photos import arrival, background
from takefive import choreography as movement, production_plan as plan, workshop
from takefive.screenplay import initial_state


def fixture(form,area="center"):
    return dict(form=form,color="brown",area=area,appearance="walnut "+form)


class StageDirection:
    def __init__(self,continuing=True):
        self.continuing=continuing
        self.calls=[]

    def ask(self,unit,prompt,inputs,schema,check=None,tokens=None):
        self.calls.append(unit)
        if unit=="cast":
            response=dict(title="Archive",place="The Reading Room",people=[
                dict(name=n,role="Librarian",identity="ignored",voice="af_bella",wardrobe="black")
                for n in ("Eva","Ned")],interior="empty",ending="a parcel lies on the desk",
                return_to="Archive",time="continuous" if self.continuing else "later")
        elif unit=="performance-1":
            response=dict(actions=[dict(source="S1",actor="Eva",op="place",item="parcel",target="none",
                                         at="table",action="She puts it down.",cue="none")])
        elif unit=="continuity":
            response=dict(fixtures={"table":"Desk"},objects={"parcel":"Box"})
        elif unit=="layout":
            response=dict(size="large",walls={},fixtures={"Desk":fixture("table")},
                          initial={"Eva":dict(station="Desk",side="behind"),
                                   "Ned":dict(station="Desk",side="front")})
        elif unit=="props":
            response=dict(Box=dict(start="Desk",appearance="blue tin",form="box",asset="build",color="blue",
                                   use="handheld",response="none"))
        elif unit=="coverage-1":
            response={"s1-1":dict(view="detail",hold="1.8",lens="38",opening="Raised in hand.",
                                  performance="A cautious touch.",ending="Released.")}
        else:
            raise AssertionError(unit)
        if check:
            check(response)
        return response

    def evidence(self):
        return {}


def previous():
    state=initial_state()
    floor=movement.design_floor(dict(size="medium",walls={"back":"Clock"},fixtures={"Desk":fixture("desk")}))
    state["place"]="Archive"
    state["places"]["Archive"]=dict(floor=floor,appearance="Clock, books",marks={
        "Eva":dict(station="Desk",side="front",xy=[-.215,-.595]),
        "Ned":dict(station="Desk",side="behind",xy=[.215,.595])})
    for name in ("Eva","Ned"):
        state["people"][name]=dict(appearance=name,wardrobe="green",role="reader",voice="af_heart")
    for name,owner in (("Box","Eva"),("Clock","Desk")):
        p=dict(appearance="red leather",color="red",form="box",asset="build",start=owner,
               use="handheld",response="none")
        p["model"]=workshop.blueprint(p)
        state["props"][name]=dict(appearance=p["appearance"],owner=owner,location="Archive",construction=p)
    return state


class Continuity(unittest.TestCase):
    def test_wrapped_room_uses_the_wall_behind_each_cast_mark(self):
        class Design:
            def ask(self,unit,prompt,inputs,schema,tokens):
                self.behind=inputs["backgrounds"]
                return {"Behind Ned":dict(kind="gallery",color="black",appearance="family portraits"),
                        "Behind Eva":dict(kind="glass window",color="teal",appearance="narrow window")}
        location=previous()["places"]["Archive"]
        scenes=[dict(op="say",actor=name,before=dict(people=location["marks"])) for name in ("Eva","Ned")]
        designer=Design()
        plan.backdrops(designer,[],location["floor"],scenes)
        self.assertEqual(designer.behind[:2],["Behind Eva","Behind Ned"])
        self.assertEqual(location["floor"]["walls"]["front"],"narrow window")
        self.assertEqual(location["floor"]["walls"]["back"],"family portraits")

    def test_listener_cut_uses_only_existing_words_and_leaves_the_reply_separate(self):
        class Selector:
            def ask(self,unit,prompt,inputs,schema,tokens):
                options=inputs["options"]
                pick=next(k for k,v in options.items() if v["listener_hears"]=="my sister.")
                return dict(reason="The listener realizes who was responsible",pick=pick)
        texts=["Give it back.","Your visitor was actually my sister.","Oh.","Stay."]
        shots=[dict(id=f"s{i}",lines=[dict(text=text,delivery="early")],seconds=3.6,
                    visible=["Eva" if i%2 else "Ned"]) for i,text in enumerate(texts)]
        clips=[dict(samples=3*plan.RATE) for _ in shots]
        result=plan.reaction_cuts(Selector(),shots,clips,[])
        self.assertEqual((result[0]["from"],result[0]["to"]),("s1","s2"))
        self.assertEqual(shots[1]["lines"][0]["cut_before"],"my sister.")
        self.assertEqual(shots[1]["uncut_seconds"],3.6)
        self.assertEqual([s["lines"][0]["text"] for s in shots],texts)
        self.assertEqual(shots[2]["lines"][0]["delivery"],"early")
        self.assertEqual(plan.reaction_cuts(None,shots[:3],clips,[]),[])

    @patch.object(plan,"profile")
    def test_new_words_reuse_physical_set_people_and_prop(self,_):
        original=previous()
        before=deepcopy(original)
        director=StageDirection()
        result=plan.plan_production("Eva puts the parcel down on the table.",director,original)
        self.assertEqual(original,before)
        prod=result["production"]
        self.assertEqual(prod["room"],original["places"]["Archive"]["floor"])
        self.assertTrue(prod["continuation"]["same_moment"])
        self.assertIn("continuity",director.calls)
        self.assertEqual(prod["set"]["objects"]["Box"]["color"],"red")
        first=prod["intervals"][0]
        self.assertEqual(first["before"]["holders"],dict(Box="Eva",Clock="Desk"))
        self.assertEqual(first["before"]["people"],original["places"]["Archive"]["marks"])
        self.assertEqual(first["after"]["holders"]["Box"],"Desk")
        self.assertEqual(result["state"]["props"]["Box"]["owner"],"Desk")
        self.assertEqual(prod["cast"]["people"][0]["voice"],"af_heart")

    @patch.object(plan,"profile")
    def test_open_for_first_time_and_close_same_prop_in_the_sequel(self,_):
        class HingeDirection(StageDirection):
            def __init__(self,operation):
                super().__init__()
                self.operation=operation
            def ask(self,unit,prompt,inputs,schema,check=None,tokens=None):
                if unit=="performance-1":
                    return dict(actions=[dict(source="S1",actor="Eva",op=self.operation,item="parcel",
                                              target="none",at="table",action=self.operation,cue="none")])
                return super().ask(unit,prompt,inputs,schema,check,tokens)
        original=previous()
        box=original["props"]["Box"]
        box["owner"]=box["construction"]["start"]="Desk"
        first=plan.plan_production("Eva opens the parcel.",HingeDirection("open"),original)
        self.assertNotIn("lid_angle",box["construction"]["model"])
        opened=first["state"]["props"]["Box"]
        self.assertTrue(opened["opened"])
        self.assertEqual(opened["construction"]["model"]["size"],box["construction"]["model"]["size"])
        second=plan.plan_production("Eva closes the parcel.",HingeDirection("close"),first["state"])
        again=second["state"]["props"]["Box"]
        self.assertTrue(second["production"]["intervals"][0]["before"]["opened"]["Box"])
        self.assertFalse(again["opened"])
        self.assertEqual(again["construction"]["model"],opened["construction"]["model"])

    @patch.object(plan,"profile")
    def test_elapsed_time_allows_a_new_mark(self,_):
        result=plan.plan_production("Eva puts the parcel down on the table.",StageDirection(False),previous())
        prod=result["production"]
        self.assertFalse(prod["continuation"]["same_moment"])
        self.assertEqual(prod["intervals"][0]["before"]["people"]["Eva"]["side"],"behind")
        self.assertEqual(list(prod["set"]["objects"]),["Box"])

    def test_add_station_without_moving_existing_landmarks(self):
        old=previous()["places"]["Archive"]["floor"]
        new=movement.design_floor(dict(size="compact",fixtures={"Bookcase":fixture("display","left")}),old)
        self.assertIn("Bookcase",new["fixtures"])
        self.assertNotIn("Bookcase",old["fixtures"])
        self.assertEqual(new["fixtures"]["Desk"],old["fixtures"]["Desk"])
        self.assertEqual(new["width"],old["width"])

    def test_arrival_is_the_destination_and_ignores_a_sliver_of_the_origin(self):
        sample=dict(people=dict(Eva=dict(face=[.5,.7,2.3],look=[.47,.7,2.54])),
                    walls={"glass door":[.82,1,.75,.78],"prints":[0,.8,.3,.7]})
        c=dict(actor="Eva",after=dict(people=dict(Eva=dict(side="front",station="stand"))))
        world=dict(room=dict(fixtures=dict(stand=fixture("display"))))
        pose=arrival(c,world,sample,"studio")
        self.assertIn("walnut display",pose)
        self.assertIn("facing away",pose)
        self.assertNotIn("glass door",pose)
        self.assertIn("prints",background(sample,"studio"))
        c["after"]["people"]["Eva"]["side"]="outside"
        self.assertIn("outdoor",arrival(c,world,sample,"studio").lower())
