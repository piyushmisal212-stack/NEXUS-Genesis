
import pytest

from core.assistant import NexusAssistant

from memory import (
    MemoryDatabase,
    MemoryManager
)

from visuals.router import VISUAL_INSTRUCTIONS

from config import MAX_HISTORY_TURNS


# ==========================================
# MOCK AI PROVIDERS
# ==========================================

class MockProvider:

    def __init__(self):

        self.messages = []

        self.calls = 0

    def generate(self, messages):

        self.messages = messages

        self.calls += 1

        yield "Hello "

        yield "from Nexus."


class FailingProvider:

    def generate(self, messages):

        yield "Partial response"

        raise RuntimeError(
            "Simulated API failure"
        )


# ==========================================
# FIXTURE
# ==========================================

@pytest.fixture
def setup(tmp_path):

    database = MemoryDatabase(

        tmp_path / "integration.db"

    )

    manager = MemoryManager(database)

    provider = MockProvider()

    assistant = NexusAssistant(

        provider,

        memory=manager

    )

    return assistant, provider, database


# ==========================================
# 1. AUTOMATIC CHAT STORAGE
# ==========================================

def test_automatic_chat_storage(setup):

    assistant, provider, database = setup

    answer = "".join(

        assistant.respond("Hello Nexus")

    )

    assert answer == "Hello from Nexus."

    assert database.get_stats() == {

        "conversations": 1,

        "messages": 2,

        "memories": 0

    }


# ==========================================
# 2. EXPLICIT MEMORY STORAGE
# ==========================================

def test_explicit_personal_memory(setup):

    assistant, provider, database = setup

    answer = "".join(

        assistant.respond(

            "Remember that my name is Piyush."

        )

    )

    assert len(
        database.get_memories()
    ) == 1

    assert "saved" in answer.lower()

    assert provider.calls == 0


# ==========================================
# 3. MEMORY CONTEXT TRANSMISSION
# ==========================================

def test_memory_context_transmission(setup):

    assistant, provider, database = setup

    assistant.remember(

        "My career goal is robotics engineering",

        "career",

        10

    )

    list(

        assistant.respond(

            "What is my career goal?"

        )

    )

    assert "robotics engineering" in (

        provider.messages[0]["content"]

    )


# ==========================================
# 4. MEMORY AFTER RESTART
# ==========================================

def test_memory_after_restart(setup):

    assistant, provider, database = setup

    list(

        assistant.respond(

            "Remember that my favourite game is RDR2."

        )

    )

    reopened = MemoryDatabase(
        database.db_path
    )

    new_provider = MockProvider()

    new_assistant = NexusAssistant(

        new_provider,

        memory=MemoryManager(reopened)

    )

    list(

        new_assistant.respond(

            "What is my favorite game?"

        )

    )

    assert "RDR2" in (

        new_provider.messages[0]["content"]

    )


# ==========================================
# 5. RESTORE SAVED CONVERSATION
# ==========================================

def test_restore_conversation(setup):

    assistant, provider, database = setup

    list(
        assistant.respond("Explain robotics")
    )

    chat_id = (
        assistant.get_conversation_id()
    )

    assistant.clear_history()

    assert assistant.get_history() == []

    restored = assistant.open_conversation(
        chat_id
    )

    assert len(restored) == 2

    assert restored[0]["content"] == (
        "Explain robotics"
    )

    assert len(
        assistant.get_history()
    ) == 2


# ==========================================
# 6. NEW CHAT ISOLATION
# ==========================================

def test_new_chat_isolation(setup):

    assistant, provider, database = setup

    list(
        assistant.respond("First conversation")
    )

    first_id = (
        assistant.get_conversation_id()
    )

    assistant.clear_history()

    list(
        assistant.respond("Second conversation")
    )

    second_id = (
        assistant.get_conversation_id()
    )

    assert first_id != second_id

    assert len(
        assistant.list_conversations()
    ) == 2

    assert len(
        database.get_messages(first_id)
    ) == 2


# ==========================================
# 7. FAILED REQUEST
# ==========================================

def test_failed_request_not_saved(setup):

    assistant, provider, database = setup

    assistant.provider = FailingProvider()

    assistant.memory.set_setting(
        "automatic_memory",
        True
    )

    with pytest.raises(RuntimeError):

        list(
            assistant.respond(
                "My name is Piyush."
            )
        )

    assert assistant.get_history() == []

    assert database.get_stats() == {

        "conversations": 0,

        "messages": 0,

        "memories": 0

    }


# ==========================================
# 8. CANCELLED RESPONSE
# ==========================================

def test_cancelled_stream_not_saved(setup):

    assistant, provider, database = setup

    stream = assistant.respond(
        "Explain robotics"
    )

    assert next(stream) == "Hello "

    stream.close()

    assert assistant.get_history() == []

    assert database.get_stats()["messages"] == 0


# ==========================================
# 9. VISUAL CAPABILITIES
# ==========================================

def test_visual_instructions_preserved(setup):

    assistant, provider, database = setup

    assistant.remember(

        "My project involves robotics",

        "projects"

    )

    list(

        assistant.respond(

            "Explain robotics with a diagram"

        )

    )

    system_prompt = (
        provider.messages[0]["content"]
    )

    assert VISUAL_INSTRUCTIONS in system_prompt

    assert "My project involves robotics" in (
        system_prompt
    )


# ==========================================
# 10. WORKING MEMORY LIMIT
# ==========================================

def test_persistent_history_limit(setup):

    assistant, provider, database = setup

    total_turns = MAX_HISTORY_TURNS + 3

    for index in range(total_turns):

        list(

            assistant.respond(
                f"Message {index}"
            )

        )

    assert len(

        assistant.get_history()

    ) == MAX_HISTORY_TURNS * 2

    assert (

        database.get_stats()["messages"]

        == total_turns * 2

    )


# ==========================================
# 11. OPTIONAL MEMORY
# ==========================================

def test_assistant_without_memory():

    provider = MockProvider()

    assistant = NexusAssistant(provider)

    answer = "".join(

        assistant.respond("Hello")

    )

    assert answer == "Hello from Nexus."

    assert len(
        assistant.get_history()
    ) == 2

    assert assistant.list_conversations() == []

    assert assistant.get_memories() == []


# ==========================================
# 12. PRIVACY DEFAULTS
# ==========================================

def test_privacy_defaults(setup):

    assistant, provider, database = setup

    settings = (
        assistant.memory.get_settings()
    )

    assert settings == {

        "automatic_memory": False,

        "cross_chat_recall": False

    }


# ==========================================
# 13. PERSISTENT PRIVACY PREFERENCES
# ==========================================

def test_privacy_settings_persist(setup):

    assistant, provider, database = setup

    assistant.memory.set_setting(

        "automatic_memory",

        True

    )

    reopened = MemoryManager(

        MemoryDatabase(
            database.db_path
        )

    )

    assert reopened.get_settings()[

        "automatic_memory"

    ] is True


# ==========================================
# 14. AUTOMATIC LEARNING DISABLED
# ==========================================

def test_automatic_learning_disabled(setup):

    assistant, provider, database = setup

    list(

        assistant.respond(

            "My name is Piyush."

        )

    )

    assert database.get_memories() == []


# ==========================================
# 15. AUTOMATIC LEARNING ENABLED
# ==========================================

def test_automatic_learning_enabled(setup):

    assistant, provider, database = setup

    assistant.memory.set_setting(

        "automatic_memory",

        True

    )

    list(

        assistant.respond(

            "I'm studying mechanical engineering."

        )

    )

    memories = database.get_memories()

    assert len(memories) == 1

    assert "mechanical engineering" in (

        memories[0]["content"]

    )

    # No separate memory extraction API call.

    assert provider.calls == 1


# ==========================================
# 16. IGNORE OBVIOUS SECRETS
# ==========================================

def test_sensitive_automatic_memory_skipped(setup):

    assistant, provider, database = setup

    assistant.memory.set_setting(

        "automatic_memory",

        True

    )

    assistant.memory.learn_automatically(

        "I prefer using this API key: example."

    )

    assert database.get_memories() == []


# ==========================================
# 17. UPDATE AUTOMATIC PERSONAL FACT
# ==========================================

def test_automatic_fact_update(setup):

    assistant, provider, database = setup

    assistant.memory.set_setting(

        "automatic_memory",

        True

    )

    assistant.memory.learn_automatically(

        "My favourite game is RDR2."

    )

    assistant.memory.learn_automatically(

        "My favourite game is Ghost of Tsushima."

    )

    memories = database.get_memories(
        "auto_game"
    )

    assert len(memories) == 1

    assert "Ghost of Tsushima" in (

        memories[0]["content"]

    )


# ==========================================
# 18. IGNORE HYPOTHETICAL INFORMATION
# ==========================================

def test_hypothetical_memory_skipped(setup):

    assistant, provider, database = setup

    assistant.memory.set_setting(

        "automatic_memory",

        True

    )

    assistant.memory.learn_automatically(

        "Imagine my name is Batman."

    )

    assert database.get_memories() == []


# ==========================================
# 19. CROSS-CHAT RECALL DISABLED
# ==========================================

def test_cross_chat_recall_disabled(setup):

    assistant, provider, database = setup

    list(

        assistant.respond(

            "Our robotic arm uses Arduino."

        )

    )

    assistant.clear_history()

    result = assistant.memory.retrieve_past_context(

        "What did we discuss about the robotic arm?"

    )

    assert result == []


# ==========================================
# 20. CROSS-CHAT RECALL ENABLED
# ==========================================

def test_cross_chat_recall_enabled(setup):

    assistant, provider, database = setup

    assistant.memory.set_setting(

        "cross_chat_recall",

        True

    )

    list(

        assistant.respond(

            "Our robotic arm uses Arduino."

        )

    )

    assistant.clear_history()

    list(

        assistant.respond(

            "What did we discuss about the robotic arm?"

        )

    )

    assert "Our robotic arm uses Arduino." in (

        provider.messages[0]["content"]

    )
