
import json

from datetime import datetime

from PySide6.QtCore import (
    Qt,
    Signal
)

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QPlainTextEdit,
    QScrollArea,
    QFrame
)


class AgentWidget(QWidget):

    plan_requested = Signal(str)

    execute_requested = Signal()

    stop_requested = Signal()

    workspace_requested = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self.current_plan = None

        self.busy = False

        self.create_interface()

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
            20, 20, 20, 20
        )

        layout.setSpacing(12)

        heading = QLabel(
            "NEXUS AGENT INTELLIGENCE"
        )

        heading.setObjectName("accent")

        layout.addWidget(heading)

        subtitle = QLabel(
            "Plan, approve and execute controlled "
            "computer actions."
        )

        subtitle.setObjectName("muted")

        subtitle.setWordWrap(True)

        layout.addWidget(subtitle)

        label = QLabel(
            "WHAT SHOULD NEXUS DO?"
        )

        label.setObjectName("accent")

        layout.addWidget(label)

        self.request = QPlainTextEdit()

        self.request.setPlaceholderText(
            "Open Notepad, calculate an expression, "
            "create a document or open a website..."
        )

        self.request.setFixedHeight(100)

        layout.addWidget(self.request)

        row = QHBoxLayout()

        self.plan_button = QPushButton(
            "Generate Action Plan"
        )

        self.plan_button.setObjectName(
            "sendButton"
        )

        self.plan_button.clicked.connect(
            self.submit
        )

        row.addWidget(
            self.plan_button, 2
        )

        self.stop_button = QPushButton("Stop")

        self.stop_button.clicked.connect(
            self.stop_requested.emit
        )

        row.addWidget(self.stop_button)

        layout.addLayout(row)

        examples = [
            "Open Notepad.",
            "Calculate (25 * 8) / 4.",
            "Create a text file called robotics.txt "
            "containing a robotic arm project plan.",
            "Open https://www.isro.gov.in.",
            "List the files in my agent workspace."
        ]

        for example in examples:

            button = QPushButton(example)

            button.clicked.connect(
                lambda checked=False, text=example:
                    self.request.setPlainText(text)
            )

            layout.addWidget(button)

        label = QLabel("PROPOSED ACTION")

        label.setObjectName("accent")

        layout.addWidget(label)

        self.plan_view = QPlainTextEdit()

        self.plan_view.setReadOnly(True)

        self.plan_view.setMinimumHeight(170)

        self.plan_view.setPlaceholderText(
            "The complete action and arguments "
            "will be displayed here before execution."
        )

        layout.addWidget(self.plan_view)

        row = QHBoxLayout()

        self.approve_button = QPushButton(
            "Approve & Execute"
        )

        self.approve_button.setObjectName(
            "sendButton"
        )

        self.approve_button.clicked.connect(
            self.execute_requested.emit
        )

        row.addWidget(
            self.approve_button, 2
        )

        self.reject_button = QPushButton(
            "Reject"
        )

        self.reject_button.clicked.connect(
            self.reject_plan
        )

        row.addWidget(self.reject_button)

        layout.addLayout(row)

        label = QLabel("EXECUTION RESULT")

        label.setObjectName("accent")

        layout.addWidget(label)

        self.result = QPlainTextEdit()

        self.result.setReadOnly(True)

        self.result.setMinimumHeight(120)

        layout.addWidget(self.result)

        self.workspace_button = QPushButton(
            "Open Agent Workspace"
        )

        self.workspace_button.clicked.connect(
            self.workspace_requested.emit
        )

        layout.addWidget(self.workspace_button)

        label = QLabel("SESSION ACTION LOG")

        label.setObjectName("accent")

        layout.addWidget(label)

        self.log = QPlainTextEdit()

        self.log.setReadOnly(True)

        self.log.setMinimumHeight(100)

        layout.addWidget(self.log)

        self.status = QLabel(
            "Agent ready. Approval required."
        )

        self.status.setWordWrap(True)

        self.status.setTextFormat(
            Qt.TextFormat.PlainText
        )

        layout.addWidget(self.status)

        security = QLabel(
            "Agent files are restricted to its workspace. "
            "Existing files cannot be overwritten. "
            "Arbitrary shell execution is not available."
        )

        security.setWordWrap(True)

        security.setObjectName("muted")

        layout.addWidget(security)

        layout.addStretch()

        scroll.setWidget(content)

        outer.addWidget(scroll)

        self.set_busy(False)

    def submit(self):

        if self.busy:
            return

        text = (
            self.request.toPlainText().strip()
        )

        if not text:

            self.status.setText(
                "Enter a request first."
            )

            return

        self.clear_plan()

        self.result.clear()

        self.plan_requested.emit(text)

    def show_plan(self, plan):

        self.current_plan = plan

        self.plan_view.setPlainText(
            json.dumps(
                plan,
                indent=2,
                ensure_ascii=False
            )
        )

        if plan["tool"] == "no_action":

            self.result.setPlainText(
                plan["arguments"]["message"]
            )

            self.current_plan = None

            self.status.setText(
                "No executable action proposed."
            )

        else:

            self.status.setText(
                "Review the proposed action carefully."
            )

        self.update_buttons()

    def clear_plan(self):

        self.current_plan = None

        self.plan_view.clear()

        self.update_buttons()

    def reject_plan(self):

        self.clear_plan()

        self.add_log(
            "Action rejected. Nothing executed."
        )

        self.status.setText(
            "Action rejected."
        )

    def add_log(self, message):

        timestamp = datetime.now().strftime(
            "%H:%M:%S"
        )

        self.log.appendPlainText(
            f"[{timestamp}] {message}"
        )

    def set_busy(self, busy):

        self.busy = bool(busy)

        self.update_buttons()

    def update_buttons(self):

        ready = not self.busy

        has_plan = (
            self.current_plan is not None
        )

        self.plan_button.setEnabled(ready)

        self.stop_button.setEnabled(
            not ready
        )

        self.approve_button.setEnabled(
            ready and has_plan
        )

        self.reject_button.setEnabled(
            ready and has_plan
        )

        self.workspace_button.setEnabled(
            ready
        )

        self.request.setReadOnly(
            not ready
        )
