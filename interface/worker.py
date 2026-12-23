
from PySide6.QtCore import QThread, Signal
from threading import Event


class ChatWorker(QThread):

    chunk_received = Signal(str)
    response_completed = Signal(str)
    error_occurred = Signal(str)
    response_cancelled = Signal()

    def __init__(
        self,
        assistant,
        user_input,
        parent=None
    ):
        super().__init__(parent)

        self.assistant = assistant
        self.user_input = user_input
        self.cancel_event = Event()

    def request_stop(self):

        self.cancel_event.set()

    def run(self):

        parts = []

        stream = self.assistant.respond(
            self.user_input
        )

        try:

            while True:

                if self.cancel_event.is_set():

                    self.response_cancelled.emit()
                    return

                try:

                    chunk = next(stream)

                except StopIteration:

                    self.response_completed.emit(
                        "".join(parts)
                    )
                    return

                if self.cancel_event.is_set():

                    self.response_cancelled.emit()
                    return

                parts.append(chunk)

                self.chunk_received.emit(chunk)

        except Exception:

            if self.cancel_event.is_set():

                self.response_cancelled.emit()

            else:

                self.error_occurred.emit(
                    "Request failed. Check your "
                    "connection, API key or rate limit."
                )

        finally:

            stream.close()
