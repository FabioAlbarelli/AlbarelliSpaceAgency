import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from krpc.ksp import spacecenter as sc
from starlette.websockets import WebSocketDisconnect

from src.actuation import AXES, INPUTS, SWITCHES, KspActuator, Rejected, inventory
from src.authority import Authority, Peer, MONITOR, ARMED, ACTIVE, FAULT, RELEASED
from src.web import create_app


class Sim:
    def __init__(self):
        self.vehicle = self.vessel_id = "17"
        self.scene = "flight"
        self.paused = self.locked = self.fail = False
        self.values = dict(stage=3, throttle=.3, pitch=0, yaw=0, roll=0)
        self.sent = []

    def verify(self):
        return self.scene == "flight" and not self.paused and self.vehicle == self.vessel_id

    def stage(self):
        if self.locked:
            raise Rejected("Bloqueado")
        return self.values["stage"]

    def read(self, key):
        return self.values[key]

    def apply(self, key, value):
        self.sent.append((key,value))
        if self.fail:
            raise ConnectionError
        self.values[key] = value-1 if key=="stage" else value


class Manual(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        self.time = 100
        self.pilot = Authority(self.data, lambda:self.time)
        self.sim = Sim()
        self.tab = Peer()
        self.row = dict(session="session1", mission="ASA-999", revision="Rev. 01",
                        vessel="Sim", ut=128, met=3, version="0.3.0", current_stage=3, throttle=.3)
        self.pilot.bind(self.sim, "session1", {})
        self.sample()

    def sample(self):
        self.pilot.sample(self.row, {})

    def send(self, action, value=None, peer=None, **kwargs):
        peer = peer or self.tab
        ticket = self.pilot.view(peer)["ticket"]
        return self.pilot.command(peer,dict(action=action,value=value,ticket=ticket,
                                            seq=peer.sequence+1,**kwargs))

    def activate(self):
        self.assertTrue(self.send("arm", True))
        self.assertTrue(self.send("activate", True))
        self.assertEqual(self.pilot.state,ACTIVE)

    def test_release_attribution(self):
        for trigger, kind, label in [
                ("escape", "voluntary", "Esc"), ("button", "voluntary", "Botão"),
                ("cancel", "voluntary", "Cancelamento"), ("hidden", "automatic", "oculta"),
                ("pagehide", "automatic", "página"), ("unmount", "automatic", "Pilotagem"),
                ("timeout", "automatic", "1,1 s"), ("monitor", "automatic", "Monitor"),
                ("recording", "automatic", "gravação"), ("session", "automatic", "divergentes"),
                (None, "unknown", "sem motivo"), (["unsafe"], "unknown", "sem motivo")]:
            with self.subTest(trigger=trigger):
                self.activate()
                self.assertFalse(self.send("release", peer=Peer(), trigger=trigger))
                self.assertEqual(self.pilot.state, ACTIVE)
                self.assertTrue(self.send("release", trigger=trigger))
                event = json.loads(self.pilot.journal.path.read_text(encoding="utf8").splitlines()[-1])
                self.assertEqual(event["release_kind"], kind)
                self.assertEqual(event["trigger"], "unknown" if kind == "unknown" else trigger)
                self.assertIn(label, event["reason"])
                self.assertEqual(self.pilot.view(self.tab)["reason"], event["reason"])
                self.assertNotIn("unsafe", str(event))

    def test_owner_snapshot_and_deadlines(self):
        self.activate()
        self.row["speed"] = float("nan")
        self.assertIsNone(self.pilot.view(Peer())["telemetry"])
        frame = self.pilot.view(self.tab)
        self.assertEqual(frame["telemetry"]["speed"], "NaN")
        self.assertEqual(frame["telemetry"]["session"], self.row["session"])
        self.assertNotEqual(self.row["speed"], "NaN")
        self.time += 1.21
        self.assertIsNone(self.pilot.view(self.tab)["telemetry"])
        self.assertIn("Telemetria", self.pilot.reason)
        self.sample()
        self.activate()
        self.time += 1
        self.sample()
        self.time += .61
        self.pilot.drive()
        event = self.pilot.journal.recent[0]
        self.assertEqual(event["release_kind"], "automatic")
        self.assertIn("Watchdog", event["reason"])
        self.assertEqual(self.sim.sent, [])

    def test_passive_and_exclusive(self):
        self.assertEqual(self.pilot.state,MONITOR)
        self.assertFalse(self.send("throttle",1))
        self.assertFalse(self.send("arm",1))
        self.assertTrue(self.send("arm",True))
        self.assertEqual(self.pilot.state,ARMED)
        self.assertFalse(self.send("pitch",.2))
        other=Peer()
        self.assertFalse(self.send("arm",True,other))
        self.assertFalse(self.send("activate",True,other))
        self.assertTrue(self.send("activate",True))
        self.assertFalse(self.send("lights",True,other))
        self.assertEqual(self.sim.sent,[])

    def test_limits_inputs_and_handoff(self):
        self.activate()
        for key,value in [("throttle",-.01),("throttle",1.01),("yaw",True),("pitch",-2),
                          ("roll",float("nan")),("pitch",float("inf")),("gear",0),("abort",True)]:
            self.assertFalse(self.send(key,value))
        self.assertFalse(self.sim.sent)
        for value in (0,.25,.5,.75,1):
            self.assertTrue(self.send("throttle",value))
        for key in SWITCHES:
            self.assertTrue(self.send(key,True))
        for key,value in zip(AXES,(-1,.6,1)):
            self.assertTrue(self.send(key,value))
        self.assertTrue(self.send("neutral"))
        self.assertTrue(all(self.sim.values[k]==0 for k in AXES))
        self.assertTrue(self.send("yaw",.7))
        self.assertTrue(self.send("release"))
        self.assertEqual(self.sim.values["yaw"],0)
        self.assertEqual(self.sim.values["throttle"],1)
        self.assertEqual(self.pilot.state,RELEASED)
        self.assertFalse(self.send("roll",1))

    def test_stage_one_shot(self):
        self.activate()
        self.assertFalse(self.send("stage",3))
        self.sim.locked=True
        self.assertFalse(self.send("prepare",3))
        self.sim.locked=False
        self.assertTrue(self.send("prepare",3))
        nonce=self.pilot.view(self.tab)["confirm"][0]
        self.sim.values["stage"]=2
        self.assertFalse(self.send("stage",3,confirmation=nonce))
        self.assertTrue(self.send("prepare",2))
        nonce=self.pilot.view(self.tab)["confirm"][0]
        self.assertTrue(self.send("stage",2,confirmation=nonce))
        self.assertFalse(self.send("stage",2,confirmation=nonce))
        self.assertEqual(self.sim.sent,[("stage",2)])
        self.assertEqual(self.pilot.state,RELEASED)
        self.time+=.4
        self.sample()
        self.assertEqual(self.pilot.journal.recent[0]["observed"],1)

    def test_slow_stage_read_expires_before_dispatch(self):
        self.activate()
        self.send("prepare", 3)
        nonce = self.pilot.confirm[0]

        def slow_stage():
            self.time += 1
            return 3

        self.sim.stage = slow_stage
        self.assertFalse(self.send("stage", 3, confirmation=nonce))
        self.assertEqual(self.sim.sent, [])

    def test_expired_stage(self):
        self.activate()
        self.send("prepare",3)
        nonce=self.pilot.confirm[0]
        for _ in range(7):
            self.time+=1
            self.sample()
            self.assertTrue(self.send("heartbeat"))
        self.assertFalse(self.send("stage",3,confirmation=nonce))
        self.assertEqual(self.sim.sent,[])

    def test_replay_and_reconnection(self):
        self.activate()
        old=dict(action="throttle",value=1,seq=11,ticket=self.pilot.view(self.tab)["ticket"])
        self.time+=1
        self.assertFalse(self.pilot.command(self.tab,old))
        self.assertTrue(self.send("heartbeat"))
        msg=dict(action="roll",value=.4,seq=14,ticket=self.pilot.view(self.tab)["ticket"])
        self.assertTrue(self.pilot.command(self.tab,msg))
        self.assertFalse(self.pilot.command(self.tab,msg))
        self.pilot.disconnect("perda kRPC")
        self.assertEqual(self.sim.sent[-1],("roll",0))
        self.pilot.bind(self.sim,"session1",{})
        self.sample()
        self.activate()
        self.assertFalse(self.pilot.command(self.tab,dict(msg,seq=100)))
        self.assertEqual(len(self.sim.sent),2)

    def test_watchdog_and_stalled_data(self):
        self.activate()
        self.send("pitch",1)
        self.send("prepare",3)
        self.time+=1.7
        self.pilot.tick()
        self.assertEqual(self.pilot.state,FAULT)
        self.assertIsNone(self.pilot.confirm)
        self.assertEqual(self.sim.sent,[("pitch",1),("pitch",0)])
        self.sample()
        self.activate()
        self.time+=1.3
        self.pilot.tick()
        self.assertEqual(self.pilot.state,FAULT)

    def test_identity_pause_and_scene(self):
        for attr,value in [("vehicle","18"),("scene","space_center"),("paused",True)]:
            old=getattr(self.sim,attr)
            self.sample()
            self.activate()
            self.send("roll",1)
            setattr(self.sim,attr,value)
            self.assertFalse(self.send("throttle",1))
            self.assertEqual(self.pilot.state,FAULT)
            self.assertEqual(self.sim.sent[-1],("roll",0))
            setattr(self.sim,attr,old)
        self.assertNotIn(("throttle",1),self.sim.sent)

    def test_failed_transport_and_tab_close(self):
        self.activate()
        self.send("yaw",1)
        self.pilot.lost(Peer())
        self.assertEqual(self.pilot.state,ACTIVE)
        self.pilot.lost(self.tab)
        self.assertEqual(self.sim.values["yaw"],0)
        self.activate()
        self.sim.fail=True
        self.assertFalse(self.send("pitch",1))
        self.assertIn("neutro não confirmado",self.pilot.reason)
        self.assertEqual(self.pilot.state,FAULT)
        self.assertNotIn("stage",[k for k,v in self.sim.sent])

    def test_audit_and_readback(self):
        self.activate()
        self.send("throttle",.75)
        self.assertEqual(self.pilot.observed["throttle"],.3)
        self.sim.values["throttle"]=.71
        self.time+=.3
        self.sample()
        self.assertEqual(self.pilot.observed["throttle"],.71)
        self.send("throttle",3)
        rows=[json.loads(s) for s in self.pilot.journal.path.read_text(encoding="utf8").splitlines()]
        self.assertEqual(rows[-2]["observed"],.71)
        self.assertEqual(rows[-2]["requested"],.75)
        self.assertEqual(rows[-2]["id"],rows[-3]["id"])
        self.assertTrue(rows[-1]["reason"])
        for k in ("mission","revision","vessel","session","met","ut"):
            self.assertEqual(rows[-1][k],self.row[k])
        self.assertEqual(rows[-1]["origin"],self.tab.origin)
        self.assertNotIn("ticket",rows[-1])

    def test_fail_closed_on_log_error(self):
        self.activate()
        with patch("pathlib.Path.open",side_effect=OSError):
            self.assertFalse(self.send("throttle",1))
        self.assertEqual(self.pilot.state,FAULT)
        self.assertFalse(self.sim.sent)

    def test_api(self):
        for key in INPUTS:
            self.assertIsNotNone(getattr(sc.Control,key).fset)
        self.assertTrue(callable(sc.Control.activate_next_stage))
        for key in ("stage_lock","current_stage","state"):
            self.assertIsInstance(getattr(sc.Control,key),property)
        control=SimpleNamespace(state=SimpleNamespace(name="full"),stage_lock=False,current_stage=2)
        v=SimpleNamespace(control=control,_object_id=9)
        conn=SimpleNamespace(krpc=SimpleNamespace(paused=False,game_scene=SimpleNamespace(name="flight")),
                             space_center=SimpleNamespace(active_vessel=v))
        a=KspActuator(conn,v)
        self.assertTrue(a.verify())
        a.apply("throttle",.5)
        self.assertEqual(a.read("throttle"),.5)
        conn.space_center.active_vessel=SimpleNamespace(_object_id=10)
        self.assertFalse(a.verify())

    def test_inventory(self):
        part=SimpleNamespace(name="test",title="Booster")
        engine=SimpleNamespace(part=part,propellant_names=["SolidFuel"],throttle_locked=True,
                               independent_throttle=False)
        info=inventory(SimpleNamespace(parts=SimpleNamespace(all=[part],engines=[engine])))
        self.assertIn("Fixo",info["engines"][0]["kind"])

    def test_socket_origin_and_commands(self):
        app=create_app(self.data)
        p=app.state.collector.pilot
        p.bind(self.sim,"session1",{})
        p.sample(self.row,{})
        url="ws://127.0.0.1/api/pilot"
        with TestClient(app,base_url="http://127.0.0.1",client=("127.0.0.1",1234)) as client:
            for origin in ("https://example.org","null","","http://127.0.0.1:8123"):
                with self.assertRaises(WebSocketDisconnect):
                    with client.websocket_connect(url,headers={"origin":origin},subprotocols=["asa-pilot-v1"]):
                        self.fail()
            with client.websocket_connect(url,headers={"origin":"http://127.0.0.1"},
                                          subprotocols=["asa-pilot-v1"]) as ws:
                for i,(action,value) in enumerate([("arm",True),("activate",True),("pitch",1)],1):
                    frame=ws.receive_json()
                    ws.send_json(dict(ticket=frame["ticket"],seq=i,action=action,value=value))
                self.assertEqual(ws.receive_json()["requested"]["pitch"],1)
        self.assertEqual(self.sim.sent,[("pitch",1),("pitch",0)])

    def test_conditions(self):
        with TestClient(create_app(self.data),base_url="http://127.0.0.1",headers={"X-ASA":"1"}) as client:
            items=client.get("/api/conditions").json()
            self.assertEqual(len(items),2)
            self.assertEqual(items[0]["high"],63000)
            items[0]["low"]=64000
            self.assertEqual(client.post("/api/conditions",json=items).status_code,422)
            items[0]["low"]=59000
            self.assertEqual(client.post("/api/conditions",json=items).status_code,200)
            self.assertEqual(client.get("/api/conditions").json(),items)
