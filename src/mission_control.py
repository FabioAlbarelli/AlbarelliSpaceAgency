"""ASA Mission Control • painel local de leitura."""
import base64
from collections import deque
from datetime import datetime
from queue import SimpleQueue
import re
from threading import Event, Thread
import time

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPlainTextEdit, QPushButton, QSlider, QTabWidget, QVBoxLayout, QWidget,
)

from . import asa
from .analysis import diagnose, query_contracts, resources, scalar
from .instruments import Horizon, Plot, CYAN, GOLD
from .postflight import METRICS, flights

DATA = asa.ROOT / "telemetry"
FIELDS = {
    "met": "Tempo MET · s", "mean_altitude": "Altitude ASL · m",
    "surface_altitude": "Altitude AGL · m", "current_stage": "Estágio",
    "speed": "Superfície · m/s", "horizontal_speed": "Horizontal · m/s",
    "vertical_speed": "Vertical · m/s", "acceleration": "Aceleração · m/s²",
    "mass": "Massa · kg", "thrust": "Empuxo · N", "twr": "TWR", "throttle": "Potência",
    "pitch": "Pitch · °", "heading": "Heading · °", "roll": "Roll · °",
    "apoapsis_altitude": "Apoastro · m", "periapsis_altitude": "Periastro · m", "dynamic_pressure": "Pressão dinâmica · Pa",
    "available_thrust": "Empuxo disponível · N", "ut": "Tempo UT · s",
}
STYLE = """
QWidget {background:#081322;color:#dae8f8;font:10pt 'Segoe UI'}
QLabel {background:transparent}
QLabel#title {font:bold 16pt 'Segoe UI';letter-spacing:2px}
QLabel#value {background:#12263d;color:#e6f5ff;font:bold 17pt Consolas;padding:7px;border-radius:5px}
QTabWidget::pane {border:0;padding-top:9px}
QTabBar::tab {padding:11px 32px;color:#a4bad1;border-bottom:2px solid #20344b}
QTabBar::tab:selected {color:#53dfed;background:#112338;border-bottom:2px solid #53dfed}
QPushButton,QComboBox,QLineEdit,QPlainTextEdit {background:#10233a;border:1px solid #294460;
 border-radius:5px;padding:7px;selection-background-color:#226887}
QPushButton {background:#16415a;font-weight:600}
QPushButton:hover {background:#246583}
QPushButton:disabled {color:#72849c;background:#142139}
QPlainTextEdit {font:10pt Consolas}
"""


def line(layout, *items):
    bar = QHBoxLayout()
    for item in items:
        bar.addWidget(QLabel(item) if isinstance(item, str) else item)
    layout.addLayout(bar)


def button(text, fn):
    b = QPushButton(text)
    b.clicked.connect(fn)
    return b


def document():
    text = QPlainTextEdit()
    text.setReadOnly(True)
    return text


def show_file(combo):
    path = combo.currentData()
    if path:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def catalog():
    result, errors = [], []
    for path in sorted(DATA.glob("*.csv")):
        try:
            for rows in flights([path]):
                if not {"utc", "mission", "vessel", "session"} <= rows[0].keys():
                    raise ValueError("Cabeçalho incompleto")
                result.append((path, rows, diagnose(rows)))
        except (KeyError, ValueError, OSError, TypeError):
            errors.append(path.name)
    result.sort(key=lambda group: group[1][0]["utc"])
    # Only offer reconstructed flights for the segmented legacy collector.
    legacy = {path for path, rows, _ in result if rows[0].get("version") == "0.1.0"}
    for rows in flights(legacy):
        ids = set(r["session"] for r in rows)
        if len(ids) > 1:
            label = DATA / f"{rows[0]['mission']}-grupo-{rows[0]['session'][:8]}.csv"
            result.insert(0, (label, rows, diagnose(rows)))
    return result, errors


class Control(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ASA Flight Control   /   Mission Control  0.2.0")
        self.resize(1450, 900)
        self.setStyleSheet(STYLE)
        self.mail = SimpleQueue()
        self.pending = Event()
        self.worker = None
        self.live = False
        self.history = deque(maxlen=300)
        self.rows = []
        self.last = None
        self.play = QTimer(self)
        self.play.setSingleShot(True)
        self.play.timeout.connect(self.advance)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 12, 20, 15)
        self.logo = QLabel()
        pix = QPixmap()
        pix.loadFromData(base64.b64decode((asa.ROOT/"assets/ASA_Flag.png.b64").read_bytes()))
        self.logo.setPixmap(pix.scaled(112, 54, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.logo.setFixedWidth(117)
        title = QLabel("MISSION CONTROL")
        title.setObjectName("title")
        self.state = QLabel()
        self.state.setTextFormat(Qt.PlainText)
        self.csv = QLabel("CSV  /  inativo")
        self.stop_button = button("Encerrar coleta", self.stop)
        self.stop_button.setEnabled(False)
        line(layout, self.logo, title, self.state, self.csv, self.stop_button)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.flight()
        self.missions()
        self.engineering()
        contracts = self.page("Contratos")
        self.request = button("Consultar kRPC", self.fetch)
        line(contracts, self.request, "Consulta pontual   /   Condições conforme o texto do jogo")
        self.contract_text = document()
        contracts.addWidget(self.contract_text)
        self.status("Offline  ·  histórico local", GOLD)
        self.render({})
        self.tabs.setCurrentIndex(1)
        self.refresh()
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.poll)
        self.clock.start(80)

    def page(self, name):
        widget = QWidget()
        self.tabs.addTab(widget, name)
        return QVBoxLayout(widget)

    def flight(self):
        panel = self.page("Voo")
        self.identity = QLabel("Selecione uma sessão em Missões")
        self.identity.setTextFormat(Qt.PlainText)
        self.identity.setStyleSheet("font:bold 13pt 'Segoe UI';color:#53dfed")
        self.pause = button("Reproduzir", self.toggle)
        self.seek = QSlider(Qt.Horizontal)
        self.seek.setEnabled(False)
        self.seek.valueChanged.connect(self.frame)
        line(panel, self.identity, self.pause, self.seek)
        grid = QGridLayout()
        panel.addLayout(grid, 3)
        self.values = {}
        for i, (key, title) in enumerate(FIELDS.items()):
            y, x = divmod(i, 4)
            grid.addWidget(QLabel(title), y*2, x)
            v = QLabel()
            v.setObjectName("value")
            grid.addWidget(v, y*2+1, x)
            self.values[key] = v
        self.horizon = Horizon()
        self.horizon.setMinimumSize(235, 230)
        grid.addWidget(self.horizon, 0, 4, 10, 1)
        for col in range(5):
            grid.setColumnStretch(col, 3 if col == 4 else 2)
        self.inventory = QLabel()
        self.inventory.setWordWrap(True)
        self.inventory.setTextFormat(Qt.PlainText)
        panel.addWidget(self.inventory)
        self.graphs = [Plot(k, METRICS[k]) for k in ("mean_altitude", "speed")]
        charts = QHBoxLayout()
        for graph in self.graphs:
            charts.addWidget(graph)
        panel.addLayout(charts, 2)
        self.log = document()
        self.log.setMaximumBlockCount(300)
        panel.addWidget(QLabel("EVENTOS   /   ordem de aquisição"))
        panel.addWidget(self.log, 1)

    def missions(self):
        panel = self.page("Missões")
        self.mission, self.revision = QComboBox(), QComboBox()
        for box in (self.mission, self.revision):
            box.setEditable(True)
        self.mission.addItems([p.stem for p in sorted((asa.ROOT/"missions").glob("ASA-*.md"))])
        self.mission.setCurrentIndex(-1)
        self.mission.lineEdit().setPlaceholderText("ASA-000")
        self.revision.addItem("Rev. 01")
        self.start = button("Conectar e gravar", self.connect_live)
        line(panel, "Missão atual", self.mission, "Revisão", self.revision, self.start)
        self.docs, self.reports = QComboBox(), QComboBox()
        self.docs.currentIndexChanged.connect(self.preview)
        line(panel, "Histórico e fichas", self.docs, button("Abrir ficha", lambda: show_file(self.docs)),
             "Pós-voo", self.reports, button("Abrir HTML", lambda: show_file(self.reports)))
        self.sheet = document()
        panel.addWidget(self.sheet)
        self.name, self.description = QLineEdit(), QLineEdit()
        self.description.setPlaceholderText("Agência, veículo, revisão, missão, classe, objetivos, controle e propulsão")
        line(panel, "Nome no KSP", self.name, "Descrição", self.description,
             button("Cadastrar revisão local", self.register))
        self.sessions = QComboBox()
        self.replay = button("Abrir no painel", self.load)
        line(panel, "Sessão CSV", self.sessions, self.replay, button("Atualizar", self.refresh))
        self.note = QLabel()
        self.note.setTextFormat(Qt.PlainText)
        panel.addWidget(self.note)

    def engineering(self):
        panel = self.page("Engenharia")
        self.a, self.b = QComboBox(), QComboBox()
        line(panel, "A", self.a, "B", self.b, button("Comparar", self.compare))
        legend = QLabel("A   /   ciano       B   /   amarelo       •       MET em segundos       •       "
                        "0.1.0 usa atitude do astro, incompatível com a local")
        panel.addWidget(legend)
        grid = QGridLayout()
        panel.addLayout(grid, 3)
        metrics = dict(METRICS, heading="Heading (°)", roll="Roll (°)")
        self.plots = []
        for key, title in metrics.items():
            if key == "dynamic_pressure":
                continue
            graph = Plot(key, title)
            grid.addWidget(graph, *divmod(len(self.plots), 3))
            self.plots.append(graph)
        self.quality = document()
        panel.addWidget(self.quality, 1)

    def preview(self):
        path = self.docs.currentData()
        if path:
            try:
                self.sheet.setPlainText(path.read_text(encoding="utf-8"))
            except OSError:
                self.sheet.setPlainText("Ficha indisponível")

    def selection(self):
        mission, rev = self.mission.currentText().strip(), self.revision.currentText().strip()
        if re.fullmatch(r"ASA-[0-9]{3,}", mission) and re.fullmatch(r"(?:Rev\. )?[0-9]{2,}", rev):
            return mission, "Rev. " + rev.split()[-1]
        QMessageBox.warning(self, "Identificação", "Informe missão ASA-000 e revisão 01 ou Rev. 01.")

    def register(self):
        pair = self.selection()
        if not pair:
            return
        name, desc = self.name.text().strip(), self.description.text().strip()
        if not re.fullmatch(r"[\w -]{1,70}", name) or not desc:
            QMessageBox.warning(self, "Ficha", "Use letras, números, espaço ou hífen e inclua a descrição.")
            return
        mission, rev = pair
        path = DATA / f"veiculo-{name}-{rev.split()[-1]}.md"
        try:
            DATA.mkdir(exist_ok=True)
            with path.open("x", encoding="utf-8") as out:
                out.write(f"# {name} — {rev}\n\n{mission}\n\n{desc}\n")
        except OSError:
            QMessageBox.warning(self, "Ficha", "Revisão existente ou pasta indisponível.")
            return
        self.refresh()
        self.docs.setCurrentIndex(self.docs.findText(path.stem))

    def refresh(self):
        self.docs.clear()
        self.reports.clear()
        for folder in ("missions", "vehicles", "entregas/Codex", "telemetry"):
            directory = DATA if folder == "telemetry" else asa.ROOT/folder
            for p in sorted(directory.glob("*.md")):
                if p.stem != "README":
                    self.docs.addItem(p.stem, p)
                    if folder == "telemetry":
                        match = re.search(r"-(\d{2,})$", p.stem)
                        if match:
                            rev = "Rev. " + match[1]
                            if self.revision.findText(rev) < 0:
                                self.revision.addItem(rev)
        for path in sorted(DATA.glob("*.html")):
            self.reports.addItem(path.name, path)
        self.note.setText("Lendo histórico…")
        self.background("catalog", catalog)

    def populate(self, data):
        groups, errors = data
        for combo in (self.sessions, self.a, self.b):
            combo.clear()
        self.b.addItem("Sem comparação")
        for path, rows, info in groups:
            r = rows[0]
            label = f"{r['mission']}  ·  {r['vessel']}  {r.get('revision','')}  /  {path.stem[-8:]}  ·  {len(rows)}"
            if "-grupo-" in path.stem:
                label += " · agrupado"
            for combo in (self.sessions, self.a, self.b):
                combo.addItem(label)
        self.groups = groups
        self.sessions.setCurrentIndex(len(groups)-1)
        self.b.setCurrentIndex(len(groups) if len(groups)>1 else 0)
        self.note.setText(f"{len(groups)} séries locais   " + ("Ignorados: "+", ".join(errors) if errors else ""))
        self.compare()

    def compare(self):
        sets, lines = [], []
        for tag, idx in (("A", self.a.currentIndex()), ("B", self.b.currentIndex()-1)):
            if idx >= 0:
                path, rows, (stats, messages) = self.groups[idx]
                sets.append(rows)
                ids = " + ".join(dict.fromkeys(r["session"][:8] for r in rows))
                lines.extend([f"{tag}   {rows[0]['mission']}   {ids}   /   {stats}", *filter(None, messages)])
        for graph in self.plots:
            graph.load(*sets)
        self.quality.setPlainText("\n".join(lines))

    def render(self, row):
        for key, label in self.values.items():
            value = scalar(row, key)
            label.setText(value)
            color = {"inválido": "#ff747e", "N/D": GOLD}.get(value, "#e6f5ff")
            if label.styleSheet() != f"color:{color}":
                label.setStyleSheet(f"color:{color}")
        self.inventory.setText("RECURSOS     " + resources(row))
        self.horizon.row = row
        self.horizon.update()
        for graph in self.graphs:
            graph.load(self.history)

    def identify(self, row):
        self.identity.setText("   /   ".join(str(row.get(k) or "—") for k in
                                           ("mission", "revision", "vessel", "situation")))

    def load(self):
        idx = self.sessions.currentIndex()
        if idx < 0 or self.live:
            return
        self.play.stop()
        path, self.rows, (_, self.messages) = self.groups[idx]
        self.status("Histórico   /   " + ("agrupado" if "-grupo-" in path.stem else path.stem[-8:]), CYAN)
        self.csv.setText("CSV  /  leitura")
        self.seek.setEnabled(True)
        self.seek.setRange(0, len(self.rows)-1)
        self.seek.setValue(0)
        self.frame(0)
        self.pause.setText("Reproduzir")
        self.tabs.setCurrentIndex(0)

    def frame(self, i):
        if not self.rows:
            return
        row = self.rows[i]
        self.identify(row)
        self.history.clear()
        self.history.extend(self.rows[max(0,i-299):i+1])
        self.render(row)
        self.log.setPlainText("\n".join(filter(None, self.messages[:i+1])))
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def toggle(self):
        if not self.rows:
            return
        if self.play.isActive():
            self.play.stop()
            self.pause.setText("Reproduzir")
        else:
            if self.seek.value() == self.seek.maximum():
                self.seek.setValue(0)
            self.pause.setText("Pausar")
            self.schedule()

    def schedule(self):
        i = self.seek.value()
        if i == len(self.rows)-1:
            self.pause.setText("Reproduzir")
            return
        try:
            a, b = (datetime.fromisoformat(r["utc"]) for r in self.rows[i:i+2])
            delay = (b-a).total_seconds()
        except (ValueError, TypeError, KeyError):
            delay = .2
        self.play.start(int(1000*min(2, max(.02, delay))))

    def advance(self):
        self.seek.setValue(self.seek.value()+1)
        self.schedule()

    def status(self, text, color):
        self.state.setText(text)
        self.state.setStyleSheet(f"color:{color};font-weight:bold")

    def background(self, key, fn):
        def task():
            try:
                self.mail.put((key, fn()))
            except Exception as exc:
                self.mail.put((key, "Indisponível · " + type(exc).__name__))
        t = Thread(target=task, daemon=True)
        t.start()
        return t

    def fetch(self):
        self.request.setEnabled(False)
        self.contract_text.setPlainText("Consultando…")
        self.background("contracts", query_contracts)

    def connect_live(self):
        pair = self.selection()
        if not pair or self.live:
            return
        mission, revision = pair
        self.play.stop()
        self.rows = []
        self.history.clear()
        self.log.clear()
        self.render({})
        self.seek.setEnabled(False)
        self.pause.setText("Reproduzir")
        self.identity.setText(f"{mission}   /   {revision}")
        self.status("Conectando…", GOLD)
        self.csv.setText("CSV  /  aguardando")
        self.tabs.setCurrentIndex(0)
        self.live = True
        self.stop_button.setEnabled(True)
        for w in (self.start, self.replay, self.mission, self.revision):
            w.setEnabled(False)
        self.pending = Event()
        self.worker = self.background("end", lambda: asa.monitor(
            mission, revision=revision, stop=self.pending,
            emit=lambda msg: self.mail.put(("live", msg))))

    def stop(self):
        self.pending.set()
        self.stop_button.setEnabled(False)
        self.status("Encerrando…", GOLD)

    def receive(self, msg):
        if isinstance(msg, str):
            self.status(msg, "#ff747e" if msg.startswith("Desconectado") else GOLD)
            self.log.appendPlainText(msg)
            self.csv.setText("CSV  /  aguardando")
            if self.last is not None:
                self.stale()
            return
        if self.history and self.history[-1]["session"] != msg["session"]:
            self.history.clear()
        self.history.append(msg)
        self.last = time.monotonic()
        self.status("●  Conectado", "#55e6ad")
        self.csv.setText("CSV  /  gravando  " + msg["session"][:8])
        self.identify(msg)
        self.render(msg)
        if msg.get("events") or msg.get("missing"):
            self.log.appendPlainText(f"UT {msg['ut']:.2f}   {msg['events']}   {msg['missing']}")

    def stale(self):
        self.last = None
        self.csv.setText("CSV  /  sem novas amostras")
        self.identity.setText(self.identity.text() + "   ·   DESATUALIZADO")
        self.inventory.setText("DESATUALIZADO   /   " + self.inventory.text())
        self.horizon.row = {}
        self.horizon.update()
        for label in self.values.values():
            label.setStyleSheet(f"color:{GOLD}")

    def poll(self):
        while not self.mail.empty():
            key, value = self.mail.get()
            if key == "catalog":
                if isinstance(value, str):
                    self.note.setText(value)
                else:
                    self.populate(value)
            elif key == "contracts":
                self.request.setEnabled(True)
                self.contract_text.setPlainText(datetime.now().strftime("%H:%M:%S") + "   /   " + value)
            elif key == "live":
                self.receive(value)
            elif key == "end":
                self.live = False
                if self.last is not None:
                    self.stale()
                self.csv.setText("CSV  /  inativo")
                self.status(value or "Offline", "#ff747e" if value else GOLD)
                self.stop_button.setEnabled(False)
                for w in (self.start, self.replay, self.mission, self.revision):
                    w.setEnabled(True)
                self.refresh()
        if self.last is not None and time.monotonic()-self.last > 2:
            self.status("Sem atualização", GOLD)
            self.stale()

    def closeEvent(self, event):
        if self.live:
            self.stop()
            event.ignore()
            QTimer.singleShot(200, self.close)
        else:
            event.accept()


if __name__ == "__main__":
    app = QApplication([])
    window = Control()
    window.show()
    raise SystemExit(app.exec())
