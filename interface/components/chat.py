
from PySide6.QtCore import Qt, Signal, QTimer

from PySide6.QtGui import (
    QTextDocument,
    QPixmap
)

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QTextBrowser,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QFrame,
    QSizePolicy
)

from visuals.router import (
    split_response,
    generate_visual,
    plain_response
)


# ==========================================
# MULTILINE COMPOSER
# ==========================================

class Composer(QPlainTextEdit):

    submitted = Signal()

    def keyPressEvent(self, event):

        if event.key() in (
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter
        ) and not (
            event.modifiers()
            & Qt.KeyboardModifier.ShiftModifier
        ):

            self.submitted.emit()
            return

        super().keyPressEvent(event)

    def text(self):

        return self.toPlainText()

    def setText(self, text):

        self.setPlainText(text)


# ==========================================
# MESSAGE TEXT
# ==========================================

class MessageBody(QTextBrowser):

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setObjectName("messageBody")

        self.setOpenLinks(False)
        self.setOpenExternalLinks(False)

        self.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )

        self.document().setDocumentMargin(4)

        self._fit_timer = QTimer(self)

        self._fit_timer.setSingleShot(True)

        self._fit_timer.timeout.connect(
            self.fit_height
        )

        self.document().documentLayout().documentSizeChanged.connect(
            self.schedule_fit
        )

    def loadResource(self, resource_type, name):

        # Prevent loading untrusted resources
        return None

    def schedule_fit(self, *_):

        if hasattr(self, "_fit_timer"):

            self._fit_timer.start(0)

    def fit_height(self):

        height = int(
            self.document().size().height()
        ) + 20

        self.setFixedHeight(
            max(36, height)
        )

    def resizeEvent(self, event):

        super().resizeEvent(event)

        self.schedule_fit()


# ==========================================
# RESPONSIVE DIAGRAM IMAGE
# ==========================================

class ResponsiveImage(QLabel):

    def __init__(self, image_path, parent=None):

        super().__init__(parent)

        self.original = QPixmap(
            str(image_path)
        )

        self.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Fixed
        )

        self.setMinimumWidth(1)

        self.update_image()

    def update_image(self):

        if self.original.isNull():

            self.setText(
                "Unable to display diagram."
            )

            self.setFixedHeight(40)

            return

        width = min(
            max(self.width() - 4, 1),
            850
        )

        scaled = self.original.scaledToWidth(
            width,
            Qt.TransformationMode.SmoothTransformation
        )

        self.setPixmap(scaled)

        height = scaled.height() + 8

        if self.height() != height:

            self.setFixedHeight(height)

    def resizeEvent(self, event):

        super().resizeEvent(event)

        self.update_image()


# ==========================================
# INLINE DIAGRAM CARD
# ==========================================

class DiagramCard(QFrame):

    def __init__(self, visual):

        super().__init__()

        self.setObjectName("diagramCard")

        self.setStyleSheet("""
            QFrame#diagramCard {
                background: #0d1521;
                border: 1px solid #285067;
                border-radius: 12px;
            }
        """)

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            12, 12, 12, 12
        )

        layout.setSpacing(8)

        # Diagram header
        header = QHBoxLayout()

        title = QLabel(
            visual["title"]
        )

        title.setObjectName("accent")

        title.setWordWrap(True)

        title.setTextFormat(
            Qt.TextFormat.PlainText
        )

        header.addWidget(title, 1)

        copy_button = QPushButton(
            "Copy Image"
        )

        copy_button.setObjectName(
            "secondaryButton"
        )

        copy_button.clicked.connect(
            self.copy_image
        )

        header.addWidget(copy_button)

        layout.addLayout(header)

        # Generated visual
        self.image = ResponsiveImage(
            visual["path"]
        )

        layout.addWidget(self.image)

        # Caption
        caption = QLabel(
            visual["caption"]
        )

        caption.setObjectName("muted")

        caption.setWordWrap(True)

        caption.setTextFormat(
            Qt.TextFormat.PlainText
        )

        layout.addWidget(caption)

        source = QLabel(
            "NEXUS VISUAL ENGINE"
        )

        source.setObjectName("accent")

        layout.addWidget(source)

    def copy_image(self):

        if not self.image.original.isNull():

            QApplication.clipboard().setPixmap(
                self.image.original
            )


# ==========================================
# MESSAGE CARD
# ==========================================

class MessageCard(QFrame):

    def __init__(self, role, text=""):

        super().__init__()

        self.text = text

        self.role = role

        self.setObjectName(
            "userCard"
            if role == "You"
            else "assistantCard"
        )

        self.setMaximumWidth(940)

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            16, 12, 16, 12
        )

        layout.setSpacing(10)

        # Message header
        header = QHBoxLayout()

        label = QLabel(role.upper())

        label.setObjectName("accent")

        header.addWidget(label)

        header.addStretch()

        copy_button = QPushButton("Copy")

        copy_button.setObjectName(
            "secondaryButton"
        )

        copy_button.clicked.connect(
            self.copy_text
        )

        header.addWidget(copy_button)

        layout.addLayout(header)

        # Message content container
        self.content_layout = QVBoxLayout()

        self.content_layout.setSpacing(10)

        layout.addLayout(
            self.content_layout
        )

        self.body = MessageBody()

        self.content_layout.addWidget(
            self.body
        )

        self.body.setPlainText(text)

        self.body.schedule_fit()

    # --------------------------------------
    # COPY MESSAGE
    # --------------------------------------

    def copy_text(self):

        text = (
            plain_response(self.text)
            if self.role == "NEXUS"
            else self.text
        )

        QApplication.clipboard().setText(
            text
        )

    # --------------------------------------
    # CLEAR CONTENT
    # --------------------------------------

    def clear_content(self):

        while self.content_layout.count():

            item = self.content_layout.takeAt(0)

            widget = item.widget()

            if widget is not None:

                widget.hide()

                widget.deleteLater()

        self.body = None

    # --------------------------------------
    # ADD TEXT
    # --------------------------------------

    def add_text(self, text, markdown=True):

        body = MessageBody()

        if markdown:

            body.document().setMarkdown(

                text,

                QTextDocument.MarkdownFeature.MarkdownDialectGitHub

                | QTextDocument.MarkdownFeature.MarkdownNoHTML

            )

        else:

            body.setPlainText(text)

        self.content_layout.addWidget(body)

        body.schedule_fit()

        return body

    # --------------------------------------
    # ADD VISUAL
    # --------------------------------------

    def add_visual(self, instruction):

        try:

            visual = generate_visual(
                instruction
            )

            card = DiagramCard(visual)

            self.content_layout.addWidget(
                card
            )

        except Exception:

            self.add_text(
                "Visualisation unavailable. "
                "The written explanation is still available.",
                markdown=False
            )

    # --------------------------------------
    # DISPLAY MESSAGE
    # --------------------------------------

    def display(
        self,
        text,
        final=False,
        allow_visuals=True
    ):

        self.text = text

        # Stream ordinary text first
        if not final:

            visible = text

            if self.role == "NEXUS":

                visible = text.split(
                    "[[VISUAL:", 1
                )[0]

                # Hide incomplete command prefix
                marker = "[[VISUAL:"

                for size in range(
                    len(marker) - 1, 0, -1
                ):

                    if visible.endswith(
                        marker[:size]
                    ):

                        visible = visible[:-size]

                        break

            if self.body is not None:

                self.body.setPlainText(
                    visible or "Thinking..."
                )

                self.body.schedule_fit()

            return

        # Final response rendering
        self.clear_content()

        if self.role != "NEXUS":

            self.add_text(
                text,
                markdown=False
            )

            return

        if not allow_visuals:

            self.add_text(
                plain_response(text)
            )

            return

        # Insert text and visuals in order
        sections = split_response(text)

        for kind, content in sections:

            if kind == "text":

                self.add_text(content)

            elif kind == "visual":

                self.add_visual(content)

        if not sections:

            self.add_text(
                "No displayable response."
            )


# ==========================================
# MAIN CHAT WIDGET
# ==========================================

class ChatWidget(QWidget):

    message_sent = Signal(str)

    clear_requested = Signal()

    stop_requested = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self.generating = False

        self.current_response = ""

        self.active_card = None

        self._follow = True

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            20, 20, 20, 20
        )

        layout.setSpacing(12)

        # Conversation header
        header = QHBoxLayout()

        self.title_label = QLabel(
            "CONVERSATION"
        )

        self.title_label.setObjectName(
            "accent"
        )

        self.title_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        self.title_label.setWordWrap(True)

        header.addWidget(
            self.title_label, 1
        )

        self.clear_button = QPushButton(
            "New Chat"
        )

        self.clear_button.setObjectName(
            "secondaryButton"
        )

        self.clear_button.clicked.connect(
            self.clear_requested.emit
        )

        header.addWidget(
            self.clear_button
        )

        layout.addLayout(header)

        # Scrollable message area
        self.scroll = QScrollArea()

        self.scroll.setWidgetResizable(
            True
        )

        self.scroll.setFrameShape(
            QFrame.Shape.NoFrame
        )

        content = QWidget()

        self.cards = QVBoxLayout(content)

        self.cards.setContentsMargins(
            8, 8, 8, 8
        )

        self.cards.setSpacing(16)

        self.cards.addStretch()

        self.scroll.setWidget(content)

        layout.addWidget(self.scroll, 1)

        bar = self.scroll.verticalScrollBar()

        bar.valueChanged.connect(
            self.track_scroll
        )

        bar.rangeChanged.connect(
            self.on_range_changed
        )

        # System status
        self.status_label = QLabel("Ready")

        self.status_label.setObjectName(
            "muted"
        )

        layout.addWidget(
            self.status_label
        )

        # Composer
        self.input_field = Composer()

        self.input_field.setPlaceholderText(
            "Ask NEXUS anything..."
        )

        self.input_field.setFixedHeight(92)

        self.input_field.submitted.connect(
            self.send_message
        )

        layout.addWidget(self.input_field)

        # Footer
        footer = QHBoxLayout()

        hint = QLabel(
            "Enter to send | "
            "Shift + Enter for new line"
        )

        hint.setObjectName("muted")

        hint.setWordWrap(True)

        footer.addWidget(hint, 1)

        self.stop_button = QPushButton(
            "Stop"
        )

        self.stop_button.setObjectName(
            "secondaryButton"
        )

        self.stop_button.clicked.connect(
            self.stop_requested.emit
        )

        self.stop_button.setEnabled(False)

        footer.addWidget(
            self.stop_button
        )

        self.send_button = QPushButton(
            "Send"
        )

        self.send_button.setObjectName(
            "sendButton"
        )

        self.send_button.clicked.connect(
            self.send_message
        )

        footer.addWidget(
            self.send_button
        )

        layout.addLayout(footer)

        # Batched streaming updates
        self.timer = QTimer(self)

        self.timer.setInterval(80)

        self.timer.timeout.connect(
            self.flush_stream
        )


    # ======================================
    # CONVERSATION TITLE
    # ======================================

    def set_title(self, title):

        self.title_label.setText(
            title or "CONVERSATION"
        )


    # ======================================
    # SCROLL MANAGEMENT
    # ======================================

    def track_scroll(self, value):

        self._follow = (

            self.scroll.verticalScrollBar().maximum()

            - value < 48

        )

    def on_range_changed(self, *_):

        if self._follow:

            self.scroll_to_bottom()

    def scroll_to_bottom(self):

        bar = self.scroll.verticalScrollBar()

        bar.setValue(
            bar.maximum()
        )


    # ======================================
    # MESSAGE MANAGEMENT
    # ======================================

    def add_card(self, role, text):

        card = MessageCard(role, text)

        row = QWidget()

        line = QHBoxLayout(row)

        line.setContentsMargins(
            0, 0, 0, 0
        )

        if role == "You":

            line.addStretch(1)

            line.addWidget(card, 4)

        else:

            line.addWidget(card, 5)

            line.addStretch(1)

        self.cards.insertWidget(
            self.cards.count() - 1,
            row
        )

        return card

    def send_message(self):

        text = (
            self.input_field
            .toPlainText()
            .strip()
        )

        if not text or self.generating:

            return

        self.input_field.clear()

        self._follow = True

        self.add_card(
            "You", text
        )

        self.current_response = ""

        self.active_card = self.add_card(
            "NEXUS",
            "Thinking..."
        )

        self.set_busy(True)

        self.timer.start()

        self.message_sent.emit(text)

        QTimer.singleShot(
            0,
            self.scroll_to_bottom
        )


    # ======================================
    # STREAMING
    # ======================================

    def append_response(self, chunk):

        self.current_response += chunk

    def flush_stream(self):

        if (

            self.active_card is not None

            and self.current_response

            and self.active_card.text
            != self.current_response

        ):

            self.active_card.display(
                self.current_response
            )

    def complete_response(self, response):

        self.timer.stop()

        if self.active_card is not None:

            self.status_label.setText(
                "Preparing response..."
            )

            self.active_card.display(
                response,
                final=True,
                allow_visuals=True
            )

        self.active_card = None

        self.current_response = ""

    def show_error(self, error):

        self.timer.stop()

        if self.active_card is not None:

            partial = plain_response(
                self.current_response
            )

            self.active_card.display(
                partial + "\n\n" + error,
                final=True,
                allow_visuals=False
            )

        self.active_card = None

        self.current_response = ""


    # ======================================
    # CLEAR CONVERSATION
    # ======================================

    def clear_chat(self):

        if self.generating:

            return

        self.timer.stop()

        while self.cards.count() > 1:

            item = self.cards.takeAt(0)

            widget = item.widget()

            if widget is not None:

                widget.hide()

                widget.deleteLater()

        self.current_response = ""

        self.active_card = None

        self.input_field.clear()

        self._follow = True

        self.set_title("CONVERSATION")

        self.status_label.setText("Ready")


    # ======================================
    # RESTORE SAVED CONVERSATION
    # ======================================

    def load_conversation(
        self,
        messages,
        title=None
    ):

        if self.generating:

            return

        self.timer.stop()

        self.clear_chat()

        self._follow = True

        self.set_title(
            title or "SAVED CONVERSATION"
        )

        # Avoid unnecessary intermediate
        # screen repaints during restoration.

        self.setUpdatesEnabled(False)

        try:

            for message in messages:

                role = message["role"]

                content = message["content"]

                if role == "user":

                    self.add_card(
                        "You",
                        content
                    )

                elif role == "assistant":

                    card = self.add_card(
                        "NEXUS",
                        ""
                    )

                    card.display(
                        content,
                        final=True,
                        allow_visuals=True
                    )

        finally:

            self.setUpdatesEnabled(True)

        self.active_card = None

        self.current_response = ""

        self.status_label.setText(
            "Saved conversation restored."
        )

        QTimer.singleShot(
            0,
            self.scroll_to_bottom
        )


    # ======================================
    # GENERATION STATE
    # ======================================

    def set_busy(self, busy):

        self.generating = busy

        self.input_field.setEnabled(
            not busy
        )

        self.send_button.setEnabled(
            not busy
        )

        self.clear_button.setEnabled(
            not busy
        )

        self.stop_button.setEnabled(
            busy
        )

        self.status_label.setText(

            "NEXUS is thinking..."

            if busy

            else "Ready"

        )

        if not busy:

            self.input_field.setFocus()
