import csv
from hashlib import sha256
from types import SimpleNamespace as Obj
import unittest

from krpc.ksp import spacecenter as sc
from src.asa import ROOT
from src.collector import Collector
from src.recovery import predict, recovery
from src.safety import assess, SafetyManager
from src.safety_reader import identify, alignment, propulsion


ROW = dict(body="Kerbin", situation="flying", mass=1050, ut=50, met=20, current_stage=1,
           surface_altitude=400, mean_altitude=465, vertical_speed=-200, speed=200,
           horizontal_speed=0, atmosphere_density=1, static_pressure=96000,
           parachutes={"1": "stowed"}, resources={"ElectricCharge": 10})


class Safety(unittest.TestCase):
    def test_stock(self):
        for k in ("deploy_min_pressure", "deploy_altitude", "safe_state", "part", "state"):
            self.assertIsInstance(getattr(sc.Parachute, k), property)
        part = Obj(name="parachuteSingle", title="Mk16", stage=0)
        chute = identify(Obj(part=part, deploy_min_pressure=.04, deploy_altitude=2000,
                             safe_state=sc.ParachuteSafeState.safe))
        self.assertEqual(chute["role"], "principal")
        for safe, expected in [("safe", "RECOVERY_READY"), ("unsafe", "RECOVERY_NOT_READY"), ("none", "UNKNOWN")]:
            state, devices = recovery(ROW, {"chutes": {"1": dict(chute, safe=safe)}})
            self.assertEqual(state, expected)
            self.assertTrue(devices[0]["pressure_ok"] and devices[0]["below_full"])
        self.assertIsNone(propulsion([Obj()]))
        self.assertEqual(alignment(Obj(orbit=Obj(body=Obj(reference_frame=1)), velocity=lambda _: (0, -2, 0),
                                      direction=lambda _: (0, 1, 0))), 0)

    def test_multiple_and_cut(self):
        for pair, expected in [(("armed", "stowed"), "ARMED"), (("deployed", "armed"), "SEMI_DEPLOYED"),
                               (("deployed", "deployed"), "FULLY_DEPLOYED"), (("cut", "cut"), "FAILED"),
                               (("deployed", None), "UNKNOWN")]:
            self.assertEqual(recovery(dict(ROW, parachutes=dict(enumerate(pair))), {})[0], expected)
        self.assertEqual(assess(dict(ROW, situation="splashed"))["state"], "SPLASHED")

    def test_prediction(self):
        a = predict(ROW, "ARMED", dict(cda=0))
        self.assertAlmostEqual(a["impact"], a["ballistic"], places=2)
        self.assertLess(a["margin"], 0)
        b = predict(ROW, "FULLY_DEPLOYED", dict(cda=600))
        self.assertLess(b["landing"], 7)
        self.assertGreater(b["impact"], a["impact"])
        self.assertNotIn("margin", b)
        self.assertNotIn("impact", predict(dict(ROW, body="Mun"), "ARMED", {}))
        self.assertGreater(predict(dict(ROW, mass=2100), "FULLY_DEPLOYED", dict(cda=600))["landing"], b["landing"])

    def test_profile(self):
        row = dict(ROW, atmosphere_density=None, body="Outro")
        profile = ((0., 1., 100000.), (500., .95, 95000.))
        data = predict(row, "ARMED", dict(gravity=9., cda=1., profile=profile))
        self.assertGreater(data["impact"], data["ballistic"])
        self.assertEqual(predict(row, "FAILED", {}), {})

    def test_quality(self):
        self.assertEqual(assess(ROW)["level"], "CRITICAL")
        for phase in ("paused", "waiting", "disconnected", "stale"):
            report = assess(ROW, phase=phase)
            self.assertEqual(report["level"], "UNKNOWN")
            self.assertFalse(report["estimate"])
        for row in (dict(ROW, surface_altitude="nan"), dict(ROW, stale="mean_altitude"), {}):
            self.assertFalse(assess(row)["estimate"])
        self.assertTrue(assess(dict(ROW, stale="current_stage|mass"))["estimate"])
        self.assertEqual(assess(dict(ROW, situation="landed"), {"thermal":dict(temperature=200, limit=190)})["level"], "CRITICAL")

    def test_preflight(self):
        row = dict(ROW, situation="pre_launch", mission="ASA-011", vessel="Teste", revision="01")
        self.assertIsNone(assess(row)["checks"]["Propulsão"])
        info = dict(inventory=True, control="full", propulsion=True, comm=True, atmosphere=True,
                    chutes={"1": dict(agl=2000, atm=.04)})
        self.assertTrue(all(assess(row, info)["checks"].values()))
        self.assertFalse(assess(dict(row, mission="ASA-0010"), info)["checks"]["Missão"])
        self.assertFalse(assess(dict(row, resources={}), info)["checks"]["Energia"])

    def test_time(self):
        monitor = SafetyManager()
        monitor.observe(dict(ROW, current_stage=2, mass=2500))
        monitor.observe(ROW)
        self.assertTrue(monitor.separated)
        self.assertEqual(assess(ROW, separated=True)["state"], "SEPARATED")
        self.assertTrue(monitor.observe(dict(ROW, met=0)))
        self.assertFalse(monitor.separated)
        c = Collector()
        c.publish(ROW)
        c.publish(dict(ROW, ut=1))
        self.assertIn("reversão", c.snapshot()["events"][-1])

    def replay(self, file, digest):
        path = ROOT/"telemetry"/file
        if not path.exists():
            self.skipTest("Histórico privado ausente")
        self.assertEqual(sha256(path.read_bytes()).hexdigest(), digest)
        first = {}
        monitor = SafetyManager()
        with path.open(encoding="utf8") as stream:
            for row in csv.DictReader(stream):
                self.assertFalse(monitor.observe(row))
                report = assess(row, separated=monitor.separated)
                for key in ("level", "state"):
                    first.setdefault(report[key], float(row["met"]))
        return first

    def test_009(self):
        times = self.replay("ASA-009_b6e0264042d34bbbb2c5174afe1c97e7.csv",
                            "dcccb857403638c90c85b5c87e90319c5e63c1a4cd7bb298ec8e963cda37a257")
        self.assertLess(times["WARNING"], 120)
        self.assertGreater(times["SEMI_DEPLOYED"] - times["CRITICAL"], 6)
        self.assertAlmostEqual(times["SEMI_DEPLOYED"], 237.86, places=2)
        self.assertNotIn("FULLY_DEPLOYED", times)
        self.assertNotIn("LANDED", times)
        self.assertIn("FAILED", times)

    def test_010(self):
        times = self.replay("ASA-0010_fd182f6a5d294a4fb55b2c4e162d58bb.csv",
                            "7d8efe154e0190f71dc603ffb964c825759a268d34b8ea4e39acbb00743f6e8d")
        for key, t in [("ARMED", 117.28), ("SEMI_DEPLOYED", 173.74),
                       ("FULLY_DEPLOYED", 237.88), ("LANDED", 488.23)]:
            self.assertAlmostEqual(times[key], t, places=2)
        self.assertNotIn("CRITICAL", times)
