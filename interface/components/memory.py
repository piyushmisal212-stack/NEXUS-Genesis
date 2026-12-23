
from PySide6.QtCore import Qt, Signal

from PySide6.QtWidgets import (
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QHBoxLayout,
    QVBoxLayout,
    QInputDialog,
    QMessageBox,
    QTabWidget,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QPlainTextEdit,
    QSpinBox
)

from memory.manager import MemoryManager


LIST_STYLE = """
    QListWidget {
        background: #101923;
        border: 1px solid #263747;
        border-radius: 8px;
        padding: 6px;
        color: #dce7ef;
    }

    QListWidget::item {
        background: #142131;
        border: 1px solid #263747;
        border-radius: 6px;
        padding: 12px;
        margin: 2px;
    }

    QListWidget::item:selected {
        background: #193849;
        border: 1px solid #22d3ee;
        color: #e2f8ff;
    }

    QListWidget::item:hover {
        background: #1b3040;
    }
"""


DELETE_STYLE = """
    QPushButton {
        color: #f87171;
        border: 1px solid #663333;
        border-radius: 6px;
        padding: 8px;
    }

    QPushButton:hover {
        background: #482020;
    }

    QPushButton:disabled {
        color: #56606c;
        border-color: #263747;
    }
"""


# ==========================================
# PERSONAL MEMORY EDITOR
# ==========================================

class MemoryEditor(QDialog):

    def __init__(
        self,
        memory=None,
        parent=None
    ):

        super().__init__(parent)

        memory = memory or {}

        self.setWindowTitle(

            "Edit personal memory"

            if memory

            else "Add personal memory"

        )

        self.resize(470, 300)

        layout = QVBoxLayout(self)

        heading = QLabel(
            "PERSONAL MEMORY"
        )

        heading.setObjectName("accent")

        layout.addWidget(heading)

        form = QFormLayout()

        self.category_field = QLineEdit(

            memory.get(
                "category",
                "general"
            )

        )

        self.content_field = QPlainTextEdit()

        self.content_field.setPlainText(

            memory.get(
                "content",
                ""
            )

        )

        self.content_field.setPlaceholderText(
            "Enter information NEXUS should remember..."
        )

        self.content_field.setMinimumHeight(100)

        self.importance_field = QSpinBox()

        self.importance_field.setRange(
            1, 10
        )

        self.importance_field.setValue(

            memory.get(
                "importance",
                5
            )

        )

        form.addRow(

            "Category:",

            self.category_field

        )

        form.addRow(

            "Memory:",

            self.content_field

        )

        form.addRow(

            "Importance:",

            self.importance_field

        )

        layout.addLayout(form)

        note = QLabel(

            "Saved memories may be included in "
            "future AI requests. Do not store "
            "passwords or private credentials."

        )

        note.setWordWrap(True)

        note.setObjectName("muted")

        layout.addWidget(note)

        buttons = QDialogButtonBox(

            QDialogButtonBox.StandardButton.Save

            | QDialogButtonBox.StandardButton.Cancel

        )

        buttons.accepted.connect(
            self.validate_and_accept
        )

        buttons.rejected.connect(
            self.reject
        )

        layout.addWidget(buttons)


    def validate_and_accept(self):

        content = (
            self.content_field
            .toPlainText()
            .strip()
        )

        if not content:

            QMessageBox.warning(

                self,

                "Empty memory",

                "Please enter something to remember."

            )

            return

        if len(content) > 1000:

            QMessageBox.warning(

                self,

                "Memory too long",

                "Please keep individual memories "
                "within 1000 characters."

            )

            return

        self.accept()


    def get_values(self):

        return {

            "category": (

                self.category_field.text().strip()

                or "general"

            ),

            "content": (

                self.content_field
                .toPlainText()
                .strip()

            ),

            "importance": (
                self.importance_field.value()
            )

        }


# ==========================================
# MEMORY CENTRE
# ==========================================

class MemoryWidget(QWidget):

    open_requested = Signal(str)

    rename_requested = Signal(str, str)

    delete_requested = Signal(str)


    def __init__(
        self,
        database,
        parent=None
    ):

        super().__init__(parent)

        self.database = database

        self.manager = MemoryManager(
            database
        )

        self.busy = False

        self.create_interface()

        self.refresh()


    # ======================================
    # MAIN INTERFACE
    # ======================================

    def create_interface(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            24, 20, 24, 20
        )

        layout.setSpacing(14)

        heading = QLabel(
            "MEMORY CENTRE"
        )

        heading.setObjectName("accent")

        layout.addWidget(heading)

        subtitle = QLabel(

            "Manage your conversations, personal "
            "memories and privacy preferences."

        )

        subtitle.setObjectName("muted")

        subtitle.setWordWrap(True)

        layout.addWidget(subtitle)

        # ----------------------------------
        # MEMORY STATISTICS
        # ----------------------------------

        stats_layout = QHBoxLayout()

        stats_layout.setSpacing(10)

        (
            chat_card,
            self.chat_count
        ) = self.create_stat_card(
            "CONVERSATIONS"
        )

        (
            message_card,
            self.message_count
        ) = self.create_stat_card(
            "MESSAGES"
        )

        (
            memory_card,
            self.memory_count
        ) = self.create_stat_card(
            "MEMORIES"
        )

        stats_layout.addWidget(
            chat_card, 1
        )

        stats_layout.addWidget(
            message_card, 1
        )

        stats_layout.addWidget(
            memory_card, 1
        )

        layout.addLayout(stats_layout)

        # ----------------------------------
        # MEMORY TABS
        # ----------------------------------

        self.tabs = QTabWidget()

        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #263747;
                border-radius: 7px;
                background: #0d1521;
            }

            QTabBar::tab {
                background: #142131;
                color: #94a3b8;
                border: 1px solid #263747;
                padding: 10px 15px;
            }

            QTabBar::tab:selected {
                color: #22d3ee;
                background: #193849;
            }
        """)

        self.chat_tab = (
            self.create_conversation_tab()
        )

        self.personal_tab = (
            self.create_personal_tab()
        )

        self.privacy_tab = (
            self.create_privacy_tab()
        )

        self.tabs.addTab(

            self.chat_tab,

            "Conversations"

        )

        self.tabs.addTab(

            self.personal_tab,

            "Personal Memories"

        )

        self.tabs.addTab(

            self.privacy_tab,

            "Privacy"

        )

        layout.addWidget(self.tabs, 1)

        # ----------------------------------
        # FOOTER
        # ----------------------------------

        footer = QHBoxLayout()

        self.status_label = QLabel(
            "Local memory ready."
        )

        self.status_label.setObjectName(
            "muted"
        )

        self.status_label.setWordWrap(True)

        self.status_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        footer.addWidget(
            self.status_label, 1
        )

        self.refresh_button = QPushButton(
            "Refresh"
        )

        self.refresh_button.clicked.connect(
            self.refresh
        )

        footer.addWidget(
            self.refresh_button
        )

        layout.addLayout(footer)

        storage = QLabel(
            "Storage: Local SQLite database"
        )

        storage.setStyleSheet(
            "color: #4ade80; font-size: 11px;"
        )

        layout.addWidget(storage)

        self.update_buttons()


    # ======================================
    # CONVERSATION TAB
    # ======================================

    def create_conversation_tab(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            12, 12, 12, 12
        )

        heading = QLabel(
            "SAVED CONVERSATIONS"
        )

        heading.setObjectName("accent")

        layout.addWidget(heading)

        self.search_field = QLineEdit()

        self.search_field.setPlaceholderText(
            "Search titles and messages..."
        )

        self.search_field.setClearButtonEnabled(
            True
        )

        self.search_field.textChanged.connect(
            self.refresh_conversations
        )

        layout.addWidget(
            self.search_field
        )

        self.conversation_list = QListWidget()

        self.conversation_list.setSpacing(5)

        self.conversation_list.setWordWrap(True)

        self.conversation_list.setStyleSheet(
            LIST_STYLE
        )

        self.conversation_list.itemSelectionChanged.connect(
            self.update_buttons
        )

        self.conversation_list.itemDoubleClicked.connect(
            self.open_selected
        )

        layout.addWidget(

            self.conversation_list,

            1

        )

        controls = QHBoxLayout()

        self.open_button = QPushButton(
            "Open Chat"
        )

        self.open_button.setObjectName(
            "sendButton"
        )

        self.rename_button = QPushButton(
            "Rename"
        )

        self.delete_button = QPushButton(
            "Delete"
        )

        self.delete_button.setStyleSheet(
            DELETE_STYLE
        )

        self.open_button.clicked.connect(
            self.open_selected
        )

        self.rename_button.clicked.connect(
            self.rename_selected
        )

        self.delete_button.clicked.connect(
            self.delete_selected
        )

        controls.addWidget(
            self.open_button, 1
        )

        controls.addWidget(
            self.rename_button, 1
        )

        controls.addWidget(
            self.delete_button, 1
        )

        layout.addLayout(controls)

        return page


    # ======================================
    # PERSONAL MEMORY TAB
    # ======================================

    def create_personal_tab(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            12, 12, 12, 12
        )

        heading = QLabel(
            "WHAT NEXUS REMEMBERS ABOUT YOU"
        )

        heading.setObjectName("accent")

        heading.setWordWrap(True)

        layout.addWidget(heading)

        self.memory_search = QLineEdit()

        self.memory_search.setPlaceholderText(
            "Search personal memories..."
        )

        self.memory_search.setClearButtonEnabled(
            True
        )

        self.memory_search.textChanged.connect(
            self.refresh_personal_memories
        )

        layout.addWidget(
            self.memory_search
        )

        self.personal_list = QListWidget()

        self.personal_list.setSpacing(5)

        self.personal_list.setWordWrap(True)

        self.personal_list.setStyleSheet(
            LIST_STYLE
        )

        self.personal_list.itemSelectionChanged.connect(
            self.update_buttons
        )

        self.personal_list.itemDoubleClicked.connect(
            self.edit_personal_memory
        )

        layout.addWidget(
            self.personal_list, 1
        )

        controls = QHBoxLayout()

        self.add_memory_button = QPushButton(
            "Add Memory"
        )

        self.add_memory_button.setObjectName(
            "sendButton"
        )

        self.edit_memory_button = QPushButton(
            "Edit"
        )

        self.forget_memory_button = QPushButton(
            "Forget"
        )

        self.forget_memory_button.setStyleSheet(
            DELETE_STYLE
        )

        self.add_memory_button.clicked.connect(
            self.add_personal_memory
        )

        self.edit_memory_button.clicked.connect(
            self.edit_personal_memory
        )

        self.forget_memory_button.clicked.connect(
            self.delete_personal_memory
        )

        controls.addWidget(
            self.add_memory_button, 1
        )

        controls.addWidget(
            self.edit_memory_button, 1
        )

        controls.addWidget(
            self.forget_memory_button, 1
        )

        layout.addLayout(controls)

        note = QLabel(

            "Review automatically saved facts "
            "and correct anything inaccurate."

        )

        note.setWordWrap(True)

        note.setObjectName("muted")

        layout.addWidget(note)

        return page


    # ======================================
    # PRIVACY TAB
    # ======================================

    def create_privacy_tab(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            16, 16, 16, 16
        )

        layout.setSpacing(15)

        heading = QLabel(
            "MEMORY AND PRIVACY"
        )

        heading.setObjectName("accent")

        layout.addWidget(heading)

        self.auto_memory_checkbox = QCheckBox(
            "Automatic personal memory"
        )

        self.auto_memory_checkbox.toggled.connect(

            lambda enabled: self.change_setting(

                "automatic_memory",

                enabled

            )

        )

        layout.addWidget(
            self.auto_memory_checkbox
        )

        description = QLabel(

            "Automatically recognise common "
            "personal facts such as your name, "
            "education, career and preferences."

        )

        description.setWordWrap(True)

        description.setObjectName("muted")

        layout.addWidget(description)

        self.cross_chat_checkbox = QCheckBox(
            "Cross-conversation recall"
        )

        self.cross_chat_checkbox.toggled.connect(

            lambda enabled: self.change_setting(

                "cross_chat_recall",

                enabled

            )

        )

        layout.addWidget(
            self.cross_chat_checkbox
        )

        recall_description = QLabel(

            "Retrieve relevant messages from "
            "previous conversations when you "
            "ask about past discussions."

        )

        recall_description.setWordWrap(True)

        recall_description.setObjectName("muted")

        layout.addWidget(
            recall_description
        )

        layout.addSpacing(12)

        privacy_heading = QLabel(
            "HOW YOUR DATA IS USED"
        )

        privacy_heading.setObjectName("accent")

        layout.addWidget(
            privacy_heading
        )

        privacy_text = QLabel(

            "Your conversations and personal "
            "memories are stored locally in "
            "data/nexus.db.\n\n"

            "Relevant memory information and "
            "conversation history may be sent "
            "to NVIDIA when answering questions.\n\n"

            "The local database is not encrypted.\n\n"

            "Turning off automatic memory does "
            "not delete existing memories or "
            "stop ordinary conversation saving.\n\n"

            "Forgetting a memory does not erase "
            "the same information from old chats."

        )

        privacy_text.setWordWrap(True)

        privacy_text.setObjectName("muted")

        layout.addWidget(
            privacy_text
        )

        layout.addStretch()

        return page


    # ======================================
    # STATISTICS CARDS
    # ======================================

    def create_stat_card(self, title):

        card = QFrame()

        card.setStyleSheet("""
            QFrame {
                background: #142131;
                border: 1px solid #263747;
                border-radius: 8px;
            }

            QLabel {
                border: none;
                background: transparent;
            }
        """)

        layout = QVBoxLayout(card)

        layout.setContentsMargins(
            12, 12, 12, 12
        )

        heading = QLabel(title)

        heading.setStyleSheet(
            "color: #94a3b8; font-size: 10px;"
        )

        value = QLabel("0")

        value.setStyleSheet("""

            color: #22d3ee;

            font-size: 25px;

            font-weight: bold;

        """)

        layout.addWidget(heading)

        layout.addWidget(value)

        return card, value


    # ======================================
    # REFRESH ALL MEMORY DATA
    # ======================================

    def refresh(self, *_):

        try:

            self.refresh_stats()

            self.refresh_conversations()

            self.refresh_personal_memories()

            self.refresh_settings()

            self.update_buttons()

        except Exception as error:

            self.show_status(
                f"Unable to refresh memory: {error}"
            )


    def refresh_stats(self):

        stats = self.database.get_stats()

        self.chat_count.setText(
            str(stats["conversations"])
        )

        self.message_count.setText(
            str(stats["messages"])
        )

        self.memory_count.setText(
            str(stats["memories"])
        )


    # ======================================
    # REFRESH CONVERSATION LIST
    # ======================================

    def refresh_conversations(self, *_):

        selected_id = self.get_selected_id()

        query = (

            self.search_field.text()

            .strip()

            .lower()

        )

        try:

            conversations = (
                self.database.list_conversations()
            )

            matching_ids = set()

            if query:

                results = (

                    self.database.search_messages(

                        query,

                        limit=200

                    )

                )

                matching_ids = {

                    item["conversation_id"]

                    for item in results

                }

            self.conversation_list.clear()

            count = 0

            for conversation in conversations:

                chat_id = conversation["id"]

                title = conversation["title"]

                if query and not (

                    query in title.lower()

                    or chat_id in matching_ids

                ):

                    continue

                date = (
                    conversation["updated_at"][:10]
                )

                item = QListWidgetItem(

                    f"{title}\n{date}"

                )

                item.setData(

                    Qt.ItemDataRole.UserRole,

                    chat_id

                )

                self.conversation_list.addItem(
                    item
                )

                if chat_id == selected_id:

                    self.conversation_list.setCurrentItem(
                        item
                    )

                count += 1

            self.show_status(

                f"{count} conversation(s) available."

            )

            self.update_buttons()

        except Exception as error:

            self.show_status(
                f"Unable to load chats: {error}"
            )


    # ======================================
    # REFRESH PERSONAL MEMORIES
    # ======================================

    def refresh_personal_memories(self, *_):

        selected_id = (
            self.get_selected_memory_id()
        )

        query = (
            self.memory_search.text().strip()
        )

        try:

            if query:

                memories = (
                    self.database.search_memories(
                        query,
                        limit=200
                    )
                )

            else:

                memories = (
                    self.database.get_memories()
                )

            self.personal_list.clear()

            for memory in memories:

                category = (

                    memory["category"]

                    .replace("_", " ")

                    .title()

                )

                content = memory["content"]

                importance = memory["importance"]

                date = memory["updated_at"][:10]

                item = QListWidgetItem(

                    f"{category} | {importance}/10\n"

                    f"{content}\n"

                    f"Updated: {date}"

                )

                item.setData(

                    Qt.ItemDataRole.UserRole,

                    memory["id"]

                )

                self.personal_list.addItem(
                    item
                )

                if memory["id"] == selected_id:

                    self.personal_list.setCurrentItem(
                        item
                    )

            self.update_buttons()

        except Exception as error:

            self.show_status(

                f"Unable to load personal memories: {error}"

            )


    # ======================================
    # GET SELECTED ITEMS
    # ======================================

    def get_selected_id(self):

        item = (
            self.conversation_list.currentItem()
        )

        if item is None:

            return None

        return item.data(
            Qt.ItemDataRole.UserRole
        )


    def get_selected_memory_id(self):

        item = (
            self.personal_list.currentItem()
        )

        if item is None:

            return None

        return item.data(
            Qt.ItemDataRole.UserRole
        )


    # ======================================
    # CONVERSATION ACTIONS
    # ======================================

    def open_selected(self, *_):

        if self.busy:

            return

        chat_id = self.get_selected_id()

        if chat_id:

            self.open_requested.emit(chat_id)


    def rename_selected(self, *_):

        if self.busy:

            return

        chat_id = self.get_selected_id()

        if not chat_id:

            return

        try:

            conversation = (
                self.database.get_conversation(
                    chat_id
                )
            )

            if conversation is None:

                self.refresh()

                return

            title, accepted = (
                QInputDialog.getText(

                    self,

                    "Rename conversation",

                    "Enter a new title:",

                    text=conversation["title"]

                )
            )

            if accepted and title.strip():

                self.rename_requested.emit(

                    chat_id,

                    title.strip()

                )

        except Exception as error:

            self.show_status(
                f"Unable to rename chat: {error}"
            )


    def delete_selected(self, *_):

        if self.busy:

            return

        chat_id = self.get_selected_id()

        if not chat_id:

            return

        result = QMessageBox.question(

            self,

            "Delete conversation",

            "Delete this conversation and its "
            "messages from the active database?\n\n"

            "Personal memories will remain saved.",

            QMessageBox.StandardButton.Yes

            | QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No

        )

        if result == QMessageBox.StandardButton.Yes:

            self.delete_requested.emit(chat_id)


    # ======================================
    # ADD PERSONAL MEMORY
    # ======================================

    def add_personal_memory(self, *_):

        if self.busy:

            return

        dialog = MemoryEditor(parent=self)

        if dialog.exec() != QDialog.DialogCode.Accepted:

            return

        values = dialog.get_values()

        try:

            self.database.add_memory(

                values["content"],

                values["category"],

                values["importance"]

            )

            self.refresh()

            self.show_status(
                "Personal memory saved."
            )

        except Exception as error:

            self.show_status(
                f"Unable to save memory: {error}"
            )


    # ======================================
    # EDIT PERSONAL MEMORY
    # ======================================

    def edit_personal_memory(self, *_):

        if self.busy:

            return

        memory_id = (
            self.get_selected_memory_id()
        )

        if memory_id is None:

            return

        try:

            memory = next(

                (

                    item

                    for item in
                    self.database.get_memories()

                    if item["id"] == memory_id

                ),

                None

            )

            if memory is None:

                self.refresh()

                return

            dialog = MemoryEditor(

                memory,

                parent=self

            )

            if (
                dialog.exec()
                != QDialog.DialogCode.Accepted
            ):

                return

            values = dialog.get_values()

            updated = self.database.update_memory(

                memory_id,

                values["content"],

                values["category"],

                values["importance"]

            )

            self.refresh()

            self.show_status(

                "Personal memory updated."

                if updated

                else "Memory not found."

            )

        except Exception as error:

            self.show_status(
                f"Unable to edit memory: {error}"
            )


    # ======================================
    # DELETE PERSONAL MEMORY
    # ======================================

    def delete_personal_memory(self, *_):

        if self.busy:

            return

        memory_id = (
            self.get_selected_memory_id()
        )

        if memory_id is None:

            return

        result = QMessageBox.question(

            self,

            "Forget personal memory",

            "Remove this personal memory?\n\n"

            "The information may still exist in "
            "previous conversations or backups. "

            "Automatic memory may learn it again "
            "if you repeat the information.",

            QMessageBox.StandardButton.Yes

            | QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No

        )

        if result != QMessageBox.StandardButton.Yes:

            return

        try:

            deleted = (
                self.database.delete_memory(
                    memory_id
                )
            )

            self.refresh()

            self.show_status(

                "Personal memory removed."

                if deleted

                else "Memory not found."

            )

        except Exception as error:

            self.show_status(
                f"Unable to remove memory: {error}"
            )


    # ======================================
    # PRIVACY SETTINGS
    # ======================================

    def refresh_settings(self):

        settings = self.manager.get_settings()

        controls = [

            (

                self.auto_memory_checkbox,

                "automatic_memory"

            ),

            (

                self.cross_chat_checkbox,

                "cross_chat_recall"

            )

        ]

        for checkbox, key in controls:

            previous = checkbox.blockSignals(
                True
            )

            try:

                checkbox.setChecked(
                    settings[key]
                )

            finally:

                checkbox.blockSignals(
                    previous
                )


    def change_setting(
        self,
        key,
        enabled
    ):

        if self.busy:

            self.refresh_settings()

            return

        try:

            self.manager.set_setting(

                key,

                enabled

            )

            self.show_status(
                "Memory preferences saved."
            )

        except Exception as error:

            self.refresh_settings()

            self.show_status(
                f"Unable to save setting: {error}"
            )


    # ======================================
    # CONTROL AVAILABILITY
    # ======================================

    def update_buttons(self, *_):

        # Selection events may occur during
        # initial widget construction.

        if not hasattr(
            self,
            "forget_memory_button"
        ):

            return

        chat_selected = (

            self.get_selected_id() is not None

            and not self.busy

        )

        memory_selected = (

            self.get_selected_memory_id() is not None

            and not self.busy

        )

        self.open_button.setEnabled(
            chat_selected
        )

        self.rename_button.setEnabled(
            chat_selected
        )

        self.delete_button.setEnabled(
            chat_selected
        )

        self.add_memory_button.setEnabled(
            not self.busy
        )

        self.edit_memory_button.setEnabled(
            memory_selected
        )

        self.forget_memory_button.setEnabled(
            memory_selected
        )

        if hasattr(
            self,
            "auto_memory_checkbox"
        ):

            self.auto_memory_checkbox.setEnabled(
                not self.busy
            )

            self.cross_chat_checkbox.setEnabled(
                not self.busy
            )


    def set_busy(self, busy):

        self.busy = bool(busy)

        self.update_buttons()


    def show_status(self, message):

        self.status_label.setText(
            message
        )
