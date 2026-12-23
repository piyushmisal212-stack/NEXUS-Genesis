
import math

from PySide6.QtWidgets import QWidget

from PySide6.QtCore import (
    Qt,
    QTimer,
    QPointF
)

from PySide6.QtGui import (
    QPainter,
    QPen,
    QColor
)


class NexusOrb(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setMinimumSize(100, 100)

        self.angle = 0
        self.state = "ready"

        self.timer = QTimer(self)

        self.timer.timeout.connect(
            self.animate
        )

        self.timer.start(40)

    def set_state(self, state):

        self.state = state

        self.update()

    def animate(self):

        speed = (
            4 if self.state == "thinking" else 1
        )

        self.angle = (
            self.angle + speed
        ) % 360

        if self.isVisible():

            self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.translate(
            self.width() / 2,
            self.height() / 2
        )

        scale = min(
            self.width(),
            self.height()
        ) / 260

        painter.scale(scale, scale)

        painter.setBrush(
            Qt.BrushStyle.NoBrush
        )

        # Reactive colour
        color = QColor(
            "#fbbf24"
            if self.state == "thinking"
            else "#22d3ee"
        )

        faint = QColor(color)
        faint.setAlpha(95)

        # Concentric rings
        painter.setPen(QPen(faint, 1))

        for radius in (
            35, 52, 72, 92, 112
        ):

            painter.drawEllipse(
                QPointF(0, 0),
                radius,
                radius
            )

        # Rotating segments
        painter.save()

        painter.rotate(self.angle)

        painter.setPen(
            QPen(color, 2.5)
        )

        for i in range(6):

            painter.drawArc(
                -104,
                -104,
                208,
                208,
                i * 60 * 16,
                35 * 16
            )

        painter.restore()

        # Outer markings
        painter.setPen(
            QPen(faint, 1)
        )

        for i in range(60):

            theta = math.radians(i * 6)

            start = QPointF(
                116 * math.cos(theta),
                116 * math.sin(theta)
            )

            end = QPointF(
                121 * math.cos(theta),
                121 * math.sin(theta)
            )

            painter.drawLine(start, end)

        # Central N symbol
        pen = QPen(color, 5)

        pen.setCapStyle(
            Qt.PenCapStyle.RoundCap
        )

        painter.setPen(pen)

        painter.drawLine(
            -22, 28, -22, -28
        )

        painter.drawLine(
            -22, -28, 22, 28
        )

        painter.drawLine(
            22, 28, 22, -28
        )

        painter.end()
