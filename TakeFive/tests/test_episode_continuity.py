"""Keep landmarks and arrival poses consistent in saved productions."""
import unittest

from generation.physical_photos import arrival, background
from takefive import choreography as movement


def fixture(form,area="center"):
    return dict(form=form,color="brown",area=area,appearance="walnut "+form)


class Continuity(unittest.TestCase):
    def test_add_station_without_moving_existing_landmarks(self):
        old=movement.design_floor(dict(size="medium",walls={"back":"Clock"},fixtures={"Desk":fixture("desk")}))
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
