import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.asa import display
from src.postflight import events, flights, summary


class Reliability(unittest.TestCase):
    def test_display(self):
        self.assertEqual(display(0), "0.00")
        self.assertEqual(display(-3.456), "-3.46")
        self.assertEqual(display(None), "N/D")

    def test_events(self):
        p = {}
        events(p, dict(thrust=0, mass=9000, current_stage=2))
        self.assertIn("verificar massa em solo", events(
            p, dict(thrust=0, mass=2580, situation="pre_launch")))
        self.assertIn("ignição", events(p, dict(thrust=10, current_stage="")))
        self.assertIn("estágio 2 → 1", events(p, dict(current_stage=1, vertical_speed=10)))
        self.assertIn("fim de empuxo", events(p, dict(thrust=0)))
        row = dict(vertical_speed=-1, situation="flying")
        self.assertIn("ápice estimado", events(p, row))
        events(p, dict(vertical_speed=1))
        self.assertFalse(events(p, row))

    def test_legacy_and_revisions(self):
        with TemporaryDirectory() as tmp:
            for i, (ut, rev) in enumerate([(9, ""), (1, ""), (2, ""), (3, "02")]):
                with (Path(tmp)/f"{i}.csv").open("w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow("utc session mission vessel body ut met situation speed revision".split())
                    w.writerow([i, i, "ASA-001", "A", "K", ut, ut, "flying", 0, rev])
            groups = flights(reversed(sorted(Path(tmp).glob("*"))))
            self.assertEqual(list(map(len, groups)), [1, 2, 1])
            html = summary(groups[1], "<test>")
            self.assertIn("&lt;test&gt;", html)
            self.assertIn("<svg", html)
            self.assertIn("Sem dados", html)
