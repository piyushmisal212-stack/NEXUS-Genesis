
from PySide6.QtCore import (
    Qt,
    Signal,
    QSettings
)

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QPlainTextEdit,
    QCheckBox,
    QSpinBox,
    QFrame,
    QScrollArea
)


class ResearchWidget(QWidget):

    research_requested = Signal(str)

    settings_changed = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self.settings = QSettings(
            "ProjectGenesis",
            "NexusExplorer"
        )

        self.create_interface()

        self.load_preferences()

        self.connect_preferences()

        self.set_busy(False)

    # ======================================
    # CREATE RESEARCH INTERFACE
    # ======================================

    def create_interface(self):

        outer = QVBoxLayout(self)

        outer.setContentsMargins(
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
            24, 20, 24, 20
        )

        layout.setSpacing(14)

        # ----------------------------------
        # PAGE HEADER
        # ----------------------------------

        heading = QLabel(
            "NEXUS RESEARCH CENTRE"
        )

        heading.setObjectName("accent")

        layout.addWidget(heading)

        subtitle = QLabel(
            "Explore live information, research "
            "topics and verify facts using web sources."
        )

        subtitle.setWordWrap(True)

        subtitle.setObjectName("muted")

        layout.addWidget(subtitle)

        # ----------------------------------
        # NETWORK STATUS
        # ----------------------------------

        self.network_status = QLabel(
            "Internet research disabled"
        )

        self.network_status.setWordWrap(True)

        layout.addWidget(
            self.network_status
        )

        # ----------------------------------
        # RESEARCH QUERY
        # ----------------------------------

        label = QLabel(
            "WHAT WOULD YOU LIKE TO EXPLORE?"
        )

        label.setObjectName("accent")

        layout.addWidget(label)

        self.query = QPlainTextEdit()

        self.query.setPlaceholderText(
            "Research a topic, ask about current "
            "events, compare technologies or "
            "investigate scientific developments..."
        )

        self.query.setMinimumHeight(130)

        layout.addWidget(
            self.query
        )

        actions = QHBoxLayout()

        self.search_button = QPushButton(
            "Research"
        )

        self.search_button.setObjectName(
            "sendButton"
        )

        self.search_button.clicked.connect(
            self.submit_research
        )

        self.news_button = QPushButton(
            "Latest News"
        )

        self.news_button.clicked.connect(
            self.submit_news
        )

        actions.addWidget(
            self.search_button, 2
        )

        actions.addWidget(
            self.news_button, 1
        )

        layout.addLayout(actions)

        # ----------------------------------
        # EXAMPLE RESEARCH TOPICS
        # ----------------------------------

        examples_heading = QLabel(
            "EXPLORE SOMETHING NEW"
        )

        examples_heading.setObjectName(
            "accent"
        )

        layout.addWidget(
            examples_heading
        )

        examples = [

            "Latest developments in humanoid robotics",

            "Recent ISRO space missions",

            "Current advances in artificial intelligence",

            "Latest developments in electric vehicles"

        ]

        for example in examples:

            button = QPushButton(example)

            button.setToolTip(
                "Fill research query"
            )

            button.clicked.connect(
                lambda checked=False, text=example:
                    self.query.setPlainText(text)
            )

            layout.addWidget(button)

        # ----------------------------------
        # EXPLORER CONFIGURATION
        # ----------------------------------

        settings_frame = QFrame()

        settings_frame.setObjectName(
            "researchSettings"
        )

        settings_frame.setStyleSheet("""
            QFrame#researchSettings {
                background: #142131;
                border: 1px solid #263747;
                border-radius: 8px;
            }
        """)

        settings_layout = QVBoxLayout(
            settings_frame
        )

        settings_layout.setContentsMargins(
            12, 12, 12, 12
        )

        config_heading = QLabel(
            "INTERNET ACCESS"
        )

        config_heading.setObjectName(
            "accent"
        )

        settings_layout.addWidget(
            config_heading
        )

        self.enabled_checkbox = QCheckBox(
            "Enable internet research"
        )

        settings_layout.addWidget(
            self.enabled_checkbox
        )

        self.automatic_checkbox = QCheckBox(
            "Automatically search when needed"
        )

        settings_layout.addWidget(
            self.automatic_checkbox
        )

        automatic_note = QLabel(
            "Allows NEXUS to search automatically "
            "when recognised current-information "
            "phrases appear in your question."
        )

        automatic_note.setWordWrap(True)

        automatic_note.setObjectName("muted")

        settings_layout.addWidget(
            automatic_note
        )

        self.pages_checkbox = QCheckBox(
            "Read webpages for deeper research"
        )

        settings_layout.addWidget(
            self.pages_checkbox
        )

        source_row = QHBoxLayout()

        source_row.addWidget(
            QLabel("Maximum sources")
        )

        self.source_count = QSpinBox()

        self.source_count.setRange(
            3, 10
        )

        self.source_count.setValue(6)

        source_row.addStretch()

        source_row.addWidget(
            self.source_count
        )

        settings_layout.addLayout(
            source_row
        )

        layout.addWidget(
            settings_frame
        )

        # ----------------------------------
        # PRIVACY AND INFORMATION
        # ----------------------------------

        privacy = QLabel(
            "PRIVACY AND DATA USAGE"
        )

        privacy.setObjectName("accent")

        layout.addWidget(privacy)

        notice = QLabel(
            "Your research query is sent to "
            "external search services.\n\n"
            "When webpage reading is enabled, "
            "NEXUS contacts selected public websites.\n\n"
            "Search evidence and relevant assistant "
            "context are sent to NVIDIA for reasoning.\n\n"
            "Research responses and source links are "
            "saved in your local conversation history.\n\n"
            "Do not include passwords, API keys or "
            "confidential information in search queries."
        )

        notice.setWordWrap(True)

        notice.setObjectName("muted")

        layout.addWidget(notice)

        self.status = QLabel(
            "Explorer ready."
        )

        self.status.setWordWrap(True)

        self.status.setTextFormat(
            Qt.TextFormat.PlainText
        )

        layout.addWidget(self.status)

        layout.addStretch()

        scroll.setWidget(content)

        outer.addWidget(scroll)

    # ======================================
    # PERSISTENT SETTINGS
    # ======================================

    def load_preferences(self):

        self.enabled_checkbox.setChecked(
            self.settings.value(
                "enabled",
                False,
                type=bool
            )
        )

        self.automatic_checkbox.setChecked(
            self.settings.value(
                "automatic",
                False,
                type=bool
            )
        )

        self.pages_checkbox.setChecked(
            self.settings.value(
                "read_pages",
                True,
                type=bool
            )
        )

        self.source_count.setValue(
            self.settings.value(
                "max_results",
                6,
                type=int
            )
        )

        self.update_network_status()

    def connect_preferences(self):

        self.enabled_checkbox.toggled.connect(
            self.save_preferences
        )

        self.automatic_checkbox.toggled.connect(
            self.save_preferences
        )

        self.pages_checkbox.toggled.connect(
            self.save_preferences
        )

        self.source_count.valueChanged.connect(
            self.save_preferences
        )

    def get_preferences(self):

        return {
            "enabled":
                self.enabled_checkbox.isChecked(),

            "automatic":
                self.automatic_checkbox.isChecked(),

            "read_pages":
                self.pages_checkbox.isChecked(),

            "max_results":
                self.source_count.value()
        }

    def save_preferences(self, *_):

        for key, value in (
            self.get_preferences().items()
        ):

            self.settings.setValue(
                key,
                value
            )

        self.settings.sync()

        self.update_network_status()

        self.settings_changed.emit()

    # ======================================
    # NETWORK STATUS
    # ======================================

    def update_network_status(self):

        enabled = (
            self.enabled_checkbox.isChecked()
        )

        self.network_status.setText(
            "Internet research enabled"
            if enabled
            else "Internet research disabled"
        )

        color = (
            "#4ade80"
            if enabled
            else "#94a3b8"
        )

        self.network_status.setStyleSheet(
            f"color: {color};"
        )

    # ======================================
    # SUBMIT RESEARCH
    # ======================================

    def submit_research(self):

        self.submit("/research")

    def submit_news(self):

        self.submit("/news")

    def submit(self, command):

        if not self.enabled_checkbox.isChecked():

            self.show_status(
                "Enable internet research first."
            )

            return

        text = self.query.toPlainText().strip()

        if not text:

            self.show_status(
                "Enter a research question first."
            )

            return

        self.research_requested.emit(
            f"{command} {text}"
        )

    # ======================================
    # BUSY STATE
    # ======================================

    def set_busy(self, busy):

        enabled = not busy

        self.search_button.setEnabled(enabled)

        self.news_button.setEnabled(enabled)

        self.enabled_checkbox.setEnabled(enabled)

        self.automatic_checkbox.setEnabled(enabled)

        self.pages_checkbox.setEnabled(enabled)

        self.source_count.setEnabled(enabled)

    def show_status(self, message):

        self.status.setText(message)
