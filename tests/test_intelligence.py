import math
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace as Obj
import unittest

from fastapi.testclient import TestClient
from krpc.ksp import spacecenter as sc

from src import asa, physics as p
from src.collector import Collector
from src.intelligence import Inspections, archive, history, scan
from src.planetary import planet
from src.vehicle import engine
from src.web import create_app


def fixture():
    moon = Obj(name="Luna", has_atmosphere=False)
    body = Obj(name="Mod", satellites=[moon], has_atmosphere=True, atmosphere_depth=10000,
               reference_frame=1, non_rotating_reference_frame=2,
               position_at_altitude=lambda a,b,h,f: (a,b,h),
               temperature_at=lambda pos,f: pos[0]+200, density_at=lambda h: 1,
               pressure_at=lambda h: 10000-h, gravitational_parameter=1e9, equatorial_radius=10000)
    moon.orbit = Obj(body=body)
    engine_part = Obj(_object_id=12, name="a", stage=2, decouple_stage=1,
                      engine=Obj(propellant_names=["LiquidFuel", "Oxidizer"], gimbal_range=90,
                                 available_thrust=100, throttle_locked=False))
    shield = Obj(_object_id=13, parent=engine_part, name="b", stage=0, decouple_stage=-1,
                 modules=[Obj(name="ModuleAblator")], leg=Obj(), parachute=Obj(deploy_min_pressure=.5))
    stage = Obj(number=2, parts=[engine_part], start_mass=100, end_mass=60, specific_impulse=200)
    vessel = Obj(_object_id=42, name="Test", orbit=Obj(body=body), control=Obj(current_stage=3),
                 parts=Obj(all=[engine_part, shield]), stages=[stage], delta_v_ready=True,
                 mass=100, flight=lambda frame: Obj(mean_altitude=0))
    center = Obj(ut=1, active_vessel=vessel, bodies={"Mod": body, "Luna": moon})
    row = dict(session="a", vessel="Test", current_stage=3, body="Mod")
    return asa.Link(Obj(space_center=center), vessel, "a", row), row, dict(height=123, latitude=math.pi/6, longitude=0)


class Intelligence(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root/"telemetry"/"inspections"

    def test_equations_and_domains(self):
        self.assertEqual(p.acceleration(30, 3), 10)
        self.assertEqual(p.twr(30, 3, 5), 2)
        self.assertAlmostEqual(p.flow(9.80665, 1), 1)
        self.assertEqual(p.circular(100, 4), 5)
        self.assertAlmostEqual(p.escape(100, 4), math.sqrt(50))
        self.assertEqual(p.energy(100, 4, 2), -23)
        self.assertEqual(p.tangential(.01, 100, 0), 1)
        self.assertEqual(p.dynamic_pressure(2, 10), 100)
        self.assertAlmostEqual(p.delta_v(100, 50, 1), p.G0*math.log(2))
        for x in (p.delta_v(50,100,1), p.flow(1,0), p.twr(1,None,1),
                  p.escape(1,0), p.dynamic_pressure(float("nan"),0)):
            self.assertIsNone(x)

    def test_frames(self):
        for lat in (0, .3, math.pi/2):
            v = p.local((2,3,4), lat, .6)
            for a,b in zip(p.local(v,lat,.6,True), (2,3,4)):
                self.assertAlmostEqual(a,b)
        self.assertAlmostEqual(p.local((0,0,1),0,math.pi/2)[0], 1)

    def test_catalog(self):
        result = scan(*fixture())["catalog"]
        self.assertEqual(result["Luna"]["profile"], [])
        self.assertEqual(result["Luna"]["physical"]["parent"]["value"], "Mod")
        self.assertIsNone(result["Luna"]["physical"]["mass"]["value"])
        profile = result["Mod"]["profile"][1]
        self.assertAlmostEqual(profile["temperature_at"]["value"], 230)
        self.assertEqual(profile["pressure_at"]["value"], 9877)
        self.assertEqual(profile["density_at"]["quality"], "estimado")
        self.assertEqual(planet(Obj(),0,0,0)["physical"]["mass"]["quality"], "indisponível")

    def test_components_and_recovery(self):
        result = scan(*fixture())["vehicle"]
        a,b = result["components"]
        self.assertEqual(b["part"]["parent"]["value"],12)
        self.assertIn("escudo térmico provável", b["part"]["systems"]["value"])
        self.assertIn("leg",b["part"]["systems"]["value"])
        self.assertEqual(b["recovery"]["deploy_min_pressure"]["value"], 50662.5)
        self.assertAlmostEqual(a["engine"]["gimbal_range"]["value"],math.pi/2)
        self.assertIn("Modulável",a["engine"]["modulation"]["value"])
        self.assertIn("Fixo",engine(Obj(propellant_names=["SolidFuel"]))["modulation"]["value"])
        self.assertEqual(result["summary"]["installed_twr"]["value"], .1)
        self.assertIsNone(result["summary"]["propellant_mass"]["value"])

    def test_stage_groups(self):
        link,row,q = fixture()
        data = scan(link,row,q)["vehicle"]
        self.assertEqual(data["stages"][0]["parts"]["value"], [12])
        self.assertEqual(data["components"][0]["part"]["decouple_stage"]["value"],1)
        self.assertGreater(data["stages"][0]["ideal_delta_v"]["value"],0)
        link.vessel.delta_v_ready = False
        self.assertIsNone(scan(link,row,q)["vehicle"]["stages"][0]["ideal_delta_v"]["value"])
        link.vessel.control.current_stage = 1
        with self.assertRaises(RuntimeError):
            scan(link,row,q)

    def test_archive_api(self):
        args = fixture()
        archive(self.path,scan(*args))
        args[0].vessel.parts.all.pop()
        archive(self.path,scan(*args))
        self.assertEqual(len(list(history(self.path))),2)
        with TestClient(create_app(self.root),base_url="http://127.0.0.1",headers={"X-ASA":"1"}) as client:
            report = client.get("/api/inspection").json()["latest"]
            self.assertEqual(sum(report["changes"]["removed"].values()),1)
            self.assertEqual(client.post("/api/inspection?latitude=100").status_code,422)
            self.assertEqual(client.post("/api/inspection").status_code,409)

    def test_slow_inspection_reconnect(self):
        gate,started = threading.Event(),threading.Event()
        def slow(*args):
            started.set()
            gate.wait(3)
            return scan(*args)
        link,row,q = fixture()
        job = Inspections(self.path, slow)
        collector = Collector(inspections=job)
        collector.publish(link)
        self.assertTrue(started.wait(1))
        try:
            for i in range(1000):
                collector.publish(dict(row, ut=i))
            self.assertEqual(collector.snapshot()["row"]["ut"],999)
            self.assertTrue(job.busy)
            collector.publish(asa.Signal("detached","lost"))
            self.assertFalse(job.request(0,0,0))
            collector.publish(fixture()[0])
        finally:
            gate.set()
        for _ in range(200):
            if not job.busy:
                break
            time.sleep(.01)
        self.assertEqual(len(list(history(self.path))),1)

    def test_installed_api(self):
        for cls, keys in ((sc.CelestialBody,"temperature_at pressure_at atmospheric_density_at_position"),
                          (sc.Part,"stage decouple_stage rotation parachute"),
                          (sc.Vessel,"stages decouple_stages available_torque"),
                          (sc.Engine,"propellant_names throttle_locked")):
            for key in keys.split():
                self.assertTrue(hasattr(cls,key))
