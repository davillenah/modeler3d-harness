import unittest

from modeler3d.contracts.envelope import Envelope, Output
from modeler3d.core.errors import ContractError
from modeler3d.core.handover import select


def exchange(**extra):
    envelope = Envelope.create("3d-modeling", "p", "m", "1.0.0", [Output("a.b", 1, "-")])
    return dict({"modules": [envelope.to_dict()]}, **extra)


class HandoverTest(unittest.TestCase):
    def test_invented_data_is_refused_unless_the_exercise_is_declared_fictitious(self):
        invented = exchange(synthetic_data=True)
        with self.assertRaisesRegex(ContractError, "invented"):
            select(invented, ["a.b"])
        self.assertEqual(["a.b"], [o.name for o in select(invented, ["a.b"], allow_synthetic=True)])

    def test_real_data_needs_no_flag(self):
        self.assertEqual(["a.b"], [o.name for o in select(exchange(), ["a.b"])])
