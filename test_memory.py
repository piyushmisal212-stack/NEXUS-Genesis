
import pytest
import sqlite3

from memory.database import MemoryDatabase


@pytest.fixture
def db(tmp_path):

    return MemoryDatabase(
        tmp_path / "test_nexus.db"
    )


def test_database_creation(db):

    assert db.db_path.exists()

    assert db.get_stats() == {
        "conversations": 0,
        "messages": 0,
        "memories": 0
    }


def test_create_conversation(db):

    chat_id = db.create_conversation(
        "Robotics discussion"
    )

    chat = db.get_conversation(chat_id)

    assert chat["title"] == (
        "Robotics discussion"
    )


def test_save_and_load_messages(db):

    chat_id = db.create_conversation()

    db.add_message(
        chat_id,
        "user",
        "Hello Nexus"
    )

    db.add_message(
        chat_id,
        "assistant",
        "Hello Piyush!"
    )

    messages = db.get_messages(chat_id)

    assert len(messages) == 2

    assert messages[0]["role"] == "user"

    assert messages[1]["content"] == (
        "Hello Piyush!"
    )


def test_persistent_memory(db):

    chat_id = db.create_conversation()

    db.save_turn(
        chat_id,
        "Hello",
        "Welcome back!"
    )

    db.add_memory(
        "User likes robotics",
        "interests",
        8
    )

    reopened = MemoryDatabase(
        db.db_path
    )

    assert len(
        reopened.get_messages(chat_id)
    ) == 2

    assert len(
        reopened.get_memories()
    ) == 1


def test_conversation_isolation(db):

    first = db.create_conversation("First")

    second = db.create_conversation("Second")

    db.add_message(
        first,
        "user",
        "First conversation"
    )

    db.add_message(
        second,
        "user",
        "Second conversation"
    )

    assert len(db.get_messages(first)) == 1

    assert len(db.get_messages(second)) == 1

    assert db.get_messages(first)[0]["content"] == (
        "First conversation"
    )


def test_rename_conversation(db):

    chat_id = db.create_conversation()

    assert db.rename_conversation(
        chat_id,
        "Project Genesis"
    )

    assert db.get_conversation(
        chat_id
    )["title"] == "Project Genesis"


def test_delete_conversation(db):

    chat_id = db.create_conversation()

    db.add_message(
        chat_id,
        "user",
        "Delete this"
    )

    assert db.delete_conversation(chat_id)

    assert db.get_conversation(chat_id) is None

    assert db.get_messages(chat_id) == []


def test_add_personal_memory(db):

    memory_id = db.add_memory(
        "User wants to become a robotics engineer",
        "career",
        9
    )

    memories = db.get_memories("career")

    assert len(memories) == 1

    assert memories[0]["id"] == memory_id

    assert memories[0]["importance"] == 9


def test_prevent_duplicate_memories(db):

    first = db.add_memory(
        "User likes robotics",
        "interests",
        5
    )

    second = db.add_memory(
        "User likes robotics",
        "interests",
        9
    )

    assert first == second

    memories = db.get_memories()

    assert len(memories) == 1

    assert memories[0]["importance"] == 9


def test_search_memories(db):

    db.add_memory(
        "User enjoys robotics",
        "interests"
    )

    db.add_memory(
        "User likes astronomy",
        "interests"
    )

    results = db.search_memories(
        "robotics"
    )

    assert len(results) == 1

    assert "robotics" in results[0]["content"]


def test_update_memory(db):

    memory_id = db.add_memory(
        "Old information"
    )

    assert db.update_memory(
        memory_id,
        "Updated information",
        "preferences",
        8
    )

    memory = db.get_memories()[0]

    assert memory["content"] == (
        "Updated information"
    )

    assert memory["importance"] == 8


def test_delete_memory(db):

    memory_id = db.add_memory(
        "Temporary preference"
    )

    assert db.delete_memory(memory_id)

    assert db.get_memories() == []


def test_search_messages(db):

    chat_id = db.create_conversation(
        "Engineering"
    )

    db.save_turn(
        chat_id,
        "Explain robotics",
        "Robotics combines multiple disciplines."
    )

    results = db.search_messages(
        "robotics"
    )

    assert len(results) == 2

    assert results[0]["conversation_title"] == (
        "Engineering"
    )


def test_recent_messages(db):

    chat_id = db.create_conversation()

    for index in range(10):

        db.add_message(
            chat_id,
            "user",
            f"Message {index}"
        )

    results = db.get_messages(
        chat_id,
        limit=3
    )

    assert len(results) == 3

    assert results[0]["content"] == "Message 7"

    assert results[-1]["content"] == "Message 9"


def test_invalid_role(db):

    chat_id = db.create_conversation()

    with pytest.raises(ValueError):

        db.add_message(
            chat_id,
            "invalid",
            "Hello"
        )


def test_invalid_conversation(db):

    with pytest.raises(sqlite3.IntegrityError):

        db.add_message(
            "nonexistent-id",
            "user",
            "Hello"
        )


def test_atomic_turn_validation(db):

    chat_id = db.create_conversation()

    with pytest.raises(ValueError):

        db.save_turn(
            chat_id,
            "Hello",
            ""
        )

    assert db.get_messages(chat_id) == []


def test_memory_statistics(db):

    chat_id = db.create_conversation()

    db.save_turn(
        chat_id,
        "Hello",
        "Hello again!"
    )

    db.add_memory(
        "User likes engineering"
    )

    assert db.get_stats() == {
        "conversations": 1,
        "messages": 2,
        "memories": 1
    }
