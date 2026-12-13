from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from .analysis import scalar
from .postflight import number

CYAN, GOLD, WHITE = "#53dfed", "#ffc766", "#e3efff"


class Horizon(QWidget):
    row = {}

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = min(self.width(), self.height()) / 2 - 10
        if r <= 0:
            return
        pitch, roll = (number(self.row, k) for k in ("pitch", "roll"))
        legacy = self.row.get("version") == "0.1.0"
        if legacy or pitch is None or roll is None or abs(pitch) > 90 or abs(roll) > 180:
            p.setPen(GOLD)
            p.drawText(self.rect(), Qt.AlignCenter, "Atitude legada" if legacy else "Sem atitude válida")
            return
        p.translate(self.width()/2, self.height()/2)
        p.scale(r/100, r/100)
        circle = QPainterPath()
        circle.addEllipse(QRectF(-99, -99, 198, 198))
        p.save()
        p.setClipPath(circle)
        p.rotate(-roll)
        p.translate(0, pitch*2)
        p.fillRect(-110, -300, 220, 300, QColor("#17649b"))
        p.fillRect(-110, 0, 220, 300, QColor("#725041"))
        p.setPen(QPen(QColor(WHITE), 1))
        p.drawLine(-100, 0, 100, 0)
        for i in range(-90, 91, 10):
            if i:
                p.drawLine(-19, -2*i, 19, -2*i)
                p.drawText(23, -2*i+4, str(i))
        p.restore()
        p.setPen(QPen(QColor(GOLD), 3))
        for d in [-1, 1]:
            p.drawLine(d*55, 0, d*14, 0)
            p.drawLine(d*14, 0, d*14, 7)
        p.drawPoint(0, 0)
        if abs(pitch) > 85:
            p.drawText(QRectF(-90, 46, 180, 22), Qt.AlignCenter, "Roll incerto")


class Plot(QWidget):
    def __init__(self, key, title):
        super().__init__()
        self.key, self.title = key, title
        self.setMinimumSize(250, 120)
        self.series = []

    def load(self, *groups):
        self.series = []
        for rows in groups:
            points = []
            last = None
            for row in rows:
                t, y, ut = (number(row, k) for k in ("met", self.key, "ut"))
                if None in (t, y, ut) or scalar(row, self.key) == "inválido":
                    last = None
                    continue
                points.append((t, y, last is None or not 0 < ut-last <= .5))
                last = ut
            self.series.append(points)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#101f34"))
        p.setPen(QColor(WHITE))
        p.drawText(12, 21, self.title)
        points = [point for series in self.series for point in series]
        if not points:
            p.drawText(self.rect(), Qt.AlignCenter, "N/D")
            return
        ts, ys, _ = zip(*points)
        start, end, lo, hi = min(ts), max(ts), min(ys), max(ys)
        w, h = self.width()-87, self.height()-64
        p.setPen(QColor("#96aec8"))
        p.drawText(9, 40, f"{hi:.5g}")
        p.drawText(9, h+36, f"{lo:.5g}")
        p.drawText(76, h+55, f"{start:.1f}")
        p.drawText(w-20, h+55, f"MET {end:.1f} s")
        p.setPen(QColor("#263c55"))
        for i in range(5):
            y = 34 + int(h*i/4)
            p.drawLine(76, y, w+76, y)
        p.setRenderHint(QPainter.Antialiasing)
        for series, color in zip(self.series, (CYAN, GOLD)):
            path = QPainterPath()
            for t, value, split in series:
                x = 76 + w*(t-start)/(end-start or 1)
                y = 34 + h*(hi-value)/(hi-lo or 1)
                (path.moveTo if split else path.lineTo)(x, y)
            p.setPen(QPen(QColor(color), 1.8))
            p.drawPath(path)
