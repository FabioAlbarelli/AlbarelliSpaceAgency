import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import MagicMock, patch

from krpc.ksp import spacecenter as sc
from src import asa


class Foundation(unittest.TestCase):
    def test_subscription(self):
        conn, vessel = MagicMock(), MagicMock()
        vessel.resources.names = ["LiquidFuel"]
        vessel.parts.engines = [Obj(throttle=0.6)]
        vessel.resources.amount.return_value = 10
        vessel.angular_velocity.return_value = (0, 1, 2)

        def stream(func, *args):
            result = MagicMock()
            result.add_callback.side_effect = lambda cb: cb(func(*args))
            return result

        conn.add_stream.side_effect = stream
        values = asa.subscribe(conn, vessel, vessel.orbit, vessel.orbit.body).snapshot()
        self.assertTrue(set(asa.FIELDS).issubset(values))
        self.assertEqual(values["resource_LiquidFuel"], 10)
        self.assertEqual(values["engine_1"], 0.6)
        self.assertEqual(values["angular_velocity"], (0, 1, 2))
        vessel.flight.assert_any_call(vessel.orbit.body.reference_frame)
        vessel.flight.assert_any_call(vessel.surface_reference_frame)
        self.assertIsInstance(sc.Vessel.surface_reference_frame, property)

    def test_contract(self):
        for cls, props in [(sc.Flight, asa.FLIGHT), (sc.Vessel, asa.VESSEL),
                           (sc.Orbit, asa.ORBIT), (sc.Control, ["current_stage"]),
                           (sc.Engine, ["throttle"]), (sc.SpaceCenter, ["ut"])]:
            for key in props:
                self.assertIsInstance(getattr(cls, key), property)

    def test_twr(self):
        self.assertEqual(asa.twr(dict(mass=2, mean_altitude=1, thrust=4), 1, 4), 2)
        self.assertIsNone(asa.twr({}, 1, 4))

    def test_callbacks(self):
        conn = MagicMock()
        sensors = asa.Sensors(conn)
        sensors.properties(conn.space_center, ["ut"])
        stream = conn.add_stream.return_value
        self.assertEqual(stream.rate, 5)
        stream.add_callback.call_args.args[0](12)
        self.assertEqual(sensors.snapshot()["ut"], 12)
        stream.add_end_callback.call_args.args[0](Exception())
        self.assertIsNone(sensors.snapshot()["ut"])

    @patch("src.asa.time.sleep")
    @patch("src.asa.krpc.connect")
    def test_retry(self, connect, sleep):
        connect.side_effect = [asa.RemoteError("offline"), KeyboardInterrupt()]
        with self.assertRaises(KeyboardInterrupt):
            asa.monitor("ASA-001")
        sleep.assert_called_once_with(3)

    @patch("src.asa.time.sleep")
    @patch("src.asa.subscribe")
    @patch("src.asa.time.monotonic", side_effect=range(100))
    def test_csv(self, clock, subscribe, sleep):
        body = Obj(name="Kerbin", equatorial_radius=1, gravitational_parameter=4)
        v = Obj(name="Teste, ação", orbit=Obj(body=body))
        conn = Obj(space_center=Obj(active_vessel=v),
                   krpc=Obj(game_scene=Obj(name="flight"), paused=False))
        row = dict(ut=1, speed=1.23456789, current_stage=2, situation=Obj(name="flying"),
                   resource_Oxidizer=2, engine_1=0.7, acceleration=(1, 2, 3))
        with TemporaryDirectory() as tmp:
            state = {}
            subscribe.return_value.inventory.snapshot.return_value = {"engine_1": None}
            for paused in (False, True):
                conn.krpc.paused = paused
                subscribe.return_value.snapshot.side_effect = [
                    row, row, dict(row, ut=2, current_stage=1), dict(ut=None)]
                with self.assertRaises(asa.RemoteError):
                    asa.record(conn, v, "ASA-001", Path(tmp), {} if paused else state)
            conn.krpc.paused = False
            subscribe.return_value.snapshot.side_effect = [dict(row, ut=3, current_stage=1), row]
            asa.record(conn, v, "ASA-001", Path(tmp), state)
            paths = list(Path(tmp).glob("*.csv"))
            self.assertEqual(len(paths), 2)
            rows = []
            for path in paths:
                with path.open(encoding="utf8", newline="") as f:
                    rows.extend(csv.DictReader(f))
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["speed"], "1.23456789")
            self.assertIn("estágio 2 → 1", rows[1]["events"])
            self.assertIn("engine_1", rows[1]["missing"])
            self.assertIn("reconexão", rows[2]["events"])
            self.assertEqual(rows[0]["session"], rows[2]["session"])
            self.assertEqual(rows[0]["vessel"], v.name)
            self.assertEqual(json.loads(rows[0]["resources"]), {"Oxidizer": 2})
            self.assertEqual(json.loads(rows[0]["engine_throttle"]), {"1": 0.7})
            self.assertEqual(rows[0]["mass"], "")
            self.assertEqual(json.loads(rows[0]["acceleration"]), [1, 2, 3])
