import csv
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.authority import Authority, Peer, RELEASED, FAULT
from src.guidance import Guidance, Attitude, basis, DEFAULTS, settings, budget
from tests.test_authority import Sim
from tools.ascent_sim import simulate


def sample(ut=1, stage=4, **changes):
    f, r = basis(89,90,90)
    return dict(session="test", vessel="ASA Explorer III", body="Kerbin", revision="Rev. 01",
                mission="ASA-011", ut=ut, met=ut, current_stage=stage, situation="flying",
                mass=15470, vertical_speed=40, speed=40, horizontal_speed=0, available_thrust=206000,
                dynamic_pressure=1000, mean_altitude=300, surface_altitude=230, thrust=206000,
                apoapsis_altitude=400, throttle=1, latitude=0, longitude=0,
                forward_local=f, right_local=r, angular_velocity=(0,0,0),
                parachutes='{"1":"stowed"}', control_inputs='{"sas":false}',
                resources=dict(ElectricCharge=50,LiquidFuel=900,Oxidizer=1100)) | changes


INFO = dict(control="full", comm=True, propulsion=True, atmosphere=True, inventory=True,
            capacity=50, chutes={"1":dict(agl=2000,atm=.04,safe="safe")})


class Logic(unittest.TestCase):
    def test_vertical_and_saturation(self):
        a = Attitude()
        for pitch in [89.9999,90]:
            f, r = basis(pitch,90,90)
            u, _, error, _ = a.step(sample(forward_local=f,right_local=r),90,DEFAULTS,.2,1)
            self.assertLess(error,.001)
            self.assertLess(max(map(abs,u.values())),.001)
        a = Attitude()
        for _ in range(80):
            u, _, _, _ = a.step(sample(),0,DEFAULTS,.2,1)
        self.assertEqual(u["yaw"],1)
        self.assertAlmostEqual(a.integral[1],0)

    def test_pitch_yaw_roll(self):
        c = settings(dict(heading=0,roll=0))
        for pitch, heading, roll, axis in [(10,0,0,"pitch"), (0,10,0,"yaw"), (0,0,10,"roll")]:
            f, r = basis(pitch,heading,roll)
            u, _, _, _ = Attitude().step(sample(forward_local=f,right_local=r),0,c,.2,1)
            self.assertLess(u[axis],0)

    def test_power_and_reserve(self):
        g = Guidance()
        g.step(sample())
        self.assertLess(g.step(sample(1.2,dynamic_pressure=40000))["power"],.8)
        out = g.step(sample(1.4,2,mass=3500,resources=dict(ElectricCharge=50,LiquidFuel=9,Oxidizer=11)))
        self.assertEqual((out["power"],out["phase"]),(0,"CUTOFF"))
        self.assertIsNone(budget(15470,{},4))
        self.assertEqual(g.step(sample(1.6,2,thrust=0))["phase"],"HANDOFF")

    def test_energy(self):
        g = Guidance()
        for i,(charge,level) in enumerate([(30,"NORMAL"),(25,"CAUTION"),(12.5,"CAUTION"),
                                           (5,"SCIENCE"),(4,"CRITICAL"),(0,"CRITICAL")]):
            value=g.electric(i,charge,50)
            self.assertEqual(value["level"],level)
            if i == 1:
                self.assertEqual(value["seconds"],5)
        self.assertIsNone(g.electric(10,50,50)["seconds"])
        self.assertEqual(g.electric(11,None,50)["level"],"UNKNOWN")
        with self.assertRaises(ValueError):
            settings(dict(caution=31,science=40))

    def test_simulation(self):
        for area,response in ((.45,1),(.65,.75),(.3,1.25)):
            trace = simulate(drag=area,response=response)
            row, plan = trace[-1]
            self.assertEqual(plan["phase"],"CUTOFF")
            self.assertGreater(plan["dv"],200)
            self.assertLess(abs(row["apoapsis_altitude"]-100000),1000)
            self.assertLess(row["periapsis_altitude"],0)
            self.assertLess(max(p["error"] for r,p in trace),4)

    def test_history(self):
        paths=list(Path("telemetry").glob("ASA-011_*.csv"))
        if not any("f6beba3b" in p.name for p in paths):
            self.skipTest("CSV privado ausente")
        for p in paths:
            g = Guidance()
            first = {}
            with p.open(encoding="utf8") as f:
                for x in csv.DictReader(f,strict=True):
                    if x.get("version") not in ("0.3.3","0.3.3.1"):
                        break
                    self.assertNotIn(None,x.values())
                    out=g.step(x)
                    first.setdefault(out["phase"],float(x["met"]))
            if "f6beba3b" in p.name:
                self.assertAlmostEqual(first["TRANSITION"],76.08,places=2)
                self.assertAlmostEqual(first["CUTOFF"],144.54,places=2)
                self.assertEqual(out["energy"]["level"],"CRITICAL")
                self.assertEqual(out["phase"],"HANDOFF")


class GuidanceLease(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.t=0
        self.a=Authority(Path(tmp.name),lambda:self.t)
        self.sim=Sim()
        self.sim.values.update(stage=4,sas=False)
        self.tab=Peer()
        self.a.bind(self.sim,"test",{"parts":[{"name":"liquidEngine.v2"}]})
        self.a.sample(sample(0,5,situation="pre_launch",thrust=0,met=0),{},INFO)
        self.assertTrue(self.send("arm"))
        self.assertTrue(self.send("activate"))

    def send(self,key,**extra):
        return self.a.command(self.tab,dict(ticket=self.a.view(self.tab)["ticket"],
                              seq=self.tab.sequence+1,action=key,value=True,**extra))

    def start(self,mode="auto"):
        self.assertTrue(self.send("approve",checks=[True]*4))
        self.a.sample(sample(.2),{},INFO)
        self.assertTrue(self.send("guide",mode=mode))
        self.a.sample(sample(.4),{},INFO)
        self.a.drive()

    def test_background_without_browser_heartbeat(self):
        for mode in ("auto", "assist"):
            with self.subTest(mode=mode):
                self.setUp()
                self.start(mode)
                for i in range(1, 1502):
                    self.t = i / 5
                    self.a.sample(sample(.4 + self.t), {}, INFO)
                    self.a.drive()
                    self.assertIs(self.a.owner, self.tab)
                    self.assertEqual(self.a.mode, mode)
                self.assertEqual("throttle" in dict(self.sim.sent), mode == "auto")
                self.a.lost(Peer())
                self.assertIs(self.a.owner, self.tab)
                self.a.lost(self.tab)
                self.assertIsNone(self.a.owner)
                self.assertIn(mode, self.a.reason)
                self.assertIn("Canal", self.a.reason)
                self.assertEqual(self.sim.values["yaw"], 0)

    def test_browser_cannot_keep_stalled_controller_alive(self):
        self.start()
        due = self.a.due
        for i in range(1, 8):
            self.t = i / 5
            self.a.sample(sample(.4+self.t), {}, INFO)
            self.assertTrue(self.send("heartbeat"))
            self.assertEqual(self.a.due, due)
        self.t = 1.61
        self.a.drive()
        self.assertIsNone(self.a.owner)
        self.assertIn("Watchdog", self.a.reason)

    def test_sas_sample_latches_even_if_direct_read_has_not_updated(self):
        self.start()
        self.a.sample(sample(.6), {"sas": True}, INFO)
        self.assertIsNone(self.a.owner)
        self.assertEqual(self.a.journal.recent[0]["trigger"], "sas")
        count = len(self.sim.sent)
        self.a.sample(sample(.8), {"sas": False}, INFO)
        self.a.drive()
        self.assertEqual(len(self.sim.sent), count)
        self.assertTrue(self.send("arm"))
        self.assertTrue(self.send("activate"))
        self.assertEqual(self.a.mode, "observer")

    def test_no_go(self):
        self.assertFalse(self.send("approve",checks=[True,True,True,False]))
        self.a.sample(sample(.2),{},INFO)
        self.assertFalse(self.send("guide",mode="auto"))
        self.a.drive()
        self.assertFalse(self.sim.sent)

    def test_cancel(self):
        self.start()
        self.assertEqual([x[0] for x in self.sim.sent],["throttle","pitch","yaw","roll"])
        self.assertTrue(self.send("release"))
        self.assertEqual(self.a.state,RELEASED)
        self.assertEqual(self.sim.values["yaw"],0)
        count=len(self.sim.sent)
        self.a.sample(sample(.6),{},INFO)
        self.a.drive()
        self.assertEqual(len(self.sim.sent),count)
        self.assertTrue(any(json.loads(line)["command"]=="guidance"
                            for line in self.a.journal.path.read_text(encoding="utf8").splitlines()))

    def test_assist_sas(self):
        self.start("assist")
        self.assertNotIn("throttle",dict(self.sim.sent))
        self.sim.values["sas"]=True
        self.a.sample(sample(.6),{},INFO)
        self.a.drive()
        self.assertEqual(self.a.state,FAULT)
        releases = [r for r in self.a.journal.recent if r["command"] == "release"]
        self.assertEqual([r["trigger"] for r in releases], ["sas"])

    def test_assist_power_rechecks_sas_between_frames(self):
        self.start("assist")
        self.sim.values["sas"] = True
        self.assertFalse(self.a.command(self.tab, dict(action="throttle", value=.7,
            ticket=self.a.view(self.tab)["ticket"], seq=self.tab.sequence+1)))
        self.assertIsNone(self.a.owner)
        self.assertNotIn("throttle", dict(self.sim.sent))
        self.assertIn("SAS", self.a.reason)

    def test_pause_during_batch_only_one_release(self):
        self.start()
        self.sim.paused = True
        self.a.sample(sample(.6), {}, INFO)
        self.a.drive()
        releases = [r for r in self.a.journal.recent if r["command"] == "release"]
        self.assertEqual(len(releases), 1)
        self.assertIn("auto", releases[0]["reason"])
        self.assertIn("pausa", releases[0]["reason"])

    def test_cutoff(self):
        self.start()
        self.a.sample(sample(.6,apoapsis_altitude=99999),{},INFO)
        self.a.drive()
        self.assertEqual(self.sim.values["throttle"],0)
        self.assertEqual(self.a.state,RELEASED)
        self.assertNotIn("stage",dict(self.sim.sent))

    def test_failures(self):
        for failure in ("delay","energy","stale","stage","pause","link","watchdog","sas"):
            with self.subTest(failure=failure):
                self.setUp()
                self.start()
                if failure=="delay":
                    self.t+=.6
                elif failure=="watchdog":
                    self.t+=2
                elif failure=="pause":
                    self.a.suspend("pause")
                elif failure=="link":
                    self.a.disconnect("link")
                else:
                    change={"energy":dict(resources={"ElectricCharge":0}),"stage":dict(current_stage=3),
                            "stale":dict(stale="forward_local"),"sas":dict(control_inputs='{"sas":true}')}
                    self.a.sample(sample(.6,**change[failure]),{},INFO)
                self.a.drive()
                self.assertIsNone(self.a.owner)
                self.assertEqual(self.a.mode,"observer")
                self.assertNotIn("stage",dict(self.sim.sent))
