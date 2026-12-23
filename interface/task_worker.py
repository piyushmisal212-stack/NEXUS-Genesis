
import traceback

from threading import Event

from PySide6.QtCore import (
    QThread,
    Signal
)


class TaskWorker(QThread):

    chunk_received = Signal(str)

    def __init__(self, operation, parent=None):

        super().__init__(parent)

        self.operation = operation

        self.cancel_event = Event()

        self.result = ""

        self.error = None

    def request_stop(self):

        self.cancel_event.set()

    def run(self):

        stream = None

        parts = []

        try:

            stream = iter(
                self.operation()
            )

            for chunk in stream:

                if self.cancel_event.is_set():
                    return

                if not isinstance(chunk, str):
                    raise TypeError(
                        "Expected a text response."
                    )

                parts.append(chunk)

                self.chunk_received.emit(chunk)

            if not self.cancel_event.is_set():

                self.result = "".join(parts)

                if not self.result.strip():
                    raise RuntimeError(
                        "Empty response received."
                    )

        except Exception as error:

            self.error = (
                f"{type(error).__name__}: {error}"
            )

            traceback.print_exc()

        finally:

            if stream is not None:

                close = getattr(
                    stream,
                    "close",
                    None
                )

                if close:
                    close()
