
import pytest

from core.assistant import NexusAssistant
from providers.base import AIProvider
from config import MAX_HISTORY_TURNS


class MockProvider(AIProvider):

    def __init__(self):
        self.last_messages = []

    def generate(self, messages):

        self.last_messages = messages.copy()

        yield "Hello"
        yield ", Piyush!"


class FailingProvider(AIProvider):

    def generate(self, messages):

        yield "Partial response"

        raise RuntimeError("Simulated network failure")


class EmptyProvider(AIProvider):

    def generate(self, messages):

        yield ""


# Test 1: Response generation
def test_response():

    nexus = NexusAssistant(MockProvider())

    answer = "".join(nexus.respond("Hello"))

    assert answer == "Hello, Piyush!"


# Test 2: Conversation memory
def test_conversation_history():

    nexus = NexusAssistant(MockProvider())

    list(nexus.respond("Hello"))

    history = nexus.get_history()

    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[1]["role"] == "assistant"


# Test 3: Clear memory
def test_clear_history():

    nexus = NexusAssistant(MockProvider())

    list(nexus.respond("Hello"))

    nexus.clear_history()

    assert nexus.get_history() == []


# Test 4: Empty user input
def test_empty_input():

    nexus = NexusAssistant(MockProvider())

    assert list(nexus.respond("   ")) == []
    assert nexus.get_history() == []


# Test 5: Maximum conversation history
def test_history_limit():

    nexus = NexusAssistant(MockProvider())

    for i in range(MAX_HISTORY_TURNS + 5):

        list(nexus.respond(f"Message {i}"))

    assert len(nexus.get_history()) == MAX_HISTORY_TURNS * 2


# Test 6: Personality injection
def test_personality():

    provider = MockProvider()
    nexus = NexusAssistant(provider)

    list(nexus.respond("Who are you?"))

    system_message = provider.last_messages[0]

    assert system_message["role"] == "system"
    assert "NEXUS" in system_message["content"]
    assert "Piyush" in system_message["content"]


# Test 7: Context transmission
def test_context_transmission():

    provider = MockProvider()
    nexus = NexusAssistant(provider)

    list(nexus.respond("Remember Odyssey"))
    list(nexus.respond("What did I say?"))

    assert any(
        message["content"] == "Remember Odyssey"
        for message in provider.last_messages
    )


# Test 8: Network failure handling
def test_provider_failure():

    nexus = NexusAssistant(FailingProvider())

    with pytest.raises(RuntimeError):

        list(nexus.respond("Hello"))

    assert nexus.get_history() == []


# Test 9: Empty AI response
def test_empty_response():

    nexus = NexusAssistant(EmptyProvider())

    with pytest.raises(RuntimeError):

        list(nexus.respond("Hello"))

    assert nexus.get_history() == []


# Test 10: Memory protection
def test_history_copy():

    nexus = NexusAssistant(MockProvider())

    list(nexus.respond("Hello"))

    history = nexus.get_history()

    history[0]["content"] = "Modified"

    assert nexus.get_history()[0]["content"] == "Hello"
