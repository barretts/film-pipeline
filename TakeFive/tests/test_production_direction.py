"""Exercise production reasoning boundaries without loading a model or contacting any service."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from takefive import choreography as c, production_director as d
from takefive import workshop
from takefive.production_plan import shot


class ProductionTests(unittest.TestCase):
    def test_reaction_does_not_allocate_unvisited_furniture(self):
        glance=dict(op="look",actor="Fia",at="Far end",target="Ray",item="none",id="a")
        move=dict(glance,op="walk",at="Table",id="b")
        self.assertEqual(d.required([move,glance],["Fia","Ray"])[0],{"Table":["walk"]})
        self.assertEqual(d.required([glance],["Fia","Ray"])[0],{"Far end":["look"]})

    def test_prior_support_is_implied_by_first_physical_operation(self):
        start=dict(actor="Ira",op="place",at="desk",item="letter",target="none")
        second=dict(start,actor="Lea",op="take")
        self.assertEqual(d.first_support("letter",[start,second]),"Ira")
        self.assertEqual(d.first_support("letter",[second]),"desk")
        read=dict(start,op="aim",item="lamp",target="letter")
        self.assertIsNone(d.first_support("letter",[read,second]))
        take=dict(second,at="standing area")
        d.link_placements([start,read,take])
        self.assertEqual(take["at"],"desk")
        self.assertEqual(take["proposed_at"],"standing area")

    def test_script_chunks_receive_nonoverlapping_silent_actions(self):
        class Capture:
            def __init__(self):
                self.inputs=[]
            def ask(self,unit,prompt,inputs,*_):
                self.inputs.append(inputs["material"])
                return dict(actions=[])
        writer=Capture()
        units=d.source_units(" ".join("Action "+str(i)+"." for i in range(12))+' “Goodbye.”')
        events=d.narrative(writer,units,dict(people=[dict(name="Ira")],speakers={"Q13":"Ira"}))
        self.assertEqual(len(writer.inputs),2)
        self.assertIn("[S10]",writer.inputs[0])
        self.assertNotIn("[S10]",writer.inputs[1])
        self.assertNotIn("[S11]",writer.inputs[0])
        self.assertEqual(events[0]["line"],"Goodbye.")

    def test_quotes_survive_contractions_and_sentence_boundaries(self):
        story = 'A child opens the notebook. “I can’t draw. You do it!”\nIts owner says "All right."'
        units = d.source_units(story)
        self.assertEqual([r["text"] for r in units if r["id"].startswith("Q")],
                         ["I can’t draw. You do it!","All right."])
        for r in units:
            self.assertEqual(story[r["start"]:r["end"]],r["text"])
        self.assertIn("\n",d.writing(units))

    def test_no_hidden_upload_or_provider_downgrade(self):
        with patch.object(d,"OpenRouter",side_effect=AssertionError):
            for budget in (0,-1,float("inf"),float("nan")):
                with self.assertRaises(ValueError):
                    d.Producer(d.REMOTE[0],budget)
            with self.assertRaises(ValueError):
                d.Producer("unknown",2)
        with patch.object(d.local_direction,"installation",return_value=(Path("no"),Path("no"))):
            self.assertIsNone(d.Producer("compact").cloud)

    def test_bounded_correction_and_invalid_response_cannot_supply_code(self):
        schema = d.record(op=d.choice(["lift","lower"]))
        bad = {"op":"lift","command":"not-allowed"}
        with tempfile.TemporaryDirectory() as temp,patch.object(d.director,"file_stamp",return_value=[]),\
                patch.object(d.director,"ask",side_effect=[bad,{"op":"lower"}]) as ask:
            p = d.Producer("compact",root=Path(temp))
            self.assertEqual(p.ask("work","intent",{},schema),{"op":"lower"})
            self.assertEqual(ask.call_count,2)
            self.assertEqual(len(p.records[0]["corrections"]),1)
            self.assertIn("Correct",ask.call_args.args[1])
            self.assertEqual(p.records[0]["receipt"]["usage"]["cost"],0)
        with tempfile.TemporaryDirectory() as temp,patch.object(d.director,"file_stamp",return_value=[]),\
                patch.object(d.director,"ask",return_value=bad) as ask:
            with self.assertRaisesRegex(ValueError,"after one correction"):
                d.Producer("compact",root=Path(temp)).ask("work","intent",{},schema)
            self.assertEqual(ask.call_count,2)

    def test_quoted_line_is_bound_to_actor_and_not_rewritten_by_coverage(self):
        units = d.source_units('“Actually, I stayed.”')
        cast = dict(speakers={"Q1":"Iris"},place="Yard",people=[dict(name="Iris")])
        events = d.narrative(None,units,cast)
        line = events[0]
        self.assertEqual((line["actor"],line["line"]),("Iris","Actually, I stayed."))
        line.update(spoken={"speaker":"Iris","text":line["line"]},minimum=2,metres=0,
                    before={"holders":{}},also=[],contact=.5)
        plan = shot(1,line,dict(view="medium",hold="2.6",opening="No dialogue.",performance="She turns.",
                    ending="She nods.",lens="38"),cast,dict(people={"Iris":{"wardrobe":"yellow"}}),{})
        self.assertEqual(plan["lines"][0]["text"],line["line"])
        self.assertTrue(plan["speech_handles"])
        self.assertEqual(plan["visible"],["Iris"])

    def test_unrelated_inventory_uses_functional_roles(self):
        rows = [dict(id="a",actor="Jana",op="touch",item="Wand",target="Pad",at="Bay")]
        stations,things = d.required(rows,["Jana"])
        self.assertEqual(set(things),{"Wand","Pad"})
        self.assertEqual(set(stations),{"Bay"})
        for kind in d.FORMS:
            model = workshop.blueprint(dict(form=kind,color="navy",asset="build"))
            workshop.check_model(model)
            self.assertGreater(len(model["parts"]),0)
            self.assertLessEqual(len(model["parts"]),64)
        with self.assertRaises(ValueError):
            workshop.check_model(dict(size=[1,0,1]))

    def test_folded_paper_keeps_its_surface_color_and_edge_grip(self):
        import math
        for shade in ("red","blue","ivory"):
            paper=workshop.blueprint(dict(form="envelope",asset="build",color=shade))
            width,depth,height=paper["size"]
            body,left,right=paper["parts"]
            self.assertEqual(body["color"],workshop.COLORS[shade])
            self.assertEqual(body["size"][:2],[width,depth])
            self.assertTrue(width*.35<paper["anchors"]["grip"][0]<width/2)
            self.assertEqual(paper["anchors"]["grip"][1],0.)
            self.assertNotEqual(body["color"],left["color"])
            for part in (left,right):
                self.assertAlmostEqual(part["pos"][2]+part["size"][2]/2,height)
                self.assertAlmostEqual(part["pos"][0]-math.cos(part["yaw"])*part["size"][0]/2,0.)
                self.assertLess(part["size"][1],depth*.04)
            self.assertAlmostEqual(left["yaw"]+right["yaw"],math.pi)

    def test_path_avoids_furniture(self):
        scene = c.design_floor(dict(size="compact",fixtures={"Bench":dict(form="counter",area="center")},walls={}))
        path = c.route(scene,[0,-1.3],[0,1.3])
        self.assertGreater(len(path),2)
        for a,b in zip(path,path[1:]):
            self.assertFalse(any(c.blocked(a,b,r) for r in c.rectangles(scene)))
        with self.assertRaisesRegex(ValueError,"safe walking"):
            c.route(scene,[0,-1],[.1,.1])

    def test_ownership_and_marks_are_independent_of_lens(self):
        spec = dict(size="medium",walls={},initial={"Ana":dict(station="Rack",side="front")},
                    fixtures={"Rack":dict(form="shelf",area="left"),"Desk":dict(form="table",area="right")},
                    objects={"Map":{"start":"Rack"}})
        events = [dict(actor="Ana",action=op,op=op,at=at,id=str(i),item="Map",target="none",cue="none")
                  for i,(op,at) in enumerate([("take","Rack"),("carry","Desk"),("place","Desk"),("take","Desk")])]
        _,clips = c.block(spec,events)
        self.assertEqual([s["after"]["holders"]["Map"] for s in clips],["Ana","Desk","Ana"])
        for a,b in zip(clips,clips[1:]):
            self.assertEqual(a["after"],b["before"])
        self.assertGreater(clips[1]["metres"],1)
        self.assertEqual(clips[1]["also"][0]["id"],"2")
        spec["objects"]["Map"]["start"] = "Desk"
        with self.assertRaisesRegex(ValueError,"cannot pick up"):
            c.block(spec,events)
