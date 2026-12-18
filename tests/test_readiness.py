import csv
import json
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace as Obj
import unittest

from krpc.services.krpc import InvalidOperationException
from src.intelligence import Inspections, archive, scan
from src.planetary import read
from src.readiness import EXPLORER_III, explorer_plan, ledger
from tests.test_intelligence import fixture


class Reliant:
    gimballed = False
    propellant_names = ["LiquidFuel", "Oxidizer"]

    @property
    def gimbal_limit(self):
        raise AssertionError("consulta inválida em motor fixo")

    gimbal_locked = gimbal_range = gimbal_limit


class Damaged:
    @property
    def temperature(self):
        raise InvalidOperationException("Temperature unavailable\nServer stack trace:\nprivate")


class InspectionRegression(unittest.TestCase):
    def test_multiple(self):
        link, row, query = fixture()
        craft = link.vessel
        swivel, shield = craft.parts.all
        swivel.engine.gimballed = True
        fixed = Obj(_object_id=14, name="liquidEngine.v2", stage=4, engine=Reliant(), decouple_stage=3)
        craft.parts.all.append(fixed)
        craft.stages.insert(0, Obj(parts=[fixed], number=4, start_mass=15470, end_mass=9470, specific_impulse=310))
        craft.decouple_stages = [Obj(parts=[fixed], number=3), Obj(parts=[swivel], number=1)]
        for detailed in (True, False):
            data = scan(link, row, dict(query, detailed=detailed))
            v = data["vehicle"]
            self.assertEqual(data["issues"], [])
            self.assertEqual(len(v["stages"]), 2)
            self.assertEqual(v["decouple_stages"][0]["parts"]["value"], [14])
            self.assertIn("escudo térmico provável", v["components"][1]["part"]["systems"]["value"])
            self.assertIsNone(v["components"][2]["engine"]["gimbal_limit"]["value"])
            self.assertIsNotNone(v["components"][0]["engine"]["gimbal_range"]["value"])

    def test_individual_stage(self):
        class Stage:
            number = 4
            parts = []
            @property
            def start_mass(self):
                raise InvalidOperationException("Delta-v not available")
        link, row, query = fixture()
        link.vessel.stages.insert(0, Stage())
        result = scan(link, row, query)
        self.assertEqual(result["issues"][0]["call"], "Stage.start_mass")
        a, b = result["vehicle"]["stages"]
        self.assertIsNone(a["ideal_delta_v"]["value"])
        self.assertGreater(b["ideal_delta_v"]["value"], 0)

    def test_partial(self):
        link, row, query = fixture()
        part = Damaged()
        part._object_id, part.name = 17, "shield"
        link.vessel.parts.all.insert(0, part)
        result = scan(link, row, query)
        issue, = result["issues"]
        self.assertEqual(issue["call"], "Damaged.temperature")
        self.assertIn("shield", issue["component"])
        self.assertEqual(issue["error"], "InvalidOperationException")
        self.assertNotIn("private", json.dumps(issue))
        self.assertEqual(result["vehicle"]["components"][0]["part"]["temperature"]["quality"], "indisponível")
        self.assertEqual(len(result["vehicle"]["components"]), 3)
        self.assertTrue(result["catalog"])

    def test_dynamic_error_and_transport(self):
        remote = type("InvalidOperationException", (RuntimeError,), {"_service_name": "KRPC"})
        def invalid():
            raise remote("Engine is not gimballed")
        self.assertIsNone(read(Obj(get_limit=invalid), "get_limit"))
        def offline():
            raise ConnectionError("offline")
        with self.assertRaises(ConnectionError):
            read(Obj(get_limit=offline), "get_limit")

    def test_history_isolation(self):
        def wait(job):
            for _ in range(300):
                if not job.busy:
                    return
                time.sleep(.01)
            self.fail("inspeção não terminou")
        def fail(*args):
            raise InvalidOperationException("Invalid stage")
        with TemporaryDirectory() as folder:
            path = Path(folder)
            old = scan(*fixture())
            old["context"]["session"] = "ASA-010"
            archive(path, old)
            job = Inspections(path, fail)
            self.assertEqual(job.snapshot()["latest"]["context"]["session"], "ASA-010")
            job.bind(fixture()[0])
            wait(job)
            self.assertIsNone(job.snapshot()["latest"])
            self.assertEqual(job.snapshot()["failure"]["error"], "InvalidOperationException")
            job.reader = scan
            self.assertTrue(job.request(0, 0, 0))
            self.assertIsNone(job.snapshot()["latest"])
            wait(job)
            self.assertEqual(job.snapshot()["latest"]["context"]["session"], "a")
            job.reader = fail
            job.request(0, 0, 0)
            wait(job)
            self.assertIsNone(job.snapshot()["latest"])
            job.bind(None)
            self.assertFalse(job.snapshot()["linked"])


class OrbitalBudget(unittest.TestCase):
    def test_balance(self):
        result = explorer_plan()
        first, second = result["stages"]
        self.assertEqual(first["end"]-first["discard"], second["start"])
        self.assertEqual(second["end"], 3390)
        self.assertEqual([round(b["dv"]) for b in result["stages"]], [1492, 2446])
        self.assertEqual(round(result["vacuum"]), 3938)
        self.assertLess(result["sea"], result["vacuum"])
        self.assertAlmostEqual(result["twr"], 1.35, places=2)
        self.assertAlmostEqual(result["speed"], 2246.14, places=2)
        self.assertAlmostEqual(result["braking"], 59.91, places=2)
        self.assertGreater(explorer_plan(buffer=100)["fuel"], result["fuel"])
        self.assertGreater(explorer_plan(0)["braking"], result["braking"])

    def test_invalid(self):
        for b in (replace(EXPLORER_III[0], discard=10000), replace(EXPLORER_III[0], isp_vac=0)):
            with self.assertRaises(ValueError):
                ledger(15470, [b])
        for p in (-1, 70000, float("nan")):
            with self.assertRaises(ValueError):
                explorer_plan(p)

    def test_prelaunch(self):
        path = Path("telemetry/ASA-011_fc2ffcda1a7e4d0687279a742d3fc6f6.csv")
        if not path.exists():
            self.skipTest("Histórico privado ausente")
        self.assertEqual(sha256(path.read_bytes()).hexdigest(),
                         "e75717353541a56d9fa82a0239fdd14b8f2d8e60bfd3e470679cb19b3efbb400")
        with path.open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 7027)
        for r in rows:
            self.assertEqual((r["situation"], r["current_stage"], float(r["met"]), float(r["mass"]),
                              float(r["thrust"])), ("pre_launch", "5", 0, 15470, 0))
            resources = json.loads(r["resources"])
            self.assertEqual(resources["Ablator"], 200)
            self.assertEqual(resources["LiquidFuel"]+resources["Oxidizer"], 2000)
            self.assertEqual(len(json.loads(r["engine_throttle"])), 2)
