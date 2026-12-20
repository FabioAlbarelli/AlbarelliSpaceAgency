"""No game connection. Exercise the actual lease, journal, writes and stage rebindings."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.authority import Authority, Peer, RELEASED, FAULT
from src.automated_launch import ORDER
from tests.test_authority import Sim
from tests.test_guidance import INFO, sample
from tools.ascent_sim import simulate


class Launcher(Sim):
    conn = object()

    def layout(self):
        return list(enumerate(ORDER[:self.stage()]))


class Automated(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.now = 0
        self.a = Authority(Path(tmp.name), lambda: self.now)
        self.sim = Launcher()
        self.sim.values.update(stage=5, throttle=0, sas=False)
        self.tab = Peer()
        self.info = dict(parts=[dict(name=n) for n in ORDER]+[{}]*20, engines=[{},{}])
        self.a.bind(self.sim,"test",self.info)
        self.pad = sample(0,5,met=0,throttle=0,thrust=0,situation="pre_launch")
        self.a.sample(dict(self.pad,ut=-.2), {}, INFO)
        self.a.sample(self.pad, {}, INFO)

    def send(self, action="launch", peer=None):
        p = peer or self.tab
        return self.a.command(p, dict(action=action, ticket=self.a.view(p)["ticket"],
            seq=p.sequence+1, session="test", value=True))

    def step(self, row, context=INFO):
        self.now += .2
        if self.a.row and self.a.row["current_stage"] != row["current_stage"]:
            self.a.bind(self.sim,"test",self.info,row["current_stage"])
        self.a.sample(dict(row,ut=self.now,session="test",mission="ASA-011"), {}, context)
        self.a.drive()

    def test_complete_ascent(self):
        self.assertTrue(self.send(), self.a.reason)
        self.a.drive()
        self.assertFalse(self.send(peer=Peer()))
        self.assertFalse(self.send())
        self.assertEqual(self.sim.sent,[("stage",5)])
        self.step(dict(self.pad,current_stage=4), {})
        self.step(dict(self.pad,current_stage=4))
        self.assertEqual(self.sim.values["throttle"],1)
        trace = simulate()
        for i,(row,_) in enumerate(trace):
            if row["current_stage"] == 2 and self.sim.stage() == 4:
                empty = dict(trace[i-1][0],mass=9470,thrust=0,
                             resources=dict(ElectricCharge=50,LiquidFuel=360,Oxidizer=440))
                self.step(empty)
                self.step(dict(empty,throttle=0))
                self.step(dict(row,current_stage=3,throttle=0,thrust=0))
                self.step(dict(row,throttle=0,thrust=0))
                self.assertEqual(self.sim.values["throttle"],1, self.a.reason)
            self.step(row)
            self.assertIs(self.a.owner,self.tab,(i,self.a.reason))
        self.assertGreater(row["apoapsis_altitude"],99000)
        self.assertEqual(self.sim.values["throttle"],0)
        self.step(dict(row,throttle=0,thrust=0))
        self.assertEqual(self.a.state, RELEASED, self.a.reason)
        self.assertIsNone(self.a.owner)
        self.assertEqual([n for k,n in self.sim.sent if k=="stage"],[5,4,3])
        self.assertTrue(any(k=="yaw" and v for k,v in self.sim.sent))
        events = [json.loads(s) for s in self.a.journal.path.read_text(encoding="utf8").splitlines()]
        self.assertEqual(sum(e["command"]=="launch" and e["result"]=="aceito" for e in events),1)
        self.assertIn("Corte observado", events[-1]["reason"])

    def test_blocked_and_uncertain(self):
        self.step(self.pad, dict(INFO,comm=False))
        self.assertFalse(self.send())
        self.assertEqual(self.sim.sent,[])
        self.step(self.pad)
        self.assertTrue(self.send())
        self.sim.layout = lambda: []
        self.a.drive()
        self.assertEqual(self.a.state,FAULT)
        self.assertEqual(self.sim.sent,[])
        self.sim = Launcher()
        self.sim.values.update(stage=5,sas=False,throttle=0)
        self.a.bind(self.sim,"test",self.info)
        self.step(self.pad)
        self.step(self.pad)
        self.assertTrue(self.send())
        self.sim.fail = True
        self.a.drive()
        self.a.drive()
        self.assertEqual(self.sim.sent,[("stage",5)])
        self.assertIsNone(self.a.owner)

    def test_timeout_and_cancel(self):
        self.assertTrue(self.send())
        self.a.drive()
        for _ in range(10):
            self.step(self.pad)
        self.assertEqual(self.sim.sent,[("stage",5)])
        self.assertEqual(self.a.state,FAULT)
        self.sim.values["stage"]=5
        self.assertTrue(self.send())
        self.assertTrue(self.send("release"))
        self.a.drive()
        self.assertEqual(len(self.sim.sent),1)

    def test_flameout_is_not_separation(self):
        self.assertTrue(self.send())
        self.a.drive()
        self.step(dict(self.pad,current_stage=4))
        self.step(sample())
        self.step(sample(thrust=0))
        self.assertEqual(self.a.state,FAULT)
        self.assertIn("esgotamento",self.a.reason)
        self.assertEqual([n for k,n in self.sim.sent if k=="stage"],[5])

    def test_wrong_link_does_not_inherit_authority(self):
        self.assertTrue(self.send())
        self.a.drive()
        other = Launcher()
        other.conn = object()
        self.a.bind(other,"test",self.info,4)
        self.assertIsNone(self.a.owner)
        self.assertIsNone(self.a.launch)
        self.assertFalse(other.sent)

    def test_sas_and_stale_preflight(self):
        self.step(dict(self.pad,control_inputs='{"sas":true}'))
        self.assertFalse(self.send())
        self.step(dict(self.pad,stale="angular_velocity"))
        self.assertFalse(self.send())
        self.step(self.pad)
        self.assertTrue(self.send())
        self.sim.values["sas"] = True
        self.a.drive()
        self.assertFalse(self.sim.sent)
        self.assertEqual(self.a.state,FAULT)
