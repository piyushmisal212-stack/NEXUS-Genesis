
from PySide6.QtCore import Qt, Slot

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QLineEdit,
    QProgressBar,
    QHBoxLayout,
    QVBoxLayout,
    QStackedWidget,
    QButtonGroup,
    QMessageBox
)


# ==========================================
# INTERFACE COMPONENTS
# ==========================================

from interface.components.orb import NexusOrb

from interface.components.chat import ChatWidget

from interface.components.settings import SettingsWidget

from interface.components.memory import MemoryWidget

from interface.worker import ChatWorker


# ==========================================
# CORE INTELLIGENCE
# ==========================================

from core.personality import (
    PERSONALITY,
    save_personality
)

from core.assistant import NexusAssistant

from providers.nvidia import NVIDIAProvider

from memory.manager import MemoryManager


# ==========================================
# CONFIGURATION
# ==========================================

from config import (
    NVIDIA_MODEL,
    validate_config
)


class NexusWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "NEXUS | Project Genesis"
        )

        self.resize(1200, 760)

        self.setMinimumSize(960, 600)

        self.worker = None

        # ----------------------------------
        # INITIALISE INTELLIGENCE
        # ----------------------------------

        validate_config()

        self.provider = NVIDIAProvider()

        self.assistant = NexusAssistant(

            self.provider,

            memory=MemoryManager()

        )

        # ----------------------------------
        # MAIN APPLICATION CONTAINER
        # ----------------------------------

        central = QWidget()

        central.setObjectName("root")

        self.setCentralWidget(central)

        layout = QHBoxLayout(central)

        layout.setContentsMargins(
            12, 12, 12, 12
        )

        layout.setSpacing(12)

        layout.addWidget(
            self.create_sidebar()
        )

        layout.addWidget(
            self.create_workspace(), 1
        )

        layout.addWidget(
            self.create_system_panel()
        )


    # ======================================
    # NAVIGATION SIDEBAR
    # ======================================

    def create_sidebar(self):

        panel = QFrame()

        panel.setObjectName("sidebar")

        panel.setFixedWidth(175)

        layout = QVBoxLayout(panel)

        layout.setContentsMargins(
            14, 22, 14, 18
        )

        brand = QLabel("NEXUS")

        brand.setObjectName("brand")

        layout.addWidget(brand)

        subtitle = QLabel(
            "PROJECT GENESIS"
        )

        subtitle.setObjectName("muted")

        layout.addWidget(subtitle)

        layout.addSpacing(30)

        self.navigation = QButtonGroup(self)

        self.navigation.setExclusive(True)

        self.nav_buttons = {}

        sections = (

            "Home",

            "Chat",

            "Voice",

            "Vision",

            "Memory",

            "Research",

            "Robotics",

            "Settings"

        )

        for name in sections:

            button = QPushButton(name)

            button.setCheckable(True)

            self.navigation.addButton(button)

            self.nav_buttons[name] = button

            handler = {

                "Home": self.show_home,

                "Chat": self.show_chat,

                "Memory": self.show_memory,

                "Settings": self.show_settings

            }.get(name)

            if handler:

                button.clicked.connect(handler)

            else:

                button.setEnabled(False)

                button.setToolTip(
                    "Planned feature"
                )

            layout.addWidget(button)

        self.nav_buttons["Home"].setChecked(
            True
        )

        layout.addStretch()

        version = QLabel(
            "MEMORY 0.3 | DEV"
        )

        version.setObjectName("muted")

        layout.addWidget(version)

        return panel


    # ======================================
    # CENTRAL WORKSPACE
    # ======================================

    def create_workspace(self):

        panel = QFrame()

        panel.setObjectName("workspace")

        layout = QVBoxLayout(panel)

        layout.setContentsMargins(
            0, 0, 0, 0
        )

        self.pages = QStackedWidget()

        # ----------------------------------
        # CREATE APPLICATION PAGES
        # ----------------------------------

        self.home_page = self.create_home_page()

        self.chat_page = ChatWidget()

        self.settings_page = SettingsWidget()

        self.memory_page = MemoryWidget(

            self.assistant.memory.database

        )

        # ----------------------------------
        # CHAT SIGNALS
        # ----------------------------------

        self.chat_page.message_sent.connect(
            self.start_response
        )

        self.chat_page.clear_requested.connect(
            self.clear_conversation
        )

        self.chat_page.stop_requested.connect(
            self.stop_response
        )

        # ----------------------------------
        # SETTINGS SIGNALS
        # ----------------------------------

        self.settings_page.settings_applied.connect(
            self.apply_personality
        )

        # ----------------------------------
        # MEMORY SIGNALS
        # ----------------------------------

        self.memory_page.open_requested.connect(
            self.open_saved_conversation
        )

        self.memory_page.rename_requested.connect(
            self.rename_saved_conversation
        )

        self.memory_page.delete_requested.connect(
            self.delete_saved_conversation
        )

        # ----------------------------------
        # REGISTER PAGES
        # ----------------------------------

        for page in (

            self.home_page,

            self.chat_page,

            self.settings_page,

            self.memory_page

        ):

            self.pages.addWidget(page)

        layout.addWidget(self.pages)

        return panel


    # ======================================
    # HOME PAGE
    # ======================================

    def create_home_page(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            25, 22, 25, 22
        )

        heading = QLabel(
            "INTELLIGENCE CORE"
        )

        heading.setObjectName("accent")

        heading.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(heading)

        layout.addStretch()

        # Main intelligence orb
        self.orb = NexusOrb()

        self.orb.setFixedSize(260, 260)

        layout.addWidget(

            self.orb,

            alignment=Qt.AlignmentFlag.AlignCenter

        )

        # System state
        self.home_status = QLabel(
            "SYSTEM READY"
        )

        self.home_status.setObjectName(
            "accent"
        )

        self.home_status.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(self.home_status)

        # Welcome message
        welcome = QLabel(
            "Welcome back, Piyush."
        )

        welcome.setObjectName("heading")

        welcome.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(welcome)

        description = QLabel(
            "What shall we build today?"
        )

        description.setObjectName("muted")

        description.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(description)

        layout.addStretch()

        # Home composer
        row = QHBoxLayout()

        self.home_input = QLineEdit()

        self.home_input.setPlaceholderText(
            "Ask NEXUS anything..."
        )

        self.home_send = QPushButton(
            "Send"
        )

        self.home_send.setObjectName(
            "sendButton"
        )

        self.home_input.returnPressed.connect(
            self.send_from_home
        )

        self.home_send.clicked.connect(
            self.send_from_home
        )

        row.addWidget(
            self.home_input, 1
        )

        row.addWidget(
            self.home_send
        )

        layout.addLayout(row)

        return page


    # ======================================
    # SYSTEM STATUS PANEL
    # ======================================

    def create_system_panel(self):

        panel = QFrame()

        panel.setObjectName("systemPanel")

        panel.setFixedWidth(205)

        layout = QVBoxLayout(panel)

        layout.setContentsMargins(
            14, 18, 14, 18
        )

        heading = QLabel(
            "SYSTEM STATUS"
        )

        heading.setObjectName("accent")

        layout.addWidget(heading)

        # Secondary reactive orb
        self.status_orb = NexusOrb()

        self.status_orb.setFixedSize(
            108, 108
        )

        layout.addWidget(

            self.status_orb,

            alignment=Qt.AlignmentFlag.AlignCenter

        )

        self.system_status = QLabel(
            "Interface: Ready"
        )

        layout.addWidget(
            self.system_status
        )

        self.connection_status = QLabel(
            "API: Ready to connect"
        )

        self.connection_status.setWordWrap(
            True
        )

        self.connection_status.setObjectName(
            "muted"
        )

        layout.addWidget(
            self.connection_status
        )

        layout.addSpacing(12)

        # ----------------------------------
        # AI MODEL INFORMATION
        # ----------------------------------

        layout.addWidget(
            QLabel("NVIDIA")
        )

        model = QLabel(NVIDIA_MODEL)

        model.setWordWrap(True)

        model.setObjectName("accent")

        layout.addWidget(model)

        layout.addSpacing(12)

        # ----------------------------------
        # PERSONALITY VALUES
        # ----------------------------------

        label = QLabel("PERSONALITY")

        label.setObjectName("accent")

        layout.addWidget(label)

        self.personality_bars = {}

        self.personality_labels = {}

        for trait, value in PERSONALITY.items():

            label = QLabel(

                f"{trait.replace('_', ' ').title()} "

                f"{value}%"

            )

            label.setObjectName("muted")

            bar = QProgressBar()

            bar.setRange(0, 100)

            bar.setValue(value)

            bar.setTextVisible(False)

            self.personality_labels[trait] = label

            self.personality_bars[trait] = bar

            layout.addWidget(label)

            layout.addWidget(bar)

        layout.addSpacing(14)

        # ----------------------------------
        # MEMORY SYSTEM STATUS
        # ----------------------------------

        memory_heading = QLabel(
            "MEMORY SYSTEM"
        )

        memory_heading.setObjectName(
            "accent"
        )

        layout.addWidget(
            memory_heading
        )

        self.memory_status = QLabel(
            "Local database active"
        )

        self.memory_status.setStyleSheet(
            "color: #4ade80; font-size: 11px;"
        )

        self.memory_status.setWordWrap(
            True
        )

        layout.addWidget(
            self.memory_status
        )

        self.memory_stats = QLabel()

        self.memory_stats.setObjectName(
            "muted"
        )

        self.memory_stats.setWordWrap(
            True
        )

        layout.addWidget(
            self.memory_stats
        )

        self.refresh_memory_status()

        layout.addStretch()

        return panel


    # ======================================
    # MEMORY STATUS REFRESH
    # ======================================

    def refresh_memory_status(self):

        try:

            stats = (

                self.assistant.memory.database

                .get_stats()

            )

            self.memory_status.setText(
                "Local database active"
            )

            self.memory_status.setStyleSheet(
                "color: #4ade80; font-size: 11px;"
            )

            self.memory_stats.setText(

                f"Conversations: "
                f"{stats['conversations']}\n"

                f"Messages: "
                f"{stats['messages']}\n"

                f"Memories: "
                f"{stats['memories']}"

            )

        except Exception:

            self.memory_status.setText(
                "Memory database unavailable"
            )

            self.memory_status.setStyleSheet(
                "color: #f87171; font-size: 11px;"
            )

            self.memory_stats.setText(
                "Unable to retrieve statistics."
            )


    # ======================================
    # PAGE NAVIGATION
    # ======================================

    def show_home(self):

        self.pages.setCurrentWidget(
            self.home_page
        )

        self.nav_buttons["Home"].setChecked(
            True
        )

    def show_chat(self):

        self.pages.setCurrentWidget(
            self.chat_page
        )

        self.nav_buttons["Chat"].setChecked(
            True
        )

        self.chat_page.input_field.setFocus()

    def show_settings(self):

        self.pages.setCurrentWidget(
            self.settings_page
        )

        self.nav_buttons["Settings"].setChecked(
            True
        )

    def show_memory(self):

        self.memory_page.set_busy(
            self.worker is not None
        )

        self.memory_page.refresh()

        self.refresh_memory_status()

        self.pages.setCurrentWidget(
            self.memory_page
        )

        self.nav_buttons["Memory"].setChecked(
            True
        )


    # ======================================
    # HOME MESSAGE HANDLING
    # ======================================

    def send_from_home(self):

        text = self.home_input.text().strip()

        if not text or self.worker is not None:

            return

        self.home_input.clear()

        self.show_chat()

        self.chat_page.input_field.setText(
            text
        )

        self.chat_page.send_message()


    # ======================================
    # INTELLIGENCE INTEGRATION
    # ======================================

    @Slot(str)
    def start_response(self, message):

        if self.worker is not None:

            return

        self.system_status.setText(
            "Interface: Generating"
        )

        # Memory commands do not require
        # a new NVIDIA request.

        local_memory_request = (

            self.assistant.memory
            .extract_explicit_memory(message)

            is not None

        )

        if local_memory_request:

            self.connection_status.setText(
                "Memory: Saving locally"
            )

        else:

            self.connection_status.setText(
                "API: Request in progress"
            )

        self.home_status.setText(
            "PROCESSING"
        )

        # Activate processing animation
        for orb in (

            self.orb,

            self.status_orb

        ):

            orb.set_state("thinking")

        # Disable conflicting actions
        self.home_input.setEnabled(False)

        self.home_send.setEnabled(False)

        self.settings_page.save_button.setEnabled(
            False
        )

        self.memory_page.set_busy(True)

        # Start background worker
        self.worker = ChatWorker(

            self.assistant,

            message,

            self

        )

        self.worker.local_memory_request = (
            local_memory_request
        )

        self.worker.chunk_received.connect(
            self.chat_page.append_response
        )

        self.worker.response_completed.connect(
            self.response_finished
        )

        self.worker.error_occurred.connect(
            self.response_error
        )

        self.worker.response_cancelled.connect(
            self.response_cancelled
        )

        self.worker.finished.connect(
            self.cleanup_worker
        )

        self.worker.start()


    # ======================================
    # STOP GENERATION
    # ======================================

    def stop_response(self):

        if self.worker is not None:

            self.worker.request_stop()

            self.chat_page.stop_button.setEnabled(
                False
            )

            self.chat_page.status_label.setText(

                "Stopping when the stream responds..."

            )


    # ======================================
    # RESPONSE COMPLETION
    # ======================================

    @Slot(str)
    def response_finished(self, response):

        self.chat_page.complete_response(
            response
        )

        local_request = getattr(

            self.worker,

            "local_memory_request",

            False

        )

        if local_request:

            self.connection_status.setText(
                "Memory: Saved successfully"
            )

        else:

            self.connection_status.setText(
                "API: Last request successful"
            )

        # Display the active conversation title
        # after successful database storage.

        try:

            chat_id = (
                self.assistant.get_conversation_id()
            )

            if chat_id:

                conversation = (

                    self.assistant.memory.database

                    .get_conversation(chat_id)

                )

                if conversation:

                    self.chat_page.set_title(
                        conversation["title"]
                    )

        except Exception as error:

            print(
                "[NEXUS] Unable to load "
                f"conversation title: {error}"
            )

        self.refresh_memory_status()


    # ======================================
    # ERROR HANDLING
    # ======================================

    @Slot(str)
    def response_error(self, error):

        self.chat_page.show_error(error)

        local_request = getattr(

            self.worker,

            "local_memory_request",

            False

        )

        self.connection_status.setText(

            "Memory: Request failed"

            if local_request

            else "API: Request failed"

        )


    # ======================================
    # CANCELLED RESPONSE
    # ======================================

    @Slot()
    def response_cancelled(self):

        self.chat_page.show_error(

            "[Generation stopped.]"

        )

        self.connection_status.setText(
            "Request stopped"
        )


    # ======================================
    # WORKER CLEANUP
    # ======================================

    @Slot()
    def cleanup_worker(self):

        worker = self.worker

        self.worker = None

        if worker is not None:

            worker.deleteLater()

        self.system_status.setText(
            "Interface: Ready"
        )

        self.home_status.setText(
            "SYSTEM READY"
        )

        # Restore standby animation
        for orb in (

            self.orb,

            self.status_orb

        ):

            orb.set_state("ready")

        # Restore controls
        self.home_input.setEnabled(True)

        self.home_send.setEnabled(True)

        self.settings_page.save_button.setEnabled(
            True
        )

        self.chat_page.set_busy(False)

        self.memory_page.set_busy(False)

        self.refresh_memory_status()

        if (

            self.pages.currentWidget()

            == self.memory_page

        ):

            self.memory_page.refresh()


    # ======================================
    # START NEW CONVERSATION
    # ======================================

    def clear_conversation(self):

        if self.worker is not None:

            return

        # Clears active working memory only.
        # Existing database chats are preserved.

        self.assistant.clear_history()

        self.chat_page.clear_chat()

        self.chat_page.set_title(
            "CONVERSATION"
        )

        self.refresh_memory_status()


    # ======================================
    # OPEN SAVED CONVERSATION
    # ======================================

    @Slot(str)
    def open_saved_conversation(
        self,
        conversation_id
    ):

        if self.worker is not None:

            self.memory_page.show_status(
                "Finish the current response first."
            )

            return

        try:

            database = (
                self.assistant.memory.database
            )

            conversation = (
                database.get_conversation(
                    conversation_id
                )
            )

            if conversation is None:

                self.memory_page.refresh()

                self.memory_page.show_status(
                    "Conversation not found."
                )

                return

            # Restore the assistant's working
            # memory from permanent storage.

            messages = (

                self.assistant.open_conversation(
                    conversation_id
                )

            )

            # Restore messages and diagrams
            # into the graphical chat interface.

            self.chat_page.load_conversation(

                messages,

                title=conversation["title"]

            )

            self.show_chat()

            self.connection_status.setText(
                "Memory: Conversation restored"
            )

        except Exception as error:

            self.memory_page.show_status(
                f"Unable to open conversation: {error}"
            )

            print(
                "[NEXUS MEMORY ERROR]",
                error
            )


    # ======================================
    # RENAME SAVED CONVERSATION
    # ======================================

    @Slot(str, str)
    def rename_saved_conversation(
        self,
        conversation_id,
        title
    ):

        if self.worker is not None:

            return

        try:

            database = (
                self.assistant.memory.database
            )

            updated = (
                database.rename_conversation(

                    conversation_id,

                    title

                )
            )

            if updated:

                active_id = (
                    self.assistant.get_conversation_id()
                )

                if active_id == conversation_id:

                    conversation = (
                        database.get_conversation(
                            conversation_id
                        )
                    )

                    if conversation:

                        self.chat_page.set_title(
                            conversation["title"]
                        )

            self.memory_page.refresh()

            self.memory_page.show_status(

                "Conversation renamed successfully."

                if updated

                else "Conversation not found."

            )

        except Exception as error:

            self.memory_page.show_status(
                f"Unable to rename conversation: {error}"
            )


    # ======================================
    # DELETE SAVED CONVERSATION
    # ======================================

    @Slot(str)
    def delete_saved_conversation(
        self,
        conversation_id
    ):

        if self.worker is not None:

            return

        try:

            database = (
                self.assistant.memory.database
            )

            deleted = (
                database.delete_conversation(
                    conversation_id
                )
            )

            if deleted:

                active_id = (
                    self.assistant.get_conversation_id()
                )

                # If the deleted conversation
                # is currently active, clear it
                # from both working memory and UI.

                if active_id == conversation_id:

                    self.assistant.clear_history()

                    self.chat_page.clear_chat()

            self.memory_page.refresh()

            self.refresh_memory_status()

            self.memory_page.show_status(

                "Conversation deleted successfully."

                if deleted

                else "Conversation not found."

            )

        except Exception as error:

            self.memory_page.show_status(
                f"Unable to delete conversation: {error}"
            )


    # ======================================
    # PERSONALITY CONTROL CENTRE
    # ======================================

    @Slot(dict)
    def apply_personality(self, values):

        if self.worker is not None:

            self.settings_page.show_status(

                "Finish the current response first."

            )

            return

        try:

            updated = save_personality(values)

        except OSError:

            self.settings_page.show_status(

                "Unable to save settings. "

                "Check folder permissions."

            )

            return

        # Refresh personality indicators
        for trait, value in PERSONALITY.items():

            self.personality_bars[trait].setValue(
                value
            )

            self.personality_labels[trait].setText(

                f"{trait.replace('_', ' ').title()} "

                f"{value}%"

            )

        self.settings_page.sync_values(
            updated
        )

        self.settings_page.show_status(

            "Settings saved successfully."

        )


    # ======================================
    # SAFE APPLICATION SHUTDOWN
    # ======================================

    def closeEvent(self, event):

        if self.worker is not None:

            event.ignore()

            QMessageBox.information(

                self,

                "NEXUS is processing",

                "Use Stop or allow the current "

                "response to finish before closing."

            )

        else:

            event.accept()
