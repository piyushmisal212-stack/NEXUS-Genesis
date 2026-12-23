
from PySide6.QtCore import (
    Slot,
    QUrl
)

from PySide6.QtGui import (
    QDesktopServices
)

from PySide6.QtWidgets import (
    QLabel,
    QTextBrowser
)

from interface.voice_window import VoiceWindow

from interface.components.research import (
    ResearchWidget
)

from explorer.engine import ExplorerEngine

from explorer.provider import ExplorerProvider


class ExplorerWindow(VoiceWindow):

    def __init__(self):

        super().__init__()

        # Wrap the original NVIDIA provider.
        # The existing assistant remains unchanged.

        self.explorer_provider = ExplorerProvider(
            self.assistant.provider,
            engine=ExplorerEngine()
        )

        self.assistant.provider = (
            self.explorer_provider
        )

        self.sync_explorer_settings()

        self.setWindowTitle(
            "NEXUS | Project Genesis | Explorer 0.5"
        )

        for label in self.findChildren(QLabel):

            if label.text() in (
                "MEMORY 0.3 | DEV",
                "VOICE 0.4 | DEV"
            ):

                label.setText(
                    "EXPLORER 0.5 | DEV"
                )

    # ======================================
    # ENABLE RESEARCH NAVIGATION
    # ======================================

    def create_sidebar(self):

        panel = super().create_sidebar()

        button = self.nav_buttons["Research"]

        button.setEnabled(True)

        button.setToolTip(
            "Live internet research"
        )

        button.clicked.connect(
            self.show_research
        )

        return panel

    # ======================================
    # REGISTER RESEARCH PAGE
    # ======================================

    def create_workspace(self):

        panel = super().create_workspace()

        self.research_page = ResearchWidget()

        self.pages.addWidget(
            self.research_page
        )

        self.research_page.research_requested.connect(
            self.submit_research
        )

        self.research_page.settings_changed.connect(
            self.sync_explorer_settings
        )

        return panel

    # ======================================
    # RESEARCH PREFERENCES
    # ======================================

    def sync_explorer_settings(self):

        if not hasattr(
            self,
            "explorer_provider"
        ):

            return

        if self.worker is not None:

            return

        preferences = (
            self.research_page.get_preferences()
        )

        self.explorer_provider.configure(
            **preferences
        )

    # ======================================
    # SHOW RESEARCH PAGE
    # ======================================

    def show_research(self):

        self.pages.setCurrentWidget(
            self.research_page
        )

        self.nav_buttons["Research"].setChecked(
            True
        )

        self.research_page.set_busy(
            self.worker is not None
        )

        self.research_page.update_network_status()

    # ======================================
    # SUBMIT RESEARCH QUESTION
    # ======================================

    @Slot(str)
    def submit_research(self, text):

        if self.worker is not None:

            self.research_page.show_status(
                "Finish the current response first."
            )

            return

        if self.chat_page.generating:

            return

        self.sync_explorer_settings()

        if not self.explorer_provider.enabled:

            self.research_page.show_status(
                "Internet research is disabled."
            )

            return

        # Preserve any unsent chat draft.

        draft = (
            self.chat_page.input_field
            .toPlainText()
        )

        self.show_chat()

        self.chat_page.input_field.setText(
            text
        )

        self.chat_page.send_message()

        self.chat_page.input_field.setText(
            draft
        )

    # ======================================
    # EXTEND EXISTING RESPONSE PIPELINE
    # ======================================

    @Slot(str)
    def start_response(self, message):

        if self.worker is not None:

            return

        self.sync_explorer_settings()

        searching = (
            self.explorer_provider.enabled
            and self.explorer_provider.engine.should_search(
                message,
                automatic=(
                    self.explorer_provider.automatic
                )
            )
        )

        self.research_page.set_busy(True)

        super().start_response(message)

        if searching:

            self.connection_status.setText(
                "Explorer: Research in progress"
            )

            self.chat_page.status_label.setText(
                "NEXUS is searching the web..."
            )

    # ======================================
    # RESPONSE COMPLETED
    # ======================================

    @Slot(str)
    def response_finished(self, response):

        super().response_finished(
            response
        )

        self.enable_source_links()

        self.research_page.show_status(
            "Response completed."
        )

    # ======================================
    # WORKER CLEANUP
    # ======================================

    @Slot()
    def cleanup_worker(self):

        super().cleanup_worker()

        self.research_page.set_busy(False)

        self.sync_explorer_settings()

    # ======================================
    # RESTORE CLICKABLE HISTORICAL SOURCES
    # ======================================

    @Slot(str)
    def open_saved_conversation(
        self,
        conversation_id
    ):

        super().open_saved_conversation(
            conversation_id
        )

        self.enable_source_links()

    # ======================================
    # ENABLE EXTERNAL SOURCE LINKS
    # ======================================

    def enable_source_links(self):

        browsers = (
            self.chat_page.findChildren(
                QTextBrowser
            )
        )

        for browser in browsers:

            if browser.property(
                "nexusExplorerLinks"
            ):

                continue

            browser.setOpenLinks(False)

            browser.setOpenExternalLinks(False)

            browser.anchorClicked.connect(
                self.open_external_source
            )

            browser.setProperty(
                "nexusExplorerLinks",
                True
            )

    # ======================================
    # OPEN SOURCE SAFELY IN DEFAULT BROWSER
    # ======================================

    @Slot(QUrl)
    def open_external_source(self, url):

        address = url.toString()

        if not ExplorerEngine.valid_url(
            address
        ):

            self.chat_page.status_label.setText(
                "Unsupported or unsafe source link."
            )

            return

        # Do not load external websites
        # inside the NEXUS chat renderer.

        opened = QDesktopServices.openUrl(
            url
        )

        if not opened:

            self.chat_page.status_label.setText(
                "Unable to open source link."
            )
