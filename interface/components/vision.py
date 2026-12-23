
from pathlib import Path

from PySide6.QtCore import (
    Qt,
    Signal,
    QTimer,
    QBuffer,
    QByteArray,
    QIODevice
)

from PySide6.QtGui import (
    QImage,
    QPixmap
)

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QPlainTextEdit,
    QFileDialog,
    QScrollArea,
    QFrame
)


def pixmap_bytes(pixmap):

    data = QByteArray()

    buffer = QBuffer(data)

    buffer.open(
        QIODevice.OpenModeFlag.WriteOnly
    )

    if not pixmap.save(buffer, "PNG"):

        buffer.close()

        raise ValueError(
            "Unable to encode image."
        )

    buffer.close()

    return bytes(data)


class VisionWidget(QWidget):

    analyse_requested = Signal(bytes, str)

    stop_requested = Signal()

    speak_requested = Signal(str)

    def __init__(self, parent=None):

        super().__init__(parent)

        self.image_data = None

        self.preview_pixmap = None

        self.camera = None

        self.camera_frame = None

        self.busy = False

        self.camera_timer = QTimer(self)

        self.camera_timer.setInterval(60)

        self.camera_timer.timeout.connect(
            self.update_camera
        )

        self.create_interface()

    def create_interface(self):

        outer = QVBoxLayout(self)

        outer.setContentsMargins(0, 0, 0, 0)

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
            "NEXUS VISION INTELLIGENCE"
        )

        heading.setObjectName("accent")

        layout.addWidget(heading)

        note = QLabel(
            "Upload, capture and understand images "
            "using multimodal intelligence."
        )

        note.setWordWrap(True)

        note.setObjectName("muted")

        layout.addWidget(note)

        self.preview = QLabel(
            "No image selected"
        )

        self.preview.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.preview.setMinimumHeight(250)

        self.preview.setStyleSheet("""
            QLabel {
                background: #080d15;
                border: 1px solid #263747;
                border-radius: 10px;
            }
        """)

        layout.addWidget(self.preview)

        self.image_status = QLabel(
            "Waiting for image input."
        )

        self.image_status.setWordWrap(True)

        self.image_status.setTextFormat(
            Qt.TextFormat.PlainText
        )

        self.image_status.setObjectName("muted")

        layout.addWidget(self.image_status)

        self.input_buttons = []

        row = QHBoxLayout()

        actions = [
            ("Upload", self.upload_image),
            ("Paste", self.paste_image),
            ("Screenshot", self.capture_screen)
        ]

        for name, callback in actions:

            button = QPushButton(name)

            button.clicked.connect(callback)

            row.addWidget(button)

            self.input_buttons.append(button)

        layout.addLayout(row)

        row = QHBoxLayout()

        self.camera_button = QPushButton(
            "Start Camera"
        )

        self.camera_button.clicked.connect(
            self.toggle_camera
        )

        row.addWidget(self.camera_button)

        self.capture_button = QPushButton(
            "Capture Frame"
        )

        self.capture_button.clicked.connect(
            self.capture_frame
        )

        self.capture_button.setEnabled(False)

        row.addWidget(self.capture_button)

        self.clear_button = QPushButton(
            "Clear Image"
        )

        self.clear_button.clicked.connect(
            self.clear_image
        )

        row.addWidget(self.clear_button)

        self.input_buttons.append(
            self.clear_button
        )

        layout.addLayout(row)

        label = QLabel(
            "WHAT SHOULD NEXUS ANALYSE?"
        )

        label.setObjectName("accent")

        layout.addWidget(label)

        self.question = QPlainTextEdit()

        self.question.setPlainText(
            "Describe this image in detail."
        )

        self.question.setFixedHeight(85)

        layout.addWidget(self.question)

        row = QHBoxLayout()

        self.analyse_button = QPushButton(
            "Analyse Image"
        )

        self.analyse_button.setObjectName(
            "sendButton"
        )

        self.analyse_button.clicked.connect(
            self.submit
        )

        row.addWidget(
            self.analyse_button, 2
        )

        self.stop_button = QPushButton("Stop")

        self.stop_button.clicked.connect(
            self.stop_requested.emit
        )

        row.addWidget(self.stop_button)

        layout.addLayout(row)

        label = QLabel("VISUAL ANALYSIS")

        label.setObjectName("accent")

        layout.addWidget(label)

        self.response = QPlainTextEdit()

        self.response.setReadOnly(True)

        self.response.setMinimumHeight(180)

        layout.addWidget(self.response)

        self.read_button = QPushButton(
            "Read Analysis Aloud"
        )

        self.read_button.clicked.connect(
            self.read_analysis
        )

        layout.addWidget(self.read_button)

        self.status = QLabel("Vision ready.")

        self.status.setWordWrap(True)

        self.status.setTextFormat(
            Qt.TextFormat.PlainText
        )

        layout.addWidget(self.status)

        privacy = QLabel(
            "Camera preview stays local. The selected "
            "image is sent to NVIDIA only when you "
            "request analysis. Avoid confidential images."
        )

        privacy.setWordWrap(True)

        privacy.setObjectName("muted")

        layout.addWidget(privacy)

        layout.addStretch()

        scroll.setWidget(content)

        outer.addWidget(scroll)

        self.set_busy(False)

    # ======================================
    # IMAGE MANAGEMENT
    # ======================================

    def set_image(self, pixmap, label):

        if pixmap.isNull():

            self.status.setText(
                "Unable to load image."
            )

            return

        self.stop_camera()

        self.image_data = pixmap_bytes(pixmap)

        self.preview_pixmap = pixmap

        self.display_preview(pixmap)

        self.image_status.setText(
            f"{label} | "
            f"{pixmap.width()} × {pixmap.height()}"
        )

        self.status.setText("Image ready.")

    def display_preview(self, pixmap):

        scaled = pixmap.scaled(
            max(self.preview.width() - 10, 220),
            270,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        self.preview.setPixmap(scaled)

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if (
            self.preview_pixmap is not None
            and self.camera is None
        ):

            self.display_preview(
                self.preview_pixmap
            )

    def upload_image(self):

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select image",
            "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)"
        )

        if not path:
            return

        try:

            if Path(path).stat().st_size > 25 * 1024 * 1024:
                raise ValueError("Image exceeds 25 MB.")

            from PIL import Image, ImageOps
            import io

            with Image.open(path) as source:

                if source.width * source.height > 40_000_000:
                    raise ValueError("Image resolution is too large.")

                image = ImageOps.exif_transpose(source)

                image.thumbnail((2200, 2200))

                output = io.BytesIO()

                image.convert("RGB").save(
                    output, format="PNG"
                )

            pixmap = QPixmap()

            pixmap.loadFromData(
                output.getvalue()
            )

            self.set_image(
                pixmap,
                Path(path).name
            )

        except Exception as error:

            self.status.setText(str(error))

    def paste_image(self):

        clipboard = QApplication.clipboard()

        pixmap = clipboard.pixmap()

        if pixmap.isNull():

            self.status.setText(
                "Clipboard contains no image."
            )

            return

        self.set_image(
            pixmap,
            "Clipboard image"
        )

    def clear_image(self):

        self.stop_camera()

        self.image_data = None

        self.preview_pixmap = None

        self.preview.clear()

        self.preview.setText(
            "No image selected"
        )

        self.image_status.setText(
            "Waiting for image input."
        )

    # ======================================
    # SCREENSHOT
    # ======================================

    def capture_screen(self):

        if self.busy:
            return

        window = self.window()

        window.hide()

        QTimer.singleShot(
            450,
            lambda: self.finish_screenshot(window)
        )

    def finish_screenshot(self, window):

        try:

            screen = QApplication.primaryScreen()

            if screen is None:
                raise RuntimeError(
                    "No display available."
                )

            pixmap = screen.grabWindow(0)

            self.set_image(
                pixmap,
                "Screen capture"
            )

        except Exception as error:

            self.status.setText(str(error))

        finally:

            window.show()

            window.raise_()

    # ======================================
    # CAMERA
    # ======================================

    def toggle_camera(self):

        if self.camera is not None:

            self.stop_camera()

            return

        try:

            import cv2

            camera = cv2.VideoCapture(
                0,
                cv2.CAP_DSHOW
            )

            if not camera.isOpened():

                camera.release()

                raise RuntimeError(
                    "Unable to open default webcam."
                )

            camera.set(
                cv2.CAP_PROP_FRAME_WIDTH,
                640
            )

            camera.set(
                cv2.CAP_PROP_FRAME_HEIGHT,
                480
            )

            self.camera = camera

            self.camera_frame = None

            self.camera_timer.start()

            self.camera_button.setText(
                "Stop Camera"
            )

            self.capture_button.setEnabled(True)

            self.image_status.setText(
                "Live local camera preview."
            )

        except Exception as error:

            self.status.setText(
                f"Camera error: {error}"
            )

    def update_camera(self):

        if self.camera is None:
            return

        import cv2

        success, frame = self.camera.read()

        if not success:
            return

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        height, width, channels = rgb.shape

        image = QImage(
            rgb.data,
            width,
            height,
            rgb.strides[0],
            QImage.Format.Format_RGB888
        ).copy()

        self.camera_frame = QPixmap.fromImage(
            image
        )

        self.display_preview(
            self.camera_frame
        )

    def capture_frame(self):

        if self.camera_frame is None:
            return

        frame = self.camera_frame.copy()

        self.set_image(
            frame,
            "Camera capture"
        )

    def stop_camera(self):

        self.camera_timer.stop()

        if self.camera is not None:

            self.camera.release()

            self.camera = None

        self.camera_frame = None

        if hasattr(self, "camera_button"):

            self.camera_button.setText(
                "Start Camera"
            )

            self.capture_button.setEnabled(False)

        if self.preview_pixmap is not None:

            self.display_preview(
                self.preview_pixmap
            )

    # ======================================
    # INTELLIGENCE
    # ======================================

    def submit(self):

        if self.busy:
            return

        if self.camera is not None:

            self.status.setText(
                "Capture a camera frame first."
            )

            return

        if not self.image_data:

            self.status.setText(
                "Select an image first."
            )

            return

        question = (
            self.question.toPlainText().strip()
        )

        if not question:

            self.status.setText(
                "Enter a question first."
            )

            return

        self.analyse_requested.emit(
            self.image_data,
            question
        )

    def read_analysis(self):

        text = (
            self.response.toPlainText().strip()
        )

        if text:

            self.speak_requested.emit(text)

    def set_busy(self, busy):

        self.busy = bool(busy)

        for button in self.input_buttons:

            button.setEnabled(not busy)

        self.camera_button.setEnabled(not busy)

        self.capture_button.setEnabled(
            not busy and self.camera is not None
        )

        self.analyse_button.setEnabled(not busy)

        self.read_button.setEnabled(not busy)

        self.stop_button.setEnabled(busy)

        self.question.setReadOnly(busy)
