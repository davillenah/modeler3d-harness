import unittest

from modeler3d.core import council

EXCHANGE = {"modules": [{"outputs": [{"name": "production.annual", "value": 12000.0}]}]}


class DemandCheckTest(unittest.TestCase):
    def test_the_engine_checks_a_demand_on_a_published_number(self):
        self.assertEqual(council.assess("more energy [check: production.annual >= 10000]", EXCHANGE), council.MET)
        self.assertEqual(council.assess("more energy [check: production.annual > 15000]", EXCHANGE), council.NOT_MET)

    def test_a_result_nobody_published_does_not_meet_it(self):
        self.assertEqual(council.assess("[check: economics.irr >= 1]", EXCHANGE), council.NOT_MET)

    def test_other_demands_stay_with_the_debate(self):
        self.assertEqual(council.assess("describe the maintenance access", EXCHANGE), council.UNCHECKED)


if __name__ == "__main__":
    unittest.main()
