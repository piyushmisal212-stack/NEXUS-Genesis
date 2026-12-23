
from PySide6.QtCore import (
    Slot,
    QUrl
)

from PySide6.QtGui import QDesktopServices

from PySide6.QtWidgets import (
    QLabel,
    QPushButton,
    QMessageBox
)

from interface.explorer_window import (
    ExplorerWindow
)

from interface.components.vision import (
    VisionWidget
)

from interface.components.agent import (
    AgentWidget
)

from interface.task_worker import TaskWorker

from core.personality import build_system_prompt

from vision.engine import VisionEngine

from agent.engine import AgentEngine


class IntelligenceWindow(ExplorerWindow):

    def __init__(self):

        self.task_worker = None

        self.task_kind = None

        self.task_question = ""

        self.vision_answer = ""

        self.saved_navigation = {}

        super().__init__()

        # Access the original NVIDIA provider.
        #
        # Explorer expects ordinary string messages.
        # Vision requires multimodal content arrays.
        # Bypass Explorer only for dedicated visual
        # analysis and structured agent planning.

        original_provider = (
            self.explorer_provider.provider
        )

        self.vision_engine = VisionEngine(
            original_provider
        )

        self.agent_engine = AgentEngine(
            original_provider
        )

        self.setWindowTitle(
            "NEXUS | Project Genesis | Agent 0.7"
        )

        for label in self.findChildren(QLabel):

            if label.text() in (
                "MEMORY 0.3 | DEV",
                "VOICE 0.4 | DEV",
                "EXPLORER 0.5 | DEV"
            ):

                label.setText(
                    "AGENT 0.7 | DEV"
                )

        self.pages.currentChanged.connect(
            self.handle_vision_navigation
        )

    # ======================================
    # NAVIGATION
    # ======================================

    def create_sidebar(self):

        panel = super().create_sidebar()

        vision_button = self.nav_buttons["Vision"]

        vision_button.setEnabled(True)

        vision_button.setToolTip(
            "Image and camera intelligence"
        )

        vision_button.clicked.connect(
            self.show_vision
        )

        agent_button = QPushButton("Agent")

        agent_button.setCheckable(True)

        agent_button.setToolTip(
            "Controlled computer actions"
        )

        self.navigation.addButton(
            agent_button
        )

        self.nav_buttons["Agent"] = (
            agent_button
        )

        agent_button.clicked.connect(
            self.show_agent
        )

        sidebar_layout = panel.layout()

        robotics_index = sidebar_layout.indexOf(
            self.nav_buttons["Robotics"]
        )

        sidebar_layout.insertWidget(
            robotics_index,
            agent_button
        )

        return panel

    def create_workspace(self):

        panel = super().create_workspace()

        self.vision_page = VisionWidget()

        self.agent_page = AgentWidget()

        self.pages.addWidget(
            self.vision_page
        )

        self.pages.addWidget(
            self.agent_page
        )

        self.vision_page.analyse_requested.connect(
            self.start_vision_analysis
        )

        self.vision_page.stop_requested.connect(
            self.stop_intelligence_task
        )

        self.vision_page.speak_requested.connect(
            self.speak_vision_analysis
        )

        self.agent_page.plan_requested.connect(
            self.start_agent_plan
        )

        self.agent_page.execute_requested.connect(
            self.execute_agent_plan
        )

        self.agent_page.stop_requested.connect(
            self.stop_intelligence_task
        )

        self.agent_page.workspace_requested.connect(
            self.open_agent_workspace
        )

        return panel

    def show_vision(self):

        self.pages.setCurrentWidget(
            self.vision_page
        )

        self.nav_buttons["Vision"].setChecked(
            True
        )

    def show_agent(self):

        self.pages.setCurrentWidget(
            self.agent_page
        )

        self.nav_buttons["Agent"].setChecked(
            True
        )

    def handle_vision_navigation(self, *_):

        if self.pages.currentWidget() != self.vision_page:

            self.vision_page.stop_camera()

    # ======================================
    # SHARED RESOURCE MANAGEMENT
    # ======================================

    def intelligence_available(self):

        return (
            self.worker is None
            and self.audio_worker is None
            and self.task_worker is None
        )

    def lock_navigation(self):

        self.saved_navigation = {
            name: button.isEnabled()
            for name, button in
            self.nav_buttons.items()
        }

        for button in self.nav_buttons.values():

            button.setEnabled(False)

    def unlock_navigation(self):

        for name, enabled in (
            self.saved_navigation.items()
        ):

            self.nav_buttons[name].setEnabled(
                enabled
            )

        self.saved_navigation = {}

    # ======================================
    # VISION REQUESTS
    # ======================================

    @Slot(bytes, str)
    def start_vision_analysis(
        self,
        image,
        question
    ):

        if not self.intelligence_available():

            self.vision_page.status.setText(
                "Finish the current NEXUS task first."
            )

            return

        self.vision_page.response.clear()

        self.vision_answer = ""

        self.task_question = question

        system_prompt = build_system_prompt()

        self.start_intelligence_task(
            "vision",
            lambda: self.vision_engine.analyse(
                image,
                question,
                system_prompt
            )
        )

    # ======================================
    # AGENT REQUESTS
    # ======================================

    @Slot(str)
    def start_agent_plan(self, request):

        if not self.intelligence_available():

            self.agent_page.status.setText(
                "Finish the current NEXUS task first."
            )

            return

        self.agent_page.clear_plan()

        self.task_question = request

        self.agent_page.add_log(
            "Action planning started."
        )

        self.start_intelligence_task(
            "agent",
            lambda: self.agent_engine.plan(
                request
            )
        )

    # ======================================
    # SHARED TASK WORKER
    # ======================================

    def start_intelligence_task(
        self,
        kind,
        operation
    ):

        if not self.intelligence_available():
            return

        self.task_kind = kind

        self.lock_navigation()

        self.home_status.setText(
            "PROCESSING"
        )

        self.system_status.setText(
            "Interface: Processing"
        )

        self.connection_status.setText(
            "Vision: Analysing image"
            if kind == "vision"
            else "Agent: Planning action"
        )

        self.orb.set_state("thinking")

        self.status_orb.set_state("thinking")

        self.vision_page.set_busy(True)

        self.agent_page.set_busy(True)

        if kind == "vision":

            self.vision_page.status.setText(
                "Analysing image with Nemotron..."
            )

        else:

            self.agent_page.status.setText(
                "Generating proposed action..."
            )

        self.task_worker = TaskWorker(
            operation,
            self
        )

        self.task_worker.chunk_received.connect(
            self.handle_task_chunk
        )

        self.task_worker.finished.connect(
            self.finish_intelligence_task
        )

        self.task_worker.start()

    @Slot(str)
    def handle_task_chunk(self, chunk):

        if self.task_kind == "vision":

            self.vision_answer += chunk

            self.vision_page.response.setPlainText(
                self.vision_answer
            )

            bar = (
                self.vision_page.response
                .verticalScrollBar()
            )

            bar.setValue(
                bar.maximum()
            )

        elif self.task_kind == "agent":

            self.agent_page.plan_view.insertPlainText(
                chunk
            )

    @Slot()
    def finish_intelligence_task(self):

        worker = self.task_worker

        if worker is None:
            return

        kind = self.task_kind

        result = worker.result

        error = worker.error

        cancelled = worker.cancel_event.is_set()

        self.task_worker = None

        self.task_kind = None

        worker.deleteLater()

        self.unlock_navigation()

        self.vision_page.set_busy(False)

        self.agent_page.set_busy(False)

        self.system_status.setText(
            "Interface: Ready"
        )

        self.home_status.setText(
            "SYSTEM READY"
        )

        self.orb.set_state("ready")

        self.status_orb.set_state("ready")

        page = (
            self.vision_page
            if kind == "vision"
            else self.agent_page
        )

        if cancelled:

            page.status.setText(
                "Operation cancelled."
            )

            self.connection_status.setText(
                "Request stopped"
            )

            if kind == "agent":

                self.agent_page.clear_plan()

                self.agent_page.add_log(
                    "Action planning cancelled."
                )

            return

        if error:

            page.status.setText(
                f"Error: {error}"
            )

            self.connection_status.setText(
                "API: Request failed"
            )

            if kind == "agent":

                self.agent_page.clear_plan()

                self.agent_page.add_log(
                    "Action planning failed."
                )

            return

        if kind == "vision":

            self.vision_answer = result

            self.vision_page.response.setPlainText(
                result
            )

            self.vision_page.status.setText(
                "Visual analysis completed."
            )

            self.connection_status.setText(
                "Vision: Analysis successful"
            )

            self.save_visual_conversation(
                self.task_question,
                result
            )

        elif kind == "agent":

            try:

                plan = self.agent_engine.parse_plan(
                    result
                )

                self.agent_page.show_plan(
                    plan
                )

                self.agent_page.add_log(
                    "Action plan validated."
                )

                self.connection_status.setText(
                    "Agent: Plan ready"
                )

            except Exception as error:

                self.agent_page.clear_plan()

                self.agent_page.status.setText(
                    f"Invalid action plan: {error}"
                )

                self.agent_page.add_log(
                    "Plan rejected by local validation."
                )

                self.connection_status.setText(
                    "Agent: Invalid plan"
                )

    # ======================================
    # SAVE TEXTUAL VISUAL ANALYSIS
    # ======================================

    def save_visual_conversation(
        self,
        question,
        answer
    ):

        message = (
            "[Image analysis — image not stored]\n"
            + question
        )

        try:

            # Use the existing successful-turn
            # storage mechanism.

            self.assistant._save_completed_turn(
                {
                    "role": "user",
                    "content": message
                },
                answer
            )

            self.chat_page.add_card(
                "You",
                message
            )

            card = self.chat_page.add_card(
                "NEXUS",
                ""
            )

            card.display(
                answer,
                final=True,
                allow_visuals=False
            )

            chat_id = (
                self.assistant.get_conversation_id()
            )

            conversation = (
                self.assistant.memory.database
                .get_conversation(chat_id)
            )

            if conversation:

                self.chat_page.set_title(
                    conversation["title"]
                )

            self.refresh_memory_status()

        except Exception as error:

            self.vision_page.status.setText(
                "Analysis completed, but saving failed: "
                + str(error)
            )

    # ======================================
    # READ VISUAL RESPONSE ALOUD
    # ======================================

    @Slot(str)
    def speak_vision_analysis(self, text):

        if not self.intelligence_available():

            self.vision_page.status.setText(
                "Finish the current task first."
            )

            return

        # Reuse the existing Voice page.
        # Stop controls remain available.

        self.show_voice()

        self.voice_page.response.setPlainText(
            text
        )

        self.start_audio(
            "speak",
            text=text,
            resume=False
        )

    # ======================================
    # EXECUTE APPROVED AGENT ACTION
    # ======================================

    def execute_agent_plan(self):

        if not self.intelligence_available():

            self.agent_page.status.setText(
                "Finish the current task first."
            )

            return

        plan = self.agent_page.current_plan

        if plan is None:
            return

        confirmation = QMessageBox.question(
            self,
            "Approve NEXUS action",
            "Execute the displayed action?\n\n"
            f"Tool: {plan['tool']}\n\n"
            "Review the complete arguments in "
            "the action plan before approving.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if confirmation != QMessageBox.StandardButton.Yes:

            self.agent_page.add_log(
                "Execution approval declined."
            )

            return

        # Consume the plan once, preventing
        # accidental repeated execution.

        self.agent_page.current_plan = None

        self.agent_page.set_busy(True)

        try:

            result = self.agent_engine.execute(
                plan,
                approved=True
            )

            self.agent_page.result.setPlainText(
                result
            )

            self.agent_page.add_log(
                f"Executed: {plan['tool']}"
            )

            self.agent_page.status.setText(
                "Action completed."
            )

        except Exception as error:

            self.agent_page.result.setPlainText(
                f"{type(error).__name__}: {error}"
            )

            self.agent_page.add_log(
                f"Execution failed: {plan['tool']}"
            )

            self.agent_page.status.setText(
                "Action could not be completed."
            )

        finally:

            self.agent_page.set_busy(False)

    # ======================================
    # OPEN LOCAL WORKSPACE
    # ======================================

    def open_agent_workspace(self):

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                str(self.agent_engine.workspace)
            )
        )

    # ======================================
    # CANCELLATION
    # ======================================

    def stop_intelligence_task(self):

        if self.task_worker is not None:

            self.task_worker.request_stop()

            if self.task_kind == "vision":

                self.vision_page.status.setText(
                    "Stopping analysis..."
                )

            elif self.task_kind == "agent":

                self.agent_page.status.setText(
                    "Stopping action planning..."
                )

    # ======================================
    # SAFE SHUTDOWN
    # ======================================

    def closeEvent(self, event):

        if self.task_worker is not None:

            self.stop_intelligence_task()

            event.ignore()

            QMessageBox.information(
                self,
                "NEXUS Intelligence",
                "Cancellation requested. Close the "
                "window again once processing stops."
            )

            return

        self.vision_page.stop_camera()

        super().closeEvent(event)
