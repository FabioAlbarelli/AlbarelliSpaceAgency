"""Synthetic bodies, isolated archives and optional read-only mission evidence."""
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256

from src.dynamics import World, Craft, Scenario, air
from src.predictor import propagate
from src.comparison import compare
from src.forecasts import save, freeze, Request
from src.library import series
from src.calibration import reconstructed
from src.offline import replay


def fixture(n,method):
    return World("Fixture",600000,3.53e12,.0003,10000,
                 tuple((10000*i/n,(1-i/n)**3,80000*(1-i/n)**3) for i in range(n+1)),method)


class Refinement(unittest.TestCase):
    def test_grid(self):
        for method in ("linear","log","monotone"):
            errors = []
            for n in (4,40,80):
                w = fixture(n,method)
                values = [air(w,i*10)[0] for i in range(1001)]
                self.assertEqual(values[-1],0)
                self.assertTrue(all(a>=b>=0 for a,b in zip(values,values[1:])))
                errors.append(max(abs(r-(1-i/1000)**3) for i,r in enumerate(values)))
            self.assertLess(errors[2],errors[1])
            self.assertLess(errors[1],min(.002,errors[0]))
        self.assertAlmostEqual(air(fixture(4,"log"),1250)[0],.75**1.5)
        self.assertAlmostEqual(air(fixture(4,"linear"),1250)[0],(1+.75**3)/2)

    def test_frame_pressure_and_convergence(self):
        w = fixture(40,"monotone")
        c = Craft(1000,50,30000,250,300,80000)
        s = Scenario(height=10,duration=6,speed=50)
        runs = [propagate(w,c,replace(s,step=h)) for h in (.2,.1,.05)]
        r = runs[0]["rows"][0]
        self.assertAlmostEqual(r["dynamic_pressure"],air(w,10)[0]*50**2/2)
        self.assertLess(abs(runs[-1]["summary"]["speed"]-runs[-2]["summary"]["speed"]),.01)

    def test_archive_collision(self):
        with tempfile.TemporaryDirectory() as tmp, patch("src.forecasts.uuid4") as uid:
            uid.return_value.hex = "a"*32
            folder = Path(tmp)
            save(folder,{},{"a":1})
            with self.assertRaises(FileExistsError):
                save(folder,{},{"a":2})
            self.assertEqual(json.loads(next(folder.glob("*.json")).read_text())["result"],{"a":1})

    def test_gap_stage_and_residuals(self):
        rows = [dict(met=i/5,ut=i/5,utc=f"2026-01-01T00:00:0{int(i>=2)}.{i*100:03}",
                     session="id",current_stage=2-int(i>=4),situation="flying",body="X",
                     vessel="Y",speed=10,mass=100,stale="mass" if i==1 else "") for i in range(6)]
        run = dict(inputs=dict(world=dict(name="X"),origin=dict(vessel="Y"),craft=dict(stage=2),
                   scenario=dict(mode="vertical",separation=9)),
                   result=dict(rows=[dict(met=i,speed=8,mass=102,dynamic_pressure=0) for i in range(2)]))
        m = compare(run,rows)
        self.assertEqual(m["boundary"],.8)
        self.assertEqual(m["stats"]["mass"]["excluded"],1)
        self.assertEqual(m["residuals"][2]["gap"],1)
        self.assertEqual(m["stats"]["speed"]["bias"],-2)
        self.assertEqual(m["stats"]["speed"]["rms"],2)
        self.assertEqual(len(m["residuals"]),4)
        with self.assertRaises(ValueError):
            compare(run,rows,1,0)

    def test_optional_historical_validation(self):
        folder = Path("telemetry")
        p = folder/"forecasts"/"116f1435ace14ab59eaecbbcf86ab128.json"
        if not p.exists() or not list(folder.glob("ASA-007_687d*.csv")) or not list(folder.glob("ASA-003_3092*.csv")):
            self.skipTest("Acervo local ausente")
        run = json.loads(p.read_text(encoding="utf8"))
        cfg = run["inputs"]
        self.assertEqual(json.loads(json.dumps(replay(cfg))),run["result"])
        rows = next(r for path,r in series(folder)[0].values() if "687d7a87" in path.name)
        original = compare(run,rows)
        self.assertEqual(original["compatible"],517)
        self.assertAlmostEqual(original["boundary"],104.36)
        self.assertAlmostEqual(original["metrics"]["dynamic_pressure"]["percent"],24.3985,3)
        profile,meta = reconstructed(folder,World(**cfg["world"]))
        self.assertEqual(meta["bins"],34)
        record = folder/"inspections"/(cfg["request"]["profile"]+".json")
        if record.exists():
            frozen = freeze(json.loads(record.read_text(encoding="utf8")),
                            Request(**cfg["request"],calibration="asa003"),folder)
            self.assertEqual(frozen["calibration"]["source"],"ASA-003")
            self.assertEqual(frozen["world"]["profile"],profile)
        new = replay(dict(cfg,world=dict(cfg["world"],profile=profile)))
        fitted = compare(dict(run,result=new),rows)
        self.assertAlmostEqual(fitted["metrics"]["dynamic_pressure"]["percent"],8.563,2)
        self.assertLess(fitted["metrics"]["dynamic_pressure"]["predicted"],new["summary"]["dynamic_pressure"])
        self.assertGreater(fitted["metrics"]["mean_altitude"]["percent"],10)
        self.assertEqual(sha256(p.read_bytes()).hexdigest(),"7b02239189a176a142407da9db6d413669821eab5fdf9486fc0f06eb782c28e2")
