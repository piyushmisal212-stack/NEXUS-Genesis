
import sqlite3
import uuid

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager


DEFAULT_DATABASE = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "nexus.db"
)


def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


class MemoryDatabase:

    def __init__(self, db_path=None):

        self.db_path = Path(
            db_path or DEFAULT_DATABASE
        )

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialise()


    # ======================================
    # DATABASE CONNECTION
    # ======================================

    @contextmanager
    def connection(self):

        conn = sqlite3.connect(
            self.db_path,
            timeout=10
        )

        conn.row_factory = sqlite3.Row

        try:

            conn.execute(
                "PRAGMA foreign_keys = ON"
            )

            conn.execute(
                "PRAGMA busy_timeout = 10000"
            )

            yield conn

            conn.commit()

        except Exception:

            conn.rollback()
            raise

        finally:

            conn.close()


    # ======================================
    # INITIALISE DATABASE
    # ======================================

    def initialise(self):

        with self.connection() as conn:

            conn.execute(
                "PRAGMA journal_mode = WAL"
            )

            conn.executescript("""
                CREATE TABLE IF NOT EXISTS conversations (

                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL

                );

                CREATE TABLE IF NOT EXISTS messages (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    conversation_id TEXT NOT NULL,

                    role TEXT NOT NULL
                        CHECK(role IN ('user', 'assistant')),

                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,

                    FOREIGN KEY(conversation_id)
                        REFERENCES conversations(id)
                        ON DELETE CASCADE

                );

                CREATE TABLE IF NOT EXISTS memories (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    category TEXT NOT NULL,
                    content TEXT NOT NULL,

                    importance INTEGER NOT NULL
                        DEFAULT 5
                        CHECK(importance BETWEEN 1 AND 10),

                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,

                    UNIQUE(category, content)

                );

                CREATE INDEX IF NOT EXISTS
                    idx_messages_conversation

                ON messages(conversation_id, id);

                CREATE INDEX IF NOT EXISTS
                    idx_conversations_updated

                ON conversations(updated_at DESC);

                CREATE INDEX IF NOT EXISTS
                    idx_memories_category

                ON memories(category);
            """)


    # ======================================
    # CREATE CONVERSATION
    # ======================================

    def create_conversation(
        self,
        title="New Chat"
    ):

        conversation_id = str(uuid.uuid4())
        now = current_time()

        title = title.strip() or "New Chat"

        with self.connection() as conn:

            conn.execute("""
                INSERT INTO conversations (
                    id,
                    title,
                    created_at,
                    updated_at
                )

                VALUES (?, ?, ?, ?)
            """, (
                conversation_id,
                title[:150],
                now,
                now
            ))

        return conversation_id


    # ======================================
    # LIST CONVERSATIONS
    # ======================================

    def list_conversations(self):

        with self.connection() as conn:

            rows = conn.execute("""
                SELECT *
                FROM conversations

                ORDER BY updated_at DESC
            """).fetchall()

            return [dict(row) for row in rows]


    # ======================================
    # GET ONE CONVERSATION
    # ======================================

    def get_conversation(self, conversation_id):

        with self.connection() as conn:

            row = conn.execute("""
                SELECT *
                FROM conversations

                WHERE id = ?
            """, (
                conversation_id,
            )).fetchone()

            return dict(row) if row else None


    # ======================================
    # RENAME CONVERSATION
    # ======================================

    def rename_conversation(
        self,
        conversation_id,
        title
    ):

        title = title.strip()

        if not title:

            raise ValueError(
                "Conversation title cannot be empty."
            )

        with self.connection() as conn:

            cursor = conn.execute("""
                UPDATE conversations

                SET title = ?,
                    updated_at = ?

                WHERE id = ?
            """, (
                title[:150],
                current_time(),
                conversation_id
            ))

            return cursor.rowcount > 0


    # ======================================
    # DELETE CONVERSATION
    # ======================================

    def delete_conversation(
        self,
        conversation_id
    ):

        with self.connection() as conn:

            cursor = conn.execute("""
                DELETE FROM conversations

                WHERE id = ?
            """, (
                conversation_id,
            ))

            return cursor.rowcount > 0


    # ======================================
    # ADD SINGLE MESSAGE
    # ======================================

    def add_message(
        self,
        conversation_id,
        role,
        content
    ):

        if role not in ("user", "assistant"):

            raise ValueError(
                f"Invalid message role: {role}"
            )

        if not content.strip():

            raise ValueError(
                "Message cannot be empty."
            )

        now = current_time()

        with self.connection() as conn:

            cursor = conn.execute("""
                INSERT INTO messages (
                    conversation_id,
                    role,
                    content,
                    created_at
                )

                VALUES (?, ?, ?, ?)
            """, (
                conversation_id,
                role,
                content,
                now
            ))

            conn.execute("""
                UPDATE conversations

                SET updated_at = ?

                WHERE id = ?
            """, (
                now,
                conversation_id
            ))

            return cursor.lastrowid


    # ======================================
    # SAVE COMPLETE CONVERSATION TURN
    # ======================================

    def save_turn(
        self,
        conversation_id,
        user_message,
        assistant_message
    ):

        if (
            not user_message.strip()
            or not assistant_message.strip()
        ):

            raise ValueError(
                "Cannot save an empty conversation turn."
            )

        now = current_time()

        with self.connection() as conn:

            conn.executemany("""
                INSERT INTO messages (
                    conversation_id,
                    role,
                    content,
                    created_at
                )

                VALUES (?, ?, ?, ?)
            """, [

                (
                    conversation_id,
                    "user",
                    user_message,
                    now
                ),

                (
                    conversation_id,
                    "assistant",
                    assistant_message,
                    now
                )

            ])

            conn.execute("""
                UPDATE conversations

                SET updated_at = ?

                WHERE id = ?
            """, (
                now,
                conversation_id
            ))


    # ======================================
    # LOAD CONVERSATION MESSAGES
    # ======================================

    def get_messages(
        self,
        conversation_id,
        limit=None
    ):

        with self.connection() as conn:

            if limit is None:

                rows = conn.execute("""
                    SELECT *
                    FROM messages

                    WHERE conversation_id = ?

                    ORDER BY id ASC
                """, (
                    conversation_id,
                )).fetchall()

            else:

                limit = int(limit)

                if limit < 1:

                    raise ValueError(
                        "Limit must be positive."
                    )

                rows = conn.execute("""
                    SELECT *
                    FROM messages

                    WHERE conversation_id = ?

                    ORDER BY id DESC

                    LIMIT ?
                """, (
                    conversation_id,
                    limit
                )).fetchall()

                rows = list(reversed(rows))

            return [dict(row) for row in rows]


    # ======================================
    # SEARCH CHAT HISTORY
    # ======================================

    def search_messages(
        self,
        query,
        limit=30
    ):

        query = query.strip()

        if not query:

            return []

        with self.connection() as conn:

            rows = conn.execute("""
                SELECT
                    messages.*,
                    conversations.title
                        AS conversation_title

                FROM messages

                JOIN conversations

                ON messages.conversation_id
                    = conversations.id

                WHERE instr(
                    lower(messages.content),
                    lower(?)
                ) > 0

                ORDER BY messages.id DESC

                LIMIT ?
            """, (
                query,
                max(1, min(int(limit), 200))
            )).fetchall()

            return [dict(row) for row in rows]


    # ======================================
    # STORE LONG-TERM MEMORY
    # ======================================

    def add_memory(
        self,
        content,
        category="general",
        importance=5
    ):

        content = content.strip()

        category = category.strip().lower()

        if not content:

            raise ValueError(
                "Memory cannot be empty."
            )

        if not category:

            category = "general"

        importance = max(
            1,
            min(int(importance), 10)
        )

        now = current_time()

        with self.connection() as conn:

            conn.execute("""
                INSERT INTO memories (
                    category,
                    content,
                    importance,
                    created_at,
                    updated_at
                )

                VALUES (?, ?, ?, ?, ?)

                ON CONFLICT(category, content)

                DO UPDATE SET

                    importance = MAX(
                        memories.importance,
                        excluded.importance
                    ),

                    updated_at = excluded.updated_at
            """, (
                category,
                content,
                importance,
                now,
                now
            ))

            row = conn.execute("""
                SELECT id
                FROM memories

                WHERE category = ?
                    AND content = ?
            """, (
                category,
                content
            )).fetchone()

            return row["id"]


    # ======================================
    # RETRIEVE LONG-TERM MEMORIES
    # ======================================

    def get_memories(
        self,
        category=None
    ):

        with self.connection() as conn:

            if category is None:

                rows = conn.execute("""
                    SELECT *
                    FROM memories

                    ORDER BY
                        importance DESC,
                        updated_at DESC
                """).fetchall()

            else:

                rows = conn.execute("""
                    SELECT *
                    FROM memories

                    WHERE category = ?

                    ORDER BY
                        importance DESC,
                        updated_at DESC
                """, (
                    category.strip().lower(),
                )).fetchall()

            return [dict(row) for row in rows]


    # ======================================
    # SEARCH PERSONAL MEMORIES
    # ======================================

    def search_memories(
        self,
        query,
        limit=20
    ):

        query = query.strip()

        if not query:

            return []

        with self.connection() as conn:

            rows = conn.execute("""
                SELECT *
                FROM memories

                WHERE
                    instr(
                        lower(content),
                        lower(?)
                    ) > 0

                OR

                    instr(
                        lower(category),
                        lower(?)
                    ) > 0

                ORDER BY
                    importance DESC,
                    updated_at DESC

                LIMIT ?
            """, (
                query,
                query,
                max(1, min(int(limit), 200))
            )).fetchall()

            return [dict(row) for row in rows]


    # ======================================
    # EDIT PERSONAL MEMORY
    # ======================================

    def update_memory(
        self,
        memory_id,
        content,
        category="general",
        importance=5
    ):

        content = content.strip()

        if not content:

            raise ValueError(
                "Memory cannot be empty."
            )

        with self.connection() as conn:

            cursor = conn.execute("""
                UPDATE memories

                SET content = ?,
                    category = ?,
                    importance = ?,
                    updated_at = ?

                WHERE id = ?
            """, (
                content,
                category.strip().lower() or "general",
                max(1, min(int(importance), 10)),
                current_time(),
                memory_id
            ))

            return cursor.rowcount > 0


    # ======================================
    # FORGET PERSONAL MEMORY
    # ======================================

    def delete_memory(self, memory_id):

        with self.connection() as conn:

            cursor = conn.execute("""
                DELETE FROM memories

                WHERE id = ?
            """, (
                memory_id,
            ))

            return cursor.rowcount > 0


    # ======================================
    # MEMORY STATISTICS
    # ======================================

    def get_stats(self):

        with self.connection() as conn:

            conversations = conn.execute(
                "SELECT COUNT(*) FROM conversations"
            ).fetchone()[0]

            messages = conn.execute(
                "SELECT COUNT(*) FROM messages"
            ).fetchone()[0]

            memories = conn.execute(
                "SELECT COUNT(*) FROM memories"
            ).fetchone()[0]

            return {
                "conversations": conversations,
                "messages": messages,
                "memories": memories
            }
