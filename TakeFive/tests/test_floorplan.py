"""Layout inputs resolve through geometry, even with different names and room sizes."""
import json
from math import pi,dist
from pathlib import Path
import tempfile
import unittest

from takefive import choreography as motion, floorplan, layout_view
from takefive.script import ROOT


class FloorPlan(unittest.TestCase):
    def setUp(self):
        self.layout=floorplan.read_sketch(ROOT/"examples/pump-four/store.layout.json")
        self.room=floorplan.realize(self.layout)

    def test_diagonal_preserved_and_walkable(self):
        places=self.room["fixtures"]
        self.assertEqual(len(places),9)
        self.assertEqual({p["kind"] for p in self.room["annotations"]},{"sign","mark"})
        self.assertEqual(places["feature 1"]["wall"],"back")
        self.assertEqual(places["feature 2"]["yaw"],0.)
        counter=places["feature 4"]
        self.assertLess(counter["yaw"],-.6)
        self.assertGreater(counter["yaw"],-1.)
        a=motion.mark(places["feature 1"],"front")
        b=motion.mark(places["feature 2"],"front")
        c=motion.mark(counter,"front")
        behind=motion.mark(counter,"behind")
        for u,v in ((a,b),(b,c),(c,a)):
            path=motion.route(self.room,u,v)
            self.assertEqual(path[0],u)
            self.assertEqual(path[-1],v)
            for i,j in zip(path,path[1:]):
                for box in motion.rectangles(self.room):
                    self.assertFalse(motion.blocked(i,j,box))
        self.assertTrue(any(motion.blocked(c,behind,r) for r in motion.rectangles(self.room)))

    def test_no_cue_from_annotation_and_injection_safe_preview(self):
        plan=self.layout
        plan["title"]="</title><x>"
        plan["notes"]="</script><img src='outside'>"
        production=dict(layout=plan,room=self.room,intervals=[])
        with tempfile.TemporaryDirectory() as root:
            html=layout_view.write(Path(root),production).read_text(encoding="utf8")
            self.assertNotIn("<x>",html)
            self.assertNotIn("<img src=",html)
            self.assertIn("Show sketch",html)
            self.assertIn("Save layout",html)

    def test_document_validation_and_automatic_wall_snap(self):
        for w in (float("nan"),False,0,600):
            with self.assertRaises(ValueError):
                floorplan.checked(dict(self.layout,width_m=w))
        for k,value in (("type","sink"),("side","elsewhere"),("line",[0,0,111,1050]),
                        ("height_m",float("nan")),("label","")):
            with self.subTest(k=k),self.assertRaises(ValueError):
                floorplan.checked(dict(self.layout,features=[dict(self.layout["features"][0],**{k:value})]))
        other=dict(label="Entry",type="entrance",line=[200,973,400,980],side="up")
        door=floorplan.fixture(self.layout,other)
        self.assertEqual((door["wall"],door["yaw"]),("front",pi))
        self.assertTrue(motion.mark(door,"outside")[1]<-self.room["depth"]/2)

    def test_stroke_proximity_keeps_distinct_label_instances(self):
        data={"strokes":{"a":{"kind":"edge","line":[80,0,80,900]},
                         "b":{"kind":"outline","line":[300,310,700,810]}},
              "text_centres":[[115,300],[477,374]]}
        result=floorplan.observations(data,{"1":"stock","2":"stock"})
        self.assertEqual([q["nearest"] for q in result["labels"]],["a","b"])
        self.assertEqual(floorplan.at_distance([230,0],[0,0,90,0]),140)

    def test_director_reserves_working_stations_before_adding_details(self):
        class Reader:
            def ask(self,unit,prompt,data,schema,check,tokens):
                self.prompt=prompt
                self.choice=data["options"]
                mapping=dict(Arch="1",Case="2",Desk="3")
                check(mapping)
                return mapping
        reader=Reader()
        strokes={"1":dict(kind="gap",line=[250,25,340,25]),
                 "2":dict(kind="edge",line=[10,190,210,191]),
                 "3":dict(kind="edge",line=[530,350,620,490]),
                 "4":dict(kind="point",line=[660,360,660,360])}
        labels=[dict(text="entry",nearest="1",center=[302,40]),dict(text="books",nearest="2",center=[100,155]),
                dict(text="librarian",nearest="4",center=[660,378])]
        sketch=dict(survey=dict(strokes=strokes,labels=labels),notes="")
        spec=dict(fixtures={k:dict(form=f) for k,f in (("Arch","portal"),("Case","shelf"),("Desk","desk"))})
        assigned=floorplan.reserve(reader,sketch,spec)
        self.assertIn("rough hand-drawn sketch",reader.prompt)
        self.assertEqual(assigned["3"],("Desk","counter"))
        self.assertNotIn("4",reader.choice["Desk"])
        self.assertEqual(reader.choice["Case"],["2"])

    def test_binds_to_a_different_script_and_preserves_supplementary_geometry(self):
        class Company:
            def ask(self,unit,prompt,data,schema,check,tokens):
                self.options=data["options"]["reserve"]
                selected={"reserve":"7"}
                check(selected)
                return selected
        c=Company()
        spec=dict(fixtures={k:dict(form=v,color="black",appearance=k) for k,v in (
            ("workstation","desk"),("reserve","shelf"),("lobby","portal"))},objects={})
        mapping=floorplan.bind(c,spec,self.layout)
        self.assertEqual(mapping,{"workstation":"4","reserve":"7","lobby":"1"})
        self.assertIn("2",c.options)
        result=floorplan.realize(self.layout,spec,mapping)
        self.assertEqual(result["fixtures"]["reserve"]["label"],"More drinks")
        self.assertIn("feature 2",result["fixtures"])
