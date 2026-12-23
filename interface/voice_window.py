
from PySide6.QtCore import Slot, QTimer

from PySide6.QtWidgets import (
    QLabel,
    QMessageBox
)

from interface.window import NexusWindow

from interface.components.voice import (
    VoiceWidget,
    AudioWorker
)

from voice.engine import (
    VoiceEngine,
    clean_for_speech
)


class VoiceWindow(NexusWindow):

    def __init__(self):

        super().__init__()

        self.voice_engine = VoiceEngine()

        self.audio_worker = None

        self.voice_turn = False
        self.next_voice_turn = False

        self.pending_speech = None
        self.last_response = ""

        self.resume_listening = False

        self.setWindowTitle(
            "NEXUS | Project Genesis | Voice 0.4"
        )

        # Update version indicator

        for label in self.findChildren(QLabel):

            if label.text() == "MEMORY 0.3 | DEV":

                label.setText(
                    "VOICE 0.4 | DEV"
                )

    # ======================================
    # ENABLE VOICE NAVIGATION
    # ======================================

    def create_sidebar(self):

        panel = super().create_sidebar()

        button = self.nav_buttons["Voice"]

        button.setEnabled(True)

        button.setToolTip(
            "Natural voice conversation"
        )

        button.clicked.connect(
            self.show_voice
        )

        return panel

    # ======================================
    # REGISTER VOICE PAGE
    # ======================================

    def create_workspace(self):

        panel = super().create_workspace()

        self.voice_page = VoiceWidget()

        self.pages.addWidget(
            self.voice_page
        )

        self.voice_page.listen_requested.connect(
            self.start_listening
        )

        self.voice_page.finish_requested.connect(
            self.finish_listening
        )

        self.voice_page.stop_requested.connect(
            self.stop_voice
        )

        self.voice_page.preview_requested.connect(
            self.preview_voice
        )

        self.voice_page.read_requested.connect(
            self.read_last_response
        )

        self.voice_page.submit_requested.connect(
            self.submit_voice_text
        )

        self.pages.currentChanged.connect(
            self.on_page_changed
        )

        return panel

    # ======================================
    # OPEN VOICE PAGE
    # ======================================

    def show_voice(self):

        self.pages.setCurrentWidget(
            self.voice_page
        )

        self.nav_buttons["Voice"].setChecked(
            True
        )

        if self.worker is not None:

            self.voice_page.set_mode(
                "thinking"
            )

            self.voice_page.set_status(
                "NEXUS is thinking..."
            )

        elif self.audio_worker is None:

            self.voice_page.set_mode(
                "ready"
            )

    def on_page_changed(self, *_):

        if not hasattr(
            self,
            "audio_worker"
        ):

            return

        if self.pages.currentWidget() != self.voice_page:

            self.resume_listening = False

            self.voice_page.continuous_checkbox.setChecked(
                False
            )

            self.pending_speech = None

            if self.audio_worker is not None:

                self.audio_worker.request_stop()

                self.voice_page.set_status(
                    "Stopping audio..."
                )

    # ======================================
    # AUDIO WORKER MANAGEMENT
    # ======================================

    def start_audio(
        self,
        mode,
        text="",
        resume=False
    ):

        if self.audio_worker is not None:

            return

        if self.worker is not None:

            self.voice_page.set_status(
                "Finish the current AI response first."
            )

            return

        self.resume_listening = bool(resume)

        self.audio_worker = AudioWorker(
            self.voice_engine,
            mode,
            text=text,
            voice=self.voice_page.selected_voice(),
            speed=self.voice_page.selected_speed(),
            threshold=self.voice_page.selected_threshold(),
            parent=self
        )

        self.audio_worker.status_changed.connect(
            self.voice_page.set_status
        )

        self.audio_worker.level_changed.connect(
            self.voice_page.set_level
        )

        self.audio_worker.finished.connect(
            self.audio_finished
        )

        self.voice_page.set_mode(
            "listening"
            if mode == "listen"
            else "speaking"
        )

        self.audio_worker.start()

    # ======================================
    # MICROPHONE INPUT
    # ======================================

    def start_listening(self):

        if (
            self.audio_worker is not None
            or self.worker is not None
        ):

            return

        self.voice_page.transcript.clear()

        self.voice_page.set_status(
            "Listening"
        )

        self.start_audio(
            "listen"
        )

    def finish_listening(self):

        if (
            self.audio_worker is not None
            and self.audio_worker.mode == "listen"
        ):

            self.audio_worker.finish_recording()

            self.voice_page.set_status(
                "Transcribing locally..."
            )

            self.voice_page.set_mode(
                "thinking"
            )

    # ======================================
    # SUBMIT RECOGNISED SPEECH
    # ======================================

    @Slot(str)
    def submit_voice_text(self, text):

        text = text.strip()

        if (
            not text
            or self.worker is not None
            or self.audio_worker is not None
            or self.chat_page.generating
        ):

            return

        self.next_voice_turn = True

        self.voice_page.response.clear()

        self.voice_page.transcript.setPlainText(
            text
        )

        # Preserve unsent text chat draft.

        draft = (
            self.chat_page.input_field
            .toPlainText()
        )

        # Reuse existing conversation pipeline.

        self.chat_page.input_field.setText(
            text
        )

        self.chat_page.send_message()

        self.chat_page.input_field.setText(
            draft
        )

    # ======================================
    # INTELLIGENCE PIPELINE
    # ======================================

    @Slot(str)
    def start_response(self, message):

        if self.worker is not None:

            return

        self.voice_turn = self.next_voice_turn

        self.next_voice_turn = False

        self.pending_speech = None

        if self.audio_worker is not None:

            self.resume_listening = False

            self.audio_worker.request_stop()

        self.voice_page.set_mode(
            "thinking"
        )

        self.voice_page.set_status(
            "NEXUS is thinking..."
        )

        super().start_response(message)

        if (
            self.voice_turn
            and self.worker is not None
        ):

            self.worker.chunk_received.connect(
                self.update_voice_response
            )

    # ======================================
    # STREAM RESPONSE TEXT
    # ======================================

    @Slot(str)
    def update_voice_response(self, chunk):

        text = self.chat_page.current_response

        # Hide internal diagram instructions.

        text = text.split(
            "[[VISUAL:", 1
        )[0]

        self.voice_page.response.setPlainText(
            text
        )

        bar = (
            self.voice_page.response
            .verticalScrollBar()
        )

        bar.setValue(
            bar.maximum()
        )

    # ======================================
    # RESPONSE COMPLETION
    # ======================================

    @Slot(str)
    def response_finished(self, response):

        super().response_finished(
            response
        )

        self.last_response = response

        if self.voice_turn:

            spoken_text = clean_for_speech(
                response
            )

            self.voice_page.response.setPlainText(
                spoken_text
                or "Response contains visual or code content."
            )

            if (
                spoken_text
                and self.pages.currentWidget()
                == self.voice_page
            ):

                self.pending_speech = response

    # ======================================
    # ERROR HANDLING
    # ======================================

    @Slot(str)
    def response_error(self, error):

        super().response_error(error)

        self.pending_speech = None

        self.resume_listening = False

        self.voice_page.continuous_checkbox.setChecked(
            False
        )

        self.voice_page.set_status(
            f"Voice error: {error}"
        )

    @Slot()
    def response_cancelled(self):

        super().response_cancelled()

        self.pending_speech = None

        self.resume_listening = False

        self.voice_page.continuous_checkbox.setChecked(
            False
        )

        self.voice_page.set_status(
            "Conversation stopped."
        )

    # ======================================
    # AI WORKER CLEANUP
    # ======================================

    @Slot()
    def cleanup_worker(self):

        super().cleanup_worker()

        self.voice_turn = False

        self.start_pending_speech()

    def start_pending_speech(self):

        if (
            self.worker is not None
            or self.audio_worker is not None
        ):

            return

        if self.pending_speech:

            text = self.pending_speech

            self.pending_speech = None

            self.start_audio(
                "speak",
                text=text,
                resume=True
            )

        else:

            self.voice_page.set_mode(
                "ready"
            )

            if (
                self.voice_page.status.text()
                == "NEXUS is thinking..."
            ):

                self.voice_page.set_status(
                    "Ready"
                )

    # ======================================
    # AUDIO WORKER FINISHED
    # ======================================

    @Slot()
    def audio_finished(self):

        worker = self.audio_worker

        if worker is None:

            return

        mode = worker.mode
        result = worker.result
        error = worker.error

        cancelled = worker.cancel_event.is_set()

        should_resume = self.resume_listening

        self.audio_worker = None
        self.resume_listening = False

        worker.deleteLater()

        self.voice_page.set_level(0)

        if self.worker is not None:

            self.voice_page.set_mode(
                "thinking"
            )

            return

        if self.pending_speech:

            self.start_pending_speech()

            return

        self.voice_page.set_mode(
            "ready"
        )

        if error:

            self.voice_page.continuous_checkbox.setChecked(
                False
            )

            self.voice_page.set_status(
                f"Voice error: {error}"
            )

            return

        if cancelled:

            self.voice_page.set_status(
                "Stopped"
            )

            return

        # ----------------------------------
        # SPEECH RECOGNITION COMPLETED
        # ----------------------------------

        if mode == "listen":

            if not result:

                self.voice_page.set_status(
                    "No speech detected. Try again."
                )

                self.voice_page.continuous_checkbox.setChecked(
                    False
                )

                return

            self.voice_page.transcript.setPlainText(
                result
            )

            self.voice_page.set_status(
                "Speech recognised"
            )

            if (
                self.voice_page.auto_send_checkbox.isChecked()
                and self.pages.currentWidget()
                == self.voice_page
            ):

                self.submit_voice_text(
                    result
                )

        # ----------------------------------
        # SPEECH PLAYBACK COMPLETED
        # ----------------------------------

        elif mode == "speak":

            self.voice_page.set_status(
                "Ready"
            )

            if (
                should_resume
                and self.voice_page.continuous_checkbox.isChecked()
                and self.pages.currentWidget()
                == self.voice_page
            ):

                QTimer.singleShot(
                    250,
                    self.continue_conversation
                )

    # ======================================
    # CONTINUOUS CONVERSATION
    # ======================================

    def continue_conversation(self):

        if (
            self.voice_page.continuous_checkbox.isChecked()
            and self.pages.currentWidget()
            == self.voice_page
            and self.worker is None
            and self.audio_worker is None
        ):

            self.start_listening()

    # ======================================
    # VOICE PREVIEW
    # ======================================

    def preview_voice(self):

        text = (
            "Hello, Piyush. All systems are operational. "
            "I am Nexus, your personal intelligent assistant. "
            "Shall we continue working on Project Genesis?"
        )

        self.start_audio(
            "speak",
            text=text,
            resume=False
        )

    # ======================================
    # READ LAST RESPONSE
    # ======================================

    def read_last_response(self):

        # Use the active conversation rather
        # than an unrelated previous chat.

        text = ""

        history = self.assistant.get_history()

        for message in reversed(history):

            if message["role"] == "assistant":

                text = message["content"]

                break

        if not text:

            self.voice_page.set_status(
                "No previous response available."
            )

            return

        self.start_audio(
            "speak",
            text=text,
            resume=False
        )

    # ======================================
    # INTERRUPT VOICE
    # ======================================

    def stop_voice(self):

        self.voice_page.continuous_checkbox.setChecked(
            False
        )

        self.resume_listening = False

        self.pending_speech = None

        if self.audio_worker is not None:

            self.audio_worker.request_stop()

            self.voice_page.set_status(
                "Stopping audio..."
            )

        if self.worker is not None:

            self.stop_response()

            self.voice_page.set_status(
                "Stopping response..."
            )

        if (
            self.audio_worker is None
            and self.worker is None
        ):

            self.voice_page.set_mode(
                "ready"
            )

            self.voice_page.set_status(
                "Stopped"
            )

    # ======================================
    # SAFE APPLICATION SHUTDOWN
    # ======================================

    def closeEvent(self, event):

        if self.audio_worker is not None:

            self.stop_voice()

            event.ignore()

            QMessageBox.information(
                self,
                "NEXUS audio engine",
                "Stopping the audio engine. Close the "
                "window again once audio has stopped."
            )

            return

        super().closeEvent(event)
