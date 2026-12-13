import unittest
from dataclasses import replace

from pce.model import AS_PROPOSED, FIT_TO_SITE, irr, program, year_one


class ModelTest(unittest.TestCase):
    def test_matches_v3_space_program(self):
        p, y = program(AS_PROPOSED), year_one(AS_PROPOSED)
        self.assertEqual((p["beds"], p["net_sf"]), (2400, 724_500))
        self.assertEqual((y["residential"], y["retail"]), (31_050_000, 182_400))

    def test_far_check(self):
        self.assertFalse(program(AS_PROPOSED)["fits"])
        self.assertTrue(program(FIT_TO_SITE)["fits"])
        self.assertFalse(program(replace(FIT_TO_SITE, apartments=258))["fits"])

    def test_irr(self):
        self.assertAlmostEqual(irr([-100, 110]), 0.10, places=6)


if __name__ == "__main__":
    unittest.main()
