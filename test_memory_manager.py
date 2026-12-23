
import pytest

from memory import (
    MemoryDatabase,
    MemoryManager
)


@pytest.fixture
def manager(tmp_path):

    database = MemoryDatabase(
        tmp_path / "manager_test.db"
    )

    return MemoryManager(database)


def test_manager_save_turn(manager):

    chat_id = manager.save_turn(
        "Hello Nexus",
        "Hello!"
    )

    messages = (
        manager.database.get_messages(
            chat_id
        )
    )

    assert len(messages) == 2


def test_manager_new_chat(manager):

    first = manager.save_turn(
        "First message",
        "First response"
    )

    manager.new_conversation()

    second = manager.save_turn(
        "Second message",
        "Second response"
    )

    assert first != second


def test_manager_open_chat(manager):

    chat_id = manager.save_turn(
        "Explain robotics",
        "Robotics is fascinating."
    )

    manager.new_conversation()

    messages = manager.open_conversation(
        chat_id
    )

    assert len(messages) == 2

    assert manager.conversation_id == chat_id


def test_explicit_memory(manager):

    result = manager.process_memory_request(
        "Remember that my favourite language is Python."
    )

    assert result is not None

    memories = manager.get_all_memories()

    assert len(memories) == 1

    assert "Python" in memories[0]["content"]


def test_normal_question_not_saved(manager):

    result = manager.process_memory_request(
        "Explain thermodynamics."
    )

    assert result is None

    assert manager.get_all_memories() == []


def test_relevant_memory(manager):

    manager.remember(
        "My career goal is robotics engineering",
        "career",
        9
    )

    manager.remember(
        "My favourite game is Red Dead Redemption 2",
        "gaming",
        7
    )

    results = manager.retrieve_memories(
        "What is my career goal?"
    )

    assert len(results) == 1

    assert "robotics" in results[0]["content"]


def test_memory_context(manager):

    manager.remember(
        "I enjoy robotics",
        "interests"
    )

    context = manager.build_context(
        "Tell me about robotics"
    )

    assert "I enjoy robotics" in context


def test_no_relevant_memory(manager):

    manager.remember(
        "I enjoy robotics"
    )

    context = manager.build_context(
        "Explain photosynthesis"
    )

    assert context == ""


def test_memory_across_chats(manager):

    manager.remember(
        "My name is Piyush",
        "identity",
        10
    )

    manager.new_conversation()

    memories = manager.get_all_memories()

    assert len(memories) == 1


def test_forget_memory(manager):

    memory_id = manager.remember(
        "Temporary information"
    )

    assert manager.forget(memory_id)

    assert manager.get_all_memories() == []
