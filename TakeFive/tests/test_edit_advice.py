"""A shot note is a proposal for typed edits, never an action in its own right."""
from copy import deepcopy
import unittest
from takefive import edit_advice as advice


class Advisor:
    def __init__(self,*edits,intent="edit"):
        self.result=dict(intent=intent,reason="Hold the look",edits=[dict(control=k,value=v) for k,v in edits])

    def ask(self,unit,prompt,inputs,schema,check,tokens):
        self.inputs=inputs
        check(self.result)
        return self.result


class TestNotes(unittest.TestCase):
    def setUp(self):
        self.film=dict(shots=[dict(id="one",action="He hesitates.",physical={"op":"react"},lines=[],
                                    visible=["Ira"],frames=48,handles={"tail":12}),
                              dict(id="two",action="She asks him.",physical={"op":"say"},lines=[
                                  dict(id="two-l1",speaker="Jan",text="Tomorrow?")],visible=["Jan"],
                                  frames=55,handles={"head":3})],edits={})

    def test_preview_is_read_only_and_fits_the_retained_take(self):
        self.film["edits"]=dict(motion_prompt={"one":"Meets her eyes."})
        before=deepcopy(self.film)
        model=Advisor(("motion_prompt","Small smile."),("extend_seconds","0.5"))
        result=advice.suggest(self.film,"one","Let him smile and hold it.",producer=model)
        self.assertEqual(result["changes"],[
            dict(field="motion_prompt",value="Meets her eyes. Small smile.",target="one"),
            dict(field="cut_shift",value="12",target="one")])
        self.assertEqual(self.film,before)
        self.assertNotIn("key",model.inputs)

    def test_missing_handles_and_unavailable_reaction(self):
        result=advice.suggest(self.film,"one","A second longer.",producer=Advisor(("extend_seconds","1")))
        self.assertEqual(result["changes"],[dict(field="hold",target="one",value="3.0")])
        self.assertIn("new take",result["warnings"][0])
        for option in ("new shot","clarify","direct"):
            result=advice.suggest(self.film,"one","Rewrite this.",producer=Advisor(intent=option))
            self.assertEqual(result["intent"],option)
            self.assertFalse(result["changes"])

    def test_only_current_shot_and_supported_controls(self):
        for k,v in (("run","overwrite"),("portrait","C:/file"),("line","Do it"),("lens","170"),
                    ("camera_view","overhead"),("extend_seconds","nan")):
            with self.subTest(control=k),self.assertRaises(ValueError):
                advice.suggest(self.film,"one","Do it.",producer=Advisor((k,v)))
        result=advice.suggest(self.film,"two","Change this.",producer=Advisor(("line","Tonight.")))
        self.assertEqual(result["changes"][0]["target"],"two-l1")
