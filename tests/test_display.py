from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from krpc.ksp import spacecenter as sc

from src import asa
from src.analysis import diagnose
from src.collector import Collector
from src.web import create_app


class Display(unittest.TestCase):
    def test_states_and_age(self):
        c = Collector()
        self.assertEqual(c.snapshot()["phase"], "idle")
        c.running = True
        for phase in ("connecting", "disconnected", "no_vehicle", "configured", "waiting"):
            c.publish(asa.Signal(phase, phase))
            self.assertFalse(c.snapshot()["recording"])
            self.assertIsNone(c.snapshot()["age"])
        with patch("src.collector.time.monotonic") as clock:
            clock.return_value = 100
            c.publish({"ut": 1})
            self.assertTrue(c.snapshot()["recording"])
            clock.return_value = 102.1
            self.assertEqual(c.snapshot()["phase"], "stale")
            self.assertFalse(c.snapshot()["recording"])
            c.snapshot()
            self.assertEqual(sum("Sem atualização" in s for s in c.events), 1)
            c.publish(asa.Signal("paused", "Pausa confirmada"))
            clock.return_value = 119
            self.assertEqual(c.snapshot()["phase"], "paused")
            self.assertEqual(c.snapshot()["age"], 19)
            c.publish(asa.Signal("error", "Erro de atualização"))
            self.assertEqual(c.snapshot()["phase"], "error")
            c.publish({"ut": 2})
            self.assertEqual(c.snapshot()["age"], 0)
            self.assertTrue(c.snapshot()["recording"])

    def test_real_time_gap(self):
        rows = [dict(ut=1+i*.2, utc=f"2026-12-13T10:00:0{i*5}+00:00") for i in range(2)]
        stats, lines = diagnose(rows)
        self.assertIn("0 lacunas", stats)
        self.assertIn("5.000 s UTC", lines[-1])
        self.assertIn("causa desconhecida", lines[-1])

    def test_parachute(self):
        self.assertIsInstance(sc.Parts.parachutes, property)
        self.assertIsInstance(sc.Parachute.state, property)
        self.assertTrue(callable(sc.SpaceCenter.transform_direction))
        previous = {}
        for state in ("armed", None):
            self.assertFalse(asa.chute_events(previous, {"1": state}))
        for state, label in (("semi_deployed", "parcial"), ("deployed", "completa")):
            self.assertIn(label, asa.chute_events(previous, {"1": state})[0])
            self.assertFalse(asa.chute_events(previous, {"1": state}))

    def test_manual_history(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            with TestClient(create_app(root), base_url="http://127.0.0.1",
                            headers={"X-ASA": "1"}) as client:
                payload = dict(mission="ASA-003", session="a"*32, met=2.3, text="Divergência de atitude")
                self.assertEqual(client.post("/api/notes", json=payload).status_code, 201)
                self.assertEqual(client.post("/api/notes", json=dict(payload, mission="../x")).status_code, 422)
                self.assertEqual(client.post("/api/notes", json=dict(payload, text=" ")).status_code, 422)
                self.assertEqual(client.get("/api/notes/ASA-004").json(), [])
            with TestClient(create_app(root), base_url="http://127.0.0.1") as client:
                notes = client.get("/api/notes/ASA-003").json()
                self.assertEqual(len(notes), 1)
                self.assertEqual(notes[0]["text"], payload["text"])
                self.assertEqual(notes[0]["met"], 2.3)
                self.assertNotIn("notes", client.get("/api/library").json())

    def test_age_per_stream(self):
        sensors = asa.Sensors(None)
        with patch("src.asa.time.monotonic") as clock:
            clock.return_value = 10
            sensors.update("mass", 10)
            sensors.update("roll", None)
            clock.return_value = 13
            sensors.update("speed", 0)
            self.assertEqual(sensors.snapshot()["_delayed"], {"mass"})
            sensors.update("mass", 10)
            self.assertNotIn("_delayed", sensors.snapshot())

    def test_ksp_status_independent_of_connection(self):
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            for value in (False, None, True):
                with patch("src.web.game_present",return_value=value):
                    self.assertEqual(client.get("/api/game").json(), {"present":value})
                    self.assertEqual(client.app.state.collector.snapshot()["phase"],"idle")

    def test_pause_axes_and_chute_csv(self):
        import csv
        import json
        from types import SimpleNamespace as Obj
        from unittest.mock import MagicMock

        body = Obj(name="Kerbin", equatorial_radius=1, gravitational_parameter=4)
        vessel = Obj(name="Teste", orbit=Obj(body=body))
        conn = Obj(space_center=Obj(active_vessel=vessel),
                   krpc=Obj(game_scene=Obj(name="flight"), paused=True))
        sensor = MagicMock()
        def snapshots():
            yield {"ut": 1}
            conn.krpc.paused = False
            yield {"ut": 2}
            yield dict(ut=3, forward_local=(0,1,0), right_local=(0,0,1),
                       chute_1=sc.ParachuteState.deployed)
            yield {"ut":None}
        sensor.snapshot.side_effect = snapshots()
        updates = []
        with TemporaryDirectory() as d, patch("src.asa.subscribe",return_value=sensor), \
                patch("src.asa.time.sleep"), patch("src.asa.time.monotonic", side_effect=range(80)):
            with self.assertRaises(asa.RemoteError):
                asa.record(conn,vessel,"ASA-123",Path(d),emit=updates.append)
            with next(Path(d).glob("*.csv")).open(encoding="utf8") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual([r["ut"] for r in rows],["3"])
            self.assertEqual(json.loads(rows[0]["forward_local"]),[0,1,0])
            self.assertEqual(json.loads(rows[0]["right_local"]),[0,0,1])
            self.assertEqual(json.loads(rows[0]["parachutes"]),{"1":"deployed"})
            self.assertIn("abertura completa observada",rows[0]["events"])
            self.assertEqual([m.phase for m in updates if isinstance(m,asa.Signal)],
                             ["waiting","paused","waiting"])
            self.assertEqual(updates[-1]["ut"],3)
