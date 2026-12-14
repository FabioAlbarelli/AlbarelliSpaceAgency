import json
import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient
from src.dynamics import World, Craft, Scenario, air, initial, orbital, evaluate
from src.predictor import propagate, predict, window_fraction
from src.physics import G0
from src.forecasts import freeze, Request, documents
from src.offline import replay
from src.web import create_app
from src.calibration import analyze, valid, contiguous, residuals

W = World("X",600000,3.5316e12,0)
C = Craft(100,10,10000,250,250,0)
S = Scenario(mode="orbit",height=100000,step=1,duration=10)
ATM = replace(W,top=10000,profile=((0,1.,100000),(5000,.25,25000),(10000,0.,0.)))


class Dynamics(unittest.TestCase):
    def test_fall_and_variable_gravity(self):
        a = propagate(W,C,replace(S,duration=1))["rows"]
        g = W.mu/700000**2
        self.assertAlmostEqual(a[0]["acceleration"],g,places=10)
        self.assertLess(abs(a[1]["mean_altitude"]-S.height+g/2),1e-4)
        self.assertGreater(a[1]["acceleration"],g)

    def test_ballistic_apogee_and_impact(self):
        r = propagate(W,C,replace(S,height=10,vertical=100,duration=30,step=.05))
        exact = 1/(1/(W.radius+10)-100**2/(2*W.mu))-W.radius
        self.assertLess(abs(r["summary"]["mean_altitude"]-exact),.005)
        self.assertTrue(10 < r["summary"]["apogee_time"] < 11)
        self.assertIsNotNone(r["arrival"])
        self.assertLess(abs(r["rows"][-1]["mean_altitude"]),1e-5)

    def test_one_orbit_and_convergence(self):
        radius = W.radius+S.height
        speed = math.sqrt(W.mu/radius)
        errors = []
        for dt in [20,10,5]:
            scenario = replace(S,step=dt,duration=2*math.pi*radius/speed,speed=speed)
            r = propagate(W,C,scenario)
            errors.append(math.dist(r["rows"][-1]["position"],(radius,0,0)))
        self.assertLess(errors[-1],.02)
        self.assertGreater(errors[0]/errors[1],12)
        self.assertGreater(errors[1]/errors[2],12)
        self.assertLess(r["orbit"]["eccentricity"],1e-6)
        self.assertLess(r["orbit"]["inclination"],1e-7)
        for key in ("energy","momentum"):
            self.assertLess(abs(r["orbit"][key]/r["initial_orbit"][key]-1),1e-9)
        self.assertLess(abs(r["orbit"]["periapsis"]-S.height),.1)

    def test_rotating_launch_and_north(self):
        w = replace(W,omega=.001)
        s = Scenario(latitude=math.pi/3)
        y = initial(w,C,s)
        self.assertAlmostEqual(y[5],300)
        self.assertAlmostEqual(evaluate(w,C,s,0,y,1,True)["speed"],0)
        north = initial(w,C,replace(S,speed=100,heading=0))
        self.assertAlmostEqual(orbital(w,north)["inclination"],math.pi/2)
        inclined = propagate(w,C,replace(s,mode="inclined",heading=0,tilt=.5,turn=1,duration=4))
        self.assertGreater(inclined["rows"][-1]["latitude"],s.latitude)

    def test_pressure_mach_and_drag(self):
        self.assertAlmostEqual(air(ATM,2500)[0],.5)
        self.assertEqual(air(ATM,10000),(0,0))
        s = replace(S,speed=100,height=2500,gamma=1.4)
        y = initial(ATM,C,s)
        row = evaluate(ATM,C,s,0,y,0,True)
        self.assertAlmostEqual(row["dynamic_pressure"],2500)
        self.assertAlmostEqual(row["drag"],1000)
        self.assertAlmostEqual(row["mach"],100/math.sqrt(140000))
        self.assertLess(propagate(ATM,C,s)["orbit"]["energy"],orbital(ATM,y)["energy"])

    def test_atmospheric_crossing(self):
        r = propagate(ATM,C,replace(S,height=10010,vertical=-100))
        self.assertIn("Entrada atmosférica",[e["name"] for e in r["events"]])
        r = propagate(ATM,C,replace(S,height=9990,vertical=100))
        self.assertIn("Saída atmosférica",[e["name"] for e in r["events"]])

    def test_fuel_and_ideal_rocket(self):
        w = replace(W,mu=1e-5)
        s = Scenario(duration=5,step=.05)
        r = propagate(w,C,s)
        self.assertAlmostEqual(r["summary"]["burn"],C.fuel*G0*C.isp/C.thrust)
        self.assertAlmostEqual(r["rows"][-1]["speed"],G0*C.isp*math.log(100/90),places=7)
        self.assertEqual(r["rows"][-1]["fuel"],0)
        self.assertAlmostEqual(r["rows"][-1]["mass"],90)
        self.assertEqual(r["rows"][-1]["thrust"],0)
        self.assertIn("Esgotamento",[e["name"] for e in r["events"]])

    def test_power_stage_and_fixed(self):
        s = Scenario(switch=.2,second=.5,cutoff=1.25,separation=2,discard=3,duration=4)
        r = propagate(W,C,s)
        used = (.2+.5*1.05)*C.thrust/(C.isp*G0)
        self.assertAlmostEqual(r["summary"]["consumed"],used)
        self.assertAlmostEqual(r["rows"][-1]["mass"],C.mass-used-3)
        self.assertIn("Separação prescrita",[e["name"] for e in r["events"]])
        with self.assertRaises(ValueError):
            propagate(W,replace(C,fixed=True),s)
        self.assertEqual(propagate(W,replace(C,fixed=True),Scenario())["summary"]["consumed"],10)

    def test_invalid_and_repeatable(self):
        for s in [replace(S,step=0),replace(S,duration=float("nan")),replace(S,power=2)]:
            with self.assertRaises(ValueError):
                propagate(W,C,s)
        with self.assertRaises(ValueError):
            propagate(replace(W,top=1),C,S)
        s = Scenario(duration=20)
        self.assertEqual(predict(W,C,s),predict(W,C,s))
        self.assertEqual(len(predict(W,C,s)["sensitivity"]),12)

    def test_window_simultaneity(self):
        a = dict(mean_altitude=56000,speed=300)
        self.assertEqual(window_fraction(a,dict(mean_altitude=64000,speed=300)),.125)
        self.assertIsNone(window_fraction(a,dict(mean_altitude=58000,speed=900)))

    def test_historical_filter(self):
        a = dict(speed="50",met=0,ut=1,utc="2026-01-01T00:00:00")
        self.assertFalse(valid(dict(a,stale="speed"),["speed"]))
        self.assertFalse(valid(dict(a,speed="nan"),["speed"]))
        self.assertFalse(contiguous(a,dict(a,met=1,ut=2,utc="2026-01-01T00:00:01")))
        files = list(Path("telemetry").glob("ASA-003_3092*.csv"))
        if files:
            result = analyze(files[0],W)
            self.assertAlmostEqual(result["apex"],37803.02,places=2)
            self.assertEqual(result["windows"],18)
            self.assertTrue(4 < result["rms"] < 5)

    def test_residuals_single_pass_input(self):
        row = dict(situation="flying", met=.5, speed=5, thrust=4)
        samples = [dict(met=0,speed=2,thrust=0),dict(met=1,speed=4,thrust=10)]
        result = residuals(iter([row]),dict(rows=samples),1)
        self.assertEqual(result["speed"]["bias"],-2)
        self.assertEqual(result["thrust"]["rms"],1)

    def test_profile_and_historical_replay(self):
        from src.planetary import planet
        from types import SimpleNamespace
        body = SimpleNamespace(has_atmosphere=True,atmosphere_depth=10000)
        self.assertEqual(len(planet(body,0,0,0,40)["profile"]),41)
        for key,record in documents(Path("telemetry/forecasts")):
            if key == "a98a2de1c7e64c8ca73efeeb465b23c0":
                self.assertEqual(record["inputs"]["configuration"]["other_mass"],40)
                self.assertEqual(json.loads(json.dumps(replay(record["inputs"]))),record["result"])

    def test_local_api_archive_and_replay(self):
        def fields(**kwargs):
            return {k:dict(value=v) for k,v in kwargs.items()}
        data = dict(schema=1,utc="test",context=dict(body="X",vessel="TEST"),
            catalog=dict(X=dict(physical=fields(has_atmosphere=False,equatorial_radius=W.radius,
                gravitational_parameter=W.mu,rotational_speed=0),profile=[])),
            vehicle=dict(summary=fields(mass=100),components=[]))
        with self.assertRaises(ValueError):
            freeze(data,Request(profile="a",body="X"))
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/"telemetry"/"inspections"
            path.mkdir(parents=True)
            (path/"a.json").write_text(json.dumps(data))
            with TestClient(create_app(Path(root)),base_url="http://127.0.0.1",headers={"X-ASA":"1"}) as client:
                url = "/api/forecasts"
                response = client.post(url,json=dict(profile="a",body="X",mode="orbit",height=1000,duration=4))
                self.assertEqual(response.status_code,200,response.text[:200])
                uid = response.json()["id"]
                (path/"a.json").unlink()
                stored = client.get(url+"/"+uid).json()
                self.assertEqual(json.loads(json.dumps(replay(stored["inputs"]))),stored["result"])
                self.assertEqual(client.get(url).json()["runs"][0]["id"],uid)
                self.assertEqual(client.get(url+"/bad").status_code,404)
