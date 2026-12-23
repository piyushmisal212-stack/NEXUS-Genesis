
from PySide6.QtCore import Qt, Signal

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QFrame,
    QSlider,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea
)

from core.personality import (
    PERSONALITY,
    DEFAULT_PERSONALITY
)


class SettingsWidget(QWidget):

    settings_applied = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.sliders = {}
        self.value_labels = {}

        self.build_interface()

    def build_interface(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(15)

        heading = QLabel("PERSONALITY CONTROL CENTRE")
        heading.setObjectName("accent")

        layout.addWidget(heading)

        subtitle = QLabel(
            "Customise how NEXUS communicates "
            "and interacts with you."
        )

        subtitle.setObjectName("muted")
        subtitle.setWordWrap(True)

        layout.addWidget(subtitle)

        # Scrollable settings area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        settings_layout = QVBoxLayout(container)
        settings_layout.setSpacing(16)

        traits = [
            (
                "humour",
                "Humour",
                "Serious to witty"
            ),
            (
                "warmth",
                "Warmth",
                "Reserved to friendly"
            ),
            (
                "formality",
                "Formality",
                "Casual to professional"
            ),
            (
                "technical_detail",
                "Technical Detail",
                "Concise to comprehensive"
            ),
            (
                "initiative",
                "Initiative",
                "Reactive to proactive"
            ),
            (
                "honesty",
                "Honesty",
                "Always prioritise factual accuracy"
            )
        ]

        for key, title, description in traits:

            card = self.create_trait_card(
                key, title, description
            )

            settings_layout.addWidget(card)

        settings_layout.addStretch()

        scroll.setWidget(container)

        layout.addWidget(scroll, 1)

        # Bottom controls
        button_layout = QHBoxLayout()

        reset_button = QPushButton("Restore Defaults")
        reset_button.setObjectName("secondaryButton")

        reset_button.clicked.connect(
            self.restore_defaults
        )

        self.save_button = QPushButton("Apply Settings")
        self.save_button.setObjectName("sendButton")

        self.save_button.clicked.connect(
            self.apply_settings
        )

        button_layout.addWidget(reset_button)
        button_layout.addStretch()
        button_layout.addWidget(self.save_button)

        layout.addLayout(button_layout)

        self.status_label = QLabel(
            "Adjust your preferences and click Apply."
        )

        self.status_label.setObjectName("muted")
        self.status_label.setWordWrap(True)

        layout.addWidget(self.status_label)

    def create_trait_card(
        self, key, title, description
    ):

        card = QFrame()
        card.setObjectName("settingsCard")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()

        name = QLabel(title)

        value = QLabel(f"{PERSONALITY[key]}%")
        value.setObjectName("accent")

        header.addWidget(name)
        header.addStretch()
        header.addWidget(value)

        layout.addLayout(header)

        slider = QSlider(
            Qt.Orientation.Horizontal
        )

        slider.setRange(0, 100)
        slider.setSingleStep(5)
        slider.setPageStep(5)
        slider.setValue(PERSONALITY[key])

        self.sliders[key] = slider
        self.value_labels[key] = value

        slider.valueChanged.connect(
            lambda number, trait=key:
            self.update_value(trait, number)
        )

        if key == "honesty":
            slider.setEnabled(False)

        layout.addWidget(slider)

        details = QLabel(description)
        details.setObjectName("muted")

        layout.addWidget(details)

        return card

    def update_value(self, key, value):

        self.value_labels[key].setText(
            f"{value}%"
        )

        self.status_label.setText(
            "Unsaved changes"
        )

    def apply_settings(self):

        values = {
            key: slider.value()
            for key, slider in self.sliders.items()
        }

        values["honesty"] = 100

        self.settings_applied.emit(values)

    def restore_defaults(self):

        for key, value in DEFAULT_PERSONALITY.items():

            self.sliders[key].setValue(value)

        self.status_label.setText(
            "Defaults restored. Click Apply to save."
        )

    def sync_values(self, values):

        for key, value in values.items():

            if key in self.sliders:
                self.sliders[key].setValue(value)

    def show_status(self, message):

        self.status_label.setText(message)
