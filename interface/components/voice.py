
import math
import traceback

from threading import Event

from PySide6.QtCore import (
    Qt,
    Signal,
    QThread,
    QTimer,
    QSettings,
    QRectF
)

from PySide6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QFont
)

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QSlider,
    QCheckBox,
    QPlainTextEdit,
    QProgressBar,
    QFrame,
    QScrollArea
)

from voice.engine import BRITISH_VOICES


# ==========================================
# AUDIO BACKGROUND WORKER
# ==========================================

class AudioWorker(QThread):

    status_changed = Signal(str)
    level_changed = Signal(float)

    def __init__(
        self,
        engine,
        mode,
        text="",
        voice="bm_lewis",
        speed=1.0,
        threshold=0.012,
        parent=None
    ):

        super().__init__(parent)

        self.engine = engine
        self.mode = mode
        self.text = text
        self.voice = voice
        self.speed = speed
        self.threshold = threshold

        self.cancel_event = Event()
        self.finish_event = Event()

        self.result = ""
        self.error = None

    def request_stop(self):

        self.cancel_event.set()

    def finish_recording(self):

        self.finish_event.set()

    def run(self):

        try:

            if self.mode == "listen":

                self.status_changed.emit(
                    "Listening"
                )

                audio = self.engine.record(
                    self.cancel_event,
                    self.finish_event,
                    level_callback=self.level_changed.emit,
                    threshold=self.threshold
                )

                if self.cancel_event.is_set():
                    return

                if audio is None:
                    return

                self.status_changed.emit(
                    "Transcribing locally..."
                )

                self.result = self.engine.transcribe(
                    audio,
                    self.cancel_event
                )

            elif self.mode == "speak":

                self.engine.speak(
                    self.text,
                    self.cancel_event,
                    voice=self.voice,
                    speed=self.speed,
                    level_callback=self.level_changed.emit,
                    status_callback=self.status_changed.emit
                )

        except Exception as error:

            self.error = (
                f"{type(error).__name__}: {error}"
            )

            traceback.print_exc()

        finally:

            self.level_changed.emit(0.0)


# ==========================================
# REACTIVE VOICE ORB
# ==========================================

class VoiceOrb(QWidget):

    def __init__(self, parent=None):

        super().__init__(parent)

        self.level = 0.0
        self.target_level = 0.0
        self.phase = 0.0
        self.state = "ready"

        self.setMinimumSize(230, 230)
        self.setMaximumHeight(270)

        self.timer = QTimer(self)
        self.timer.setInterval(33)

        self.timer.timeout.connect(
            self.animate
        )

        self.timer.start()

    def set_level(self, level):

        self.target_level = max(
            0.0,
            min(1.0, float(level))
        )

    def set_state(self, state):

        self.state = state
        self.update()

    def animate(self):

        if not self.isVisible():
            return

        self.phase += 0.045

        self.level += (
            self.target_level - self.level
        ) * 0.20

        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        centre_x = self.width() / 2
        centre_y = self.height() / 2

        size = min(
            self.width(),
            self.height()
        )

        radius = size * 0.32

        colors = {
            "ready": "#22d3ee",
            "listening": "#38bdf8",
            "thinking": "#a78bfa",
            "speaking": "#22d3ee",
            "error": "#f87171"
        }

        color = QColor(
            colors.get(
                self.state,
                "#22d3ee"
            )
        )

        # ----------------------------------
        # CONCENTRIC RINGS
        # ----------------------------------

        for index in range(5):

            ring_radius = (
                radius * (0.55 + index * 0.13)
                + self.level * 7
            )

            ring_color = QColor(color)

            ring_color.setAlpha(
                200 - index * 28
            )

            painter.setPen(
                QPen(ring_color, 1.5)
            )

            painter.drawEllipse(
                QRectF(
                    centre_x - ring_radius,
                    centre_y - ring_radius,
                    ring_radius * 2,
                    ring_radius * 2
                )
            )

        # ----------------------------------
        # ROTATING ARC
        # ----------------------------------

        painter.setPen(
            QPen(color, 2.4)
        )

        arc_radius = radius + 8

        painter.drawArc(
            QRectF(
                centre_x - arc_radius,
                centre_y - arc_radius,
                arc_radius * 2,
                arc_radius * 2
            ),
            int(self.phase * 180) * 16,
            65 * 16
        )

        # ----------------------------------
        # AUDIO RESPONSIVE OUTER RING
        # ----------------------------------

        for index in range(60):

            angle = (
                index * 2 * math.pi / 60
            )

            wave = abs(
                math.sin(
                    index * 0.65 + self.phase
                )
            )

            inner_radius = radius + 14

            outer_radius = (
                inner_radius
                + 3
                + self.level * 17 * wave
            )

            painter.setPen(
                QPen(color, 1.3)
            )

            painter.drawLine(

                int(
                    centre_x
                    + inner_radius * math.cos(angle)
                ),

                int(
                    centre_y
                    + inner_radius * math.sin(angle)
                ),

                int(
                    centre_x
                    + outer_radius * math.cos(angle)
                ),

                int(
                    centre_y
                    + outer_radius * math.sin(angle)
                )

            )

        # ----------------------------------
        # CENTRAL AUDIO WAVEFORM
        # ----------------------------------

        if self.state in (
            "listening",
            "speaking"
        ):

            painter.setPen(
                QPen(
                    color,
                    3,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap
                )
            )

            for index in range(15):

                x = centre_x + (
                    index - 7
                ) * 6

                height = (
                    4
                    + self.level
                    * 55
                    * abs(
                        math.sin(
                            index * 0.75
                            + self.phase
                        )
                    )
                )

                painter.drawLine(
                    int(x),
                    int(centre_y - height / 2),
                    int(x),
                    int(centre_y + height / 2)
                )

        else:

            painter.setPen(color)

            painter.setFont(
                QFont(
                    "Segoe UI",
                    36,
                    QFont.Weight.Light
                )
            )

            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "N"
            )

        painter.end()


# ==========================================
# NEXUS VOICE PAGE
# ==========================================

class VoiceWidget(QWidget):

    listen_requested = Signal()
    finish_requested = Signal()
    stop_requested = Signal()
    preview_requested = Signal()
    read_requested = Signal()
    submit_requested = Signal(str)

    def __init__(self, parent=None):

        super().__init__(parent)

        self.settings = QSettings(
            "ProjectGenesis",
            "NexusVoice"
        )

        self.create_interface()

        self.load_preferences()

        self.voice_selector.currentIndexChanged.connect(
            self.save_preferences
        )

        self.speed_slider.valueChanged.connect(
            self.save_preferences
        )

        self.sensitivity_slider.valueChanged.connect(
            self.save_preferences
        )

        self.set_mode("ready")

    # ======================================
    # CREATE INTERFACE
    # ======================================

    def create_interface(self):

        outer_layout = QVBoxLayout(self)

        outer_layout.setContentsMargins(
            0, 0, 0, 0
        )

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        scroll.setFrameShape(
            QFrame.Shape.NoFrame
        )

        content = QWidget()

        layout = QVBoxLayout(content)

        layout.setContentsMargins(
            20, 18, 20, 18
        )

        layout.setSpacing(10)

        # ----------------------------------
        # HEADER
        # ----------------------------------

        header = QLabel(
            "NEXUS VOICE INTELLIGENCE"
        )

        header.setObjectName("accent")

        layout.addWidget(header)

        subtitle = QLabel(
            "Natural British speech | Local audio engine"
        )

        subtitle.setObjectName("muted")
        subtitle.setWordWrap(True)

        layout.addWidget(subtitle)

        # ----------------------------------
        # REACTIVE ORB
        # ----------------------------------

        self.orb = VoiceOrb()

        layout.addWidget(
            self.orb,
            alignment=Qt.AlignmentFlag.AlignCenter
        )

        self.status = QLabel("Ready")

        self.status.setObjectName("heading")

        self.status.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.status.setTextFormat(
            Qt.TextFormat.PlainText
        )

        self.status.setWordWrap(True)

        layout.addWidget(self.status)

        # ----------------------------------
        # AUDIO LEVEL METER
        # ----------------------------------

        self.level_meter = QProgressBar()

        self.level_meter.setRange(0, 100)
        self.level_meter.setTextVisible(False)
        self.level_meter.setFixedHeight(5)
        self.level_meter.setValue(0)

        layout.addWidget(self.level_meter)

        # ----------------------------------
        # LIVE TRANSCRIPT
        # ----------------------------------

        label = QLabel("VOICE TRANSCRIPT")

        label.setObjectName("accent")

        layout.addWidget(label)

        self.transcript = QPlainTextEdit()

        self.transcript.setPlaceholderText(
            "Your recognised speech will appear here..."
        )

        self.transcript.setFixedHeight(65)

        layout.addWidget(self.transcript)

        # ----------------------------------
        # RESPONSE
        # ----------------------------------

        response_label = QLabel(
            "NEXUS RESPONSE"
        )

        response_label.setObjectName("accent")

        layout.addWidget(response_label)

        self.response = QPlainTextEdit()

        self.response.setReadOnly(True)

        self.response.setPlaceholderText(
            "NEXUS is ready to talk."
        )

        self.response.setMinimumHeight(90)

        layout.addWidget(
            self.response, 1
        )

        # ----------------------------------
        # PRIMARY CONTROLS
        # ----------------------------------

        controls = QHBoxLayout()

        self.listen_button = QPushButton(
            "Start Listening"
        )

        self.listen_button.setObjectName(
            "sendButton"
        )

        self.finish_button = QPushButton(
            "Finish"
        )

        self.stop_button = QPushButton(
            "Stop"
        )

        self.listen_button.clicked.connect(
            self.listen_requested.emit
        )

        self.finish_button.clicked.connect(
            self.finish_requested.emit
        )

        self.stop_button.clicked.connect(
            self.stop_requested.emit
        )

        controls.addWidget(
            self.listen_button, 2
        )

        controls.addWidget(
            self.finish_button, 1
        )

        controls.addWidget(
            self.stop_button, 1
        )

        layout.addLayout(controls)

        self.send_text_button = QPushButton(
            "Send Transcript"
        )

        self.send_text_button.clicked.connect(
            self.send_transcript
        )

        layout.addWidget(
            self.send_text_button
        )

        # ----------------------------------
        # VOICE CONFIGURATION
        # ----------------------------------

        config = QFrame()

        config.setObjectName("voiceConfig")

        config.setStyleSheet("""
            QFrame#voiceConfig {
                background: #142131;
                border-radius: 8px;
            }

            QLabel {
                background: transparent;
            }
        """)

        config_layout = QVBoxLayout(config)

        config_layout.setContentsMargins(
            10, 8, 10, 8
        )

        # Voice selection

        voice_row = QHBoxLayout()

        voice_row.addWidget(
            QLabel("Voice")
        )

        self.voice_selector = QComboBox()

        for name, voice_id in (
            BRITISH_VOICES.items()
        ):

            self.voice_selector.addItem(
                name,
                voice_id
            )

        voice_row.addWidget(
            self.voice_selector, 1
        )

        self.preview_button = QPushButton(
            "Preview"
        )

        self.preview_button.clicked.connect(
            self.preview_requested.emit
        )

        voice_row.addWidget(
            self.preview_button
        )

        config_layout.addLayout(voice_row)

        # ----------------------------------
        # SPEAKING SPEED
        # ----------------------------------

        speed_row = QHBoxLayout()

        self.speed_label = QLabel(
            "Speed: 1.00x"
        )

        speed_row.addWidget(
            self.speed_label
        )

        self.speed_slider = QSlider(
            Qt.Orientation.Horizontal
        )

        self.speed_slider.setRange(75, 125)
        self.speed_slider.setValue(100)

        self.speed_slider.valueChanged.connect(
            self.update_speed
        )

        speed_row.addWidget(
            self.speed_slider, 1
        )

        config_layout.addLayout(speed_row)

        # ----------------------------------
        # MICROPHONE SENSITIVITY
        # ----------------------------------

        sensitivity_row = QHBoxLayout()

        self.sensitivity_label = QLabel(
            "Mic sensitivity"
        )

        sensitivity_row.addWidget(
            self.sensitivity_label
        )

        self.sensitivity_slider = QSlider(
            Qt.Orientation.Horizontal
        )

        self.sensitivity_slider.setRange(
            2, 25
        )

        self.sensitivity_slider.setValue(12)

        self.sensitivity_slider.setInvertedAppearance(
            True
        )

        self.sensitivity_slider.valueChanged.connect(
            self.update_sensitivity
        )

        sensitivity_row.addWidget(
            self.sensitivity_slider, 1
        )

        config_layout.addLayout(
            sensitivity_row
        )

        # ----------------------------------
        # CONTINUOUS CONVERSATION
        # ----------------------------------

        self.continuous_checkbox = QCheckBox(
            "Continuous conversation"
        )

        config_layout.addWidget(
            self.continuous_checkbox
        )

        self.auto_send_checkbox = QCheckBox(
            "Automatically send recognised speech"
        )

        self.auto_send_checkbox.setChecked(
            True
        )

        config_layout.addWidget(
            self.auto_send_checkbox
        )

        # ----------------------------------
        # READ ALOUD
        # ----------------------------------

        self.read_button = QPushButton(
            "Read Last Response Aloud"
        )

        self.read_button.clicked.connect(
            self.read_requested.emit
        )

        config_layout.addWidget(
            self.read_button
        )

        layout.addWidget(config)

        # ----------------------------------
        # PRIVACY NOTICE
        # ----------------------------------

        note = QLabel(
            "Microphone audio is processed locally. "
            "Recognised text and relevant context "
            "are sent to NVIDIA."
        )

        note.setObjectName("muted")
        note.setWordWrap(True)

        layout.addWidget(note)

        scroll.setWidget(content)

        outer_layout.addWidget(scroll)

        self.update_sensitivity(
            self.sensitivity_slider.value()
        )

    # ======================================
    # VOICE PREFERENCES
    # ======================================

    def load_preferences(self):

        voice = self.settings.value(
            "voice",
            "bm_lewis"
        )

        index = self.voice_selector.findData(
            voice
        )

        if index >= 0:

            self.voice_selector.setCurrentIndex(
                index
            )

        self.speed_slider.setValue(
            self.settings.value(
                "speed",
                100,
                type=int
            )
        )

        self.sensitivity_slider.setValue(
            self.settings.value(
                "sensitivity",
                12,
                type=int
            )
        )

    def save_preferences(self, *_):

        self.settings.setValue(
            "voice",
            self.selected_voice()
        )

        self.settings.setValue(
            "speed",
            self.speed_slider.value()
        )

        self.settings.setValue(
            "sensitivity",
            self.sensitivity_slider.value()
        )

        self.settings.sync()

    def selected_voice(self):

        return self.voice_selector.currentData()

    def selected_speed(self):

        return self.speed_slider.value() / 100

    def selected_threshold(self):

        return (
            self.sensitivity_slider.value()
            / 1000
        )

    def update_speed(self, value):

        self.speed_label.setText(
            f"Speed: {value / 100:.2f}x"
        )

    def update_sensitivity(self, value):

        self.sensitivity_label.setText(
            f"Mic threshold: {value / 1000:.3f}"
        )

    # ======================================
    # AUDIO VISUALISATION
    # ======================================

    def set_level(self, level):

        self.orb.set_level(level)

        self.level_meter.setValue(
            int(
                max(0, min(1, level)) * 100
            )
        )

    def set_status(self, text):

        self.status.setText(text)

        lowered = text.lower()

        if "error" in lowered:

            self.orb.set_state("error")

        elif lowered == "listening":

            self.orb.set_state("listening")

        elif lowered == "speaking":

            self.orb.set_state("speaking")

        elif any(
            word in lowered
            for word in (
                "thinking",
                "preparing",
                "transcribing",
                "stopping"
            )
        ):

            self.orb.set_state("thinking")

        else:

            self.orb.set_state("ready")

    # ======================================
    # BUTTON STATE MANAGEMENT
    # ======================================

    def set_mode(self, mode):

        ready = mode == "ready"

        listening = mode == "listening"

        self.listen_button.setEnabled(ready)

        self.finish_button.setEnabled(listening)

        self.stop_button.setEnabled(not ready)

        self.preview_button.setEnabled(ready)

        self.read_button.setEnabled(ready)

        self.send_text_button.setEnabled(ready)

        self.voice_selector.setEnabled(ready)

        self.speed_slider.setEnabled(ready)

        self.sensitivity_slider.setEnabled(ready)

        self.transcript.setReadOnly(not ready)

    def send_transcript(self):

        text = (
            self.transcript
            .toPlainText()
            .strip()
        )

        if text:

            self.submit_requested.emit(text)
