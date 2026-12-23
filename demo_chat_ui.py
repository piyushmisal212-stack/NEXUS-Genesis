
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

from interface.components.chat import ChatWidget


app = QApplication(sys.argv)

theme = (
    Path(__file__).resolve().parent
    / "interface"
    / "themes"
    / "dark.qss"
)

app.setStyleSheet(
    theme.read_text(encoding="utf-8")
)

chat = ChatWidget()
chat.resize(800, 650)
chat.setWindowTitle("NEXUS - Chat Component Test")


def simulate_response(message):

    response = (
        f"Hello, Piyush!\n\n"
        f"You said: **{message}**\n\n"
        "Our chat interface is working.\n\n"
        "### System capabilities\n"
        "- Markdown rendering\n"
        "- Message input\n"
        "- Conversation display\n\n"
        "```python\n"
        "print('Hello from NEXUS!')\n"
        "```"
    )

    QTimer.singleShot(
        500,
        lambda: chat.append_response(response)
    )

    QTimer.singleShot(
        1000,
        lambda: chat.complete_response(response)
    )


chat.message_sent.connect(simulate_response)
chat.clear_requested.connect(chat.clear_chat)

chat.show()

sys.exit(app.exec())
