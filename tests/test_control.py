import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from krpc.ksp import spacecenter as sc
from PySide6.QtWidgets import QApplication
from src import mission_control as ui
from src.analysis import scalar, resources, contracts, diagnose


def sample(**changes):
    return dict(dict(ut=1, met=0, session="abcdef12", mission="ASA-005", revision="Rev. 01",
                     version="0.2.0", vessel="Teste", events="", missing="", pitch=15,
                     roll=-20, throttle=0, speed=12, situation="flying"), **changes)


class Readings(unittest.TestCase):
    def test_values(self):
        self.assertEqual(scalar({}, "mass"), "N/D")
        self.assertEqual(scalar(sample(), "throttle"), "0.0%")
        self.assertEqual(scalar(sample(pitch=91), "pitch"), "inválido")
        self.assertEqual(scalar(sample(speed="nan"), "speed"), "inválido")
        self.assertEqual(scalar(dict(acceleration="[3,4,0]"), "acceleration"), "5.00")
        self.assertIn("N/D", resources(dict(resources='{"A":null}')))
        self.assertEqual(resources(dict(resources="[")), "inválido")

    def test_contract_api(self):
        for cls, fields in [
            (sc.SpaceCenter, "contract_manager science funds reputation"),
            (sc.ContractManager, "active_contracts"),
            (sc.Contract, "parameters title synopsis notes funds_completion science_completion reputation_completion"),
            (sc.ContractParameter, "completed failed title notes children"),
            (sc.Control, "throttle")]:
            for key in fields.split():
                self.assertIsInstance(getattr(cls, key), property)
        child = Obj(completed=True, title="Altitude > 50 m", children=[])
        obj = Obj(parameters=[Obj(children=[child])], funds_completion=30)
        result = contracts(Obj(contract_manager=Obj(active_contracts=[obj]), funds=0))
        self.assertIn("Fundos  0", result)
        self.assertIn("concluído] Altitude > 50 m", result)
        self.assertIn("indisponíveis", contracts(Obj()))

    def test_charge_steps(self):
        rows = [sample(situation="landed", ut=ut, resources='{"ElectricCharge":%s}' % amount)
                for ut, amount in [(1, 20), (1.2, 10), (2, 0)]]
        _, lines = diagnose(rows)
        self.assertIn("verificar ElectricCharge", lines[1])
        self.assertNotIn("verificar ElectricCharge", lines[2])

    def test_quality(self):
        stats, lines = diagnose([sample(), sample(ut=2, speed="bad", missing="engine_1")])
        self.assertIn("1 lacunas", stats)
        self.assertIn("engine_1", lines[1])
        self.assertIn("inválidos speed", lines[1])


class Window(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        local = patch.object(ui, "DATA", Path(tmp.name))
        local.start()
        self.addCleanup(local.stop)
        self.w = ui.Control()
        self.addCleanup(self.w.close)
        self.w.show()
        self.app.processEvents()

    def test_replay(self):
        w = self.w
        rows = [sample(), sample(ut=1.2, met=.2, speed=0)]
        w.populate(([(Path("test.csv"), rows, diagnose(rows))], []))
        w.load()
        w.toggle()
        self.assertTrue(w.play.isActive())
        w.seek.setValue(1)
        self.assertEqual(w.values["speed"].text(), "0.00")
        self.assertIn("leitura", w.csv.text())
        self.assertFalse(w.logo.pixmap().isNull())
        self.assertFalse(w.grab().isNull())

    def test_live_disconnect(self):
        w = self.w
        w.receive(sample())
        self.assertIn("gravando", w.csv.text())
        w.receive("Desconectado")
        self.assertIn("DESATUALIZADO", w.identity.text())
        w.receive(sample(speed=None))
        self.assertEqual(w.values["speed"].text(), "N/D")
        w.last -= 3
        w.poll()
        self.assertIn("Sem atualização", w.state.text())

    def test_nonblocking(self):
        ready = Event()

        def delayed(mission, revision, emit, stop):
            ready.set()
            stop.wait(3)

        with patch.object(ui.asa, "monitor", delayed):
            w = self.w
            w.mission.setEditText("ASA-010")
            w.connect_live()
            self.assertTrue(ready.wait(1))
            w.tabs.setCurrentIndex(2)
            self.app.processEvents()
            self.assertTrue(w.worker.is_alive())
            w.stop()
            w.worker.join(1)
            w.poll()
            self.assertFalse(w.live)

    def test_local_revision(self):
        w = self.w
        w.mission.setEditText("ASA-010")
        w.name.setText("ASA Teste")
        w.description.setText("Descrição de teste")
        w.register()
        self.assertIn("ASA-010", w.sheet.toPlainText())
        self.assertTrue((ui.DATA / "veiculo-ASA Teste-01.md").exists())
