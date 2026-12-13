from types import SimpleNamespace as Obj
import unittest

from krpc.ksp import spacecenter as sc
from src.analysis import scalar, resources, contracts, diagnose


def sample(**changes):
    return dict(dict(ut=1, met=0, session="abcdef12", mission="ASA-005", revision="Rev. 01",
                     version="0.2.0", vessel="Teste", events="", missing="", pitch=15,
                     roll=-20, throttle=0, speed=12, situation="flying"), **changes)


class Readings(unittest.TestCase):
    def test_values(self):
        self.assertEqual(scalar({}, "mass"), "N/D")
        self.assertEqual(scalar(sample(), "throttle"), "0.0%")
        self.assertEqual(scalar(sample(pitch=91), "pitch"), "inválido")
        self.assertEqual(scalar(sample(speed="nan"), "speed"), "inválido")
        self.assertEqual(scalar(dict(acceleration="[3,4,0]"), "acceleration"), "5.00")
        self.assertIn("N/D", resources(dict(resources='{"A":null}')))
        self.assertEqual(resources(dict(resources="[")), "inválido")

    def test_contract_api(self):
        for cls, fields in [
            (sc.SpaceCenter, "contract_manager science funds reputation"),
            (sc.ContractManager, "active_contracts"),
            (sc.Contract, "parameters title synopsis notes funds_completion science_completion reputation_completion"),
            (sc.ContractParameter, "completed failed title notes children"),
            (sc.Control, "throttle")]:
            for key in fields.split():
                self.assertIsInstance(getattr(cls, key), property)
        child = Obj(completed=True, title="Altitude > 50 m", children=[])
        obj = Obj(parameters=[Obj(children=[child])], funds_completion=30)
        result = contracts(Obj(contract_manager=Obj(active_contracts=[obj]), funds=0))
        self.assertIn("Fundos  0", result)
        self.assertIn("concluído] Altitude > 50 m", result)
        self.assertIn("indisponíveis", contracts(Obj()))

    def test_charge_steps(self):
        rows = [sample(situation="landed", ut=ut, resources='{"ElectricCharge":%s}' % amount)
                for ut, amount in [(1, 20), (1.2, 10), (2, 0)]]
        _, lines = diagnose(rows)
        self.assertIn("verificar ElectricCharge", lines[1])
        self.assertNotIn("verificar ElectricCharge", lines[2])

    def test_quality(self):
        stats, lines = diagnose([sample(), sample(ut=2, speed="bad", missing="engine_1")])
        self.assertIn("1 lacunas", stats)
        self.assertIn("engine_1", lines[1])
        self.assertIn("inválidos speed", lines[1])
