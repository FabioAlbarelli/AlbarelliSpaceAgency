import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from src import asa
from src.web import create_app


class Web(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        mock = patch.object(asa, "ROOT", self.root)
        mock.start()
        self.addCleanup(mock.stop)
        self.app = create_app(self.root)
        self.client = TestClient(self.app, base_url="http://127.0.0.1", headers={"X-ASA":"1"})
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.selection = {"mission":"ASA-101", "revision":"02"}

    def test_register(self):
        for vehicle in ("", "ASA Teste"):
            payload = dict(self.selection, vehicle=vehicle, description="Missão de teste")
            response = self.client.post("/api/register", json=payload)
            self.assertEqual(response.status_code, 201)
            self.assertIn("Missão de teste", self.client.get("/api/docs/"+response.json()["id"]).text)
            self.assertEqual(self.client.post("/api/register", json=payload).status_code, 409)
        self.assertEqual(self.client.get("/api/library").json()["missions"], ["ASA-101"])
        payload["vehicle"] = "../fora"
        self.assertEqual(self.client.post("/api/register", json=payload).status_code, 422)

    def test_guards(self):
        self.assertEqual(self.client.post("/api/shutdown").status_code, 403)
        self.assertEqual(self.client.get("/api/health",headers={"Origin":"https://example.org"}).status_code,403)
        self.assertEqual(self.client.get("/api/docs/unknown").status_code,404)
        self.assertEqual(self.client.post("/api/stop",headers={"X-ASA":"0"}).status_code,403)

    def test_history(self):
        data = self.root/"telemetry"
        data.mkdir()
        path = data/"teste.csv"
        with path.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow("mission vessel session utc ut met speed situation version".split())
            for i, value in enumerate([0, "", "nan"]):
                writer.writerow(["ASA-101","Teste","xy",str(i),i,i,value,"flying","0.2.1"])
        before = path.read_bytes()
        uid = self.client.get("/api/library").json()["flights"][0]["id"]
        flight = self.client.get("/api/flights/"+uid).json()
        self.assertEqual(flight["rows"][0]["speed"], "0")
        self.assertIn("ausentes", flight["messages"][1])
        self.assertIn("inválidos speed", flight["messages"][2])
        self.assertEqual(before, path.read_bytes())

    def test_tabs_and_reconnect(self):
        ready, resume, resumed = Event(), Event(), Event()

        def monitor(mission, revision, stop, emit):
            emit({"ut":1, "speed":0, "session":"xy"})
            ready.set()
            while not resume.wait(.01):
                if stop.is_set():
                    return
            emit("Desconectado")
            emit({"ut":2, "speed":float("nan"), "session":"xy"})
            resumed.set()
            stop.wait(5)

        with patch.object(asa, "monitor", side_effect=monitor) as source:
            self.assertEqual(self.client.post("/api/start", json=self.selection).status_code,200)
            self.assertTrue(ready.wait(2))
            with self.client.websocket_connect("ws://127.0.0.1/api/live") as a, self.client.websocket_connect("ws://127.0.0.1/api/live") as b:
                self.assertEqual(a.receive_json()["row"]["speed"],0)
                self.assertTrue(b.receive_json()["recording"])
                self.assertEqual(self.client.post("/api/start", json=self.selection).status_code,409)
            resume.set()
            self.assertTrue(resumed.wait(2))
            with self.client.websocket_connect("ws://127.0.0.1/api/live") as c:
                state=c.receive_json()
                self.assertEqual(state["row"]["ut"],2)
                self.assertEqual(state["row"]["speed"],"NaN")
                self.assertIn("Desconectado",state["events"])
            source.assert_called_once()
            self.assertFalse(self.client.post("/api/stop").json()["running"])

    def test_contract_outage(self):
        with patch("src.web.query_contracts", side_effect=TimeoutError):
            self.assertEqual(self.client.get("/api/contracts").status_code,503)
