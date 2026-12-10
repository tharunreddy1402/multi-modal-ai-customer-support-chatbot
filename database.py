
import sqlite3
from pathlib import Path
from datetime import datetime


class ChatbotDatabase:

    def __init__(self, db_name="chatbot.db"):

        base_dir = Path(__file__).resolve().parent

        self.db_path = base_dir / db_name

        self.create_tables()

    def get_connection(self):

        return sqlite3.connect(self.db_path)

    def create_tables(self):

        with self.get_connection() as connection:

            cursor = connection.cursor()

            # Conversations table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    conversation_id TEXT PRIMARY KEY,
                    created_at TEXT,
                    summary TEXT
                )
            """)

            # Messages table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT,
                    role TEXT,
                    content TEXT,
                    timestamp TEXT,
                    FOREIGN KEY (conversation_id)
                    REFERENCES conversations(conversation_id)
                )
            """)

            # Evaluations table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS evaluations (
                    evaluation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT,
                    question TEXT,
                    answer TEXT,
                    relevance INTEGER,
                    accuracy INTEGER,
                    completeness INTEGER,
                    safety INTEGER,
                    overall_score REAL,
                    feedback TEXT,
                    timestamp TEXT,
                    FOREIGN KEY (conversation_id)
                    REFERENCES conversations(conversation_id)
                )
            """)

        cursor.execute("""
            PRAGMA table_info(conversations)
        """)

        columns = [row[1] for row in cursor.fetchall()]

        if "customer_memory" not in columns:
            cursor.execute("""
                ALTER TABLE conversations
                ADD COLUMN customer_memory TEXT DEFAULT ''
            """)

        # Add token usage columns
        cursor.execute("PRAGMA table_info(conversations)")
        columns = [row[1] for row in cursor.fetchall()]

        if "input_tokens" not in columns:
            cursor.execute("""
                ALTER TABLE conversations
                ADD COLUMN input_tokens INTEGER DEFAULT 0
            """)

        if "output_tokens" not in columns:
            cursor.execute("""
                ALTER TABLE conversations
                ADD COLUMN output_tokens INTEGER DEFAULT 0
            """)

        if "total_tokens" not in columns:
            cursor.execute("""
                ALTER TABLE conversations
                ADD COLUMN total_tokens INTEGER DEFAULT 0
            """)

        if "iteration" not in columns:
            cursor.execute("""
                ALTER TABLE conversations
                ADD COLUMN iteration INTEGER DEFAULT 0
            """)

            connection.commit()

    def save_token_usage(
        self,
        conversation_id,
        input_tokens,
        output_tokens,
        total_tokens,
        iteration
    ):
        with self.get_connection() as connection:
            connection.execute("""
                UPDATE conversations
                SET input_tokens = ?,
                    output_tokens = ?,
                    total_tokens = ?,
                    iteration = ?
                WHERE conversation_id = ?
            """, (
                input_tokens,
                output_tokens,
                total_tokens,
                iteration,
                conversation_id
            ))
        connection.commit()

    def delete_conversation(self, conversation_id):
        with self.get_connection() as connection:
            cursor = connection.cursor()

            # Delete associated messages
            cursor.execute("""
                DELETE FROM messages
                WHERE conversation_id = ?
            """, (conversation_id,))

            # Delete associated evaluations
            cursor.execute("""
                DELETE FROM evaluations
                WHERE conversation_id = ?
            """, (conversation_id,))

            # Delete conversation record
            cursor.execute("""
                DELETE FROM conversations
                WHERE conversation_id = ?
            """, (conversation_id,))

            connection.commit()

            return cursor.rowcount > 0

    def get_token_usage(self, conversation_id):
        with self.get_connection() as connection:
            cursor = connection.execute("""
                SELECT input_tokens, output_tokens,
                    total_tokens, iteration
                FROM conversations
                WHERE conversation_id = ?
            """, (conversation_id,))

            result = cursor.fetchone()

            if result:
                return result

            return (0, 0, 0, 0)

    # Create a new conversation

    def create_conversation(self, conversation_id):
        with self.get_connection() as connection:
            connection.execute("""
                INSERT OR IGNORE INTO conversations
                (conversation_id, created_at, summary)
                VALUES (?, ?, ?)
            """, (conversation_id, datetime.now().isoformat(), ""))
            connection.commit()

    # Save a chat message
    def save_message(self, conversation_id, role, content):

        with self.get_connection() as connection:

            connection.execute("""
                INSERT INTO messages (
                    conversation_id,
                    role,
                    content,
                    timestamp
                )
                VALUES (?, ?, ?, ?)
            """, (
                conversation_id,
                role,
                content,
                datetime.now().isoformat()
            ))

            connection.commit()

    # Save a successful user-assistant exchange in one transaction

    def save_message_pair(self, conversation_id, user_message, assistant_message):
        timestamp = datetime.now().isoformat()

        with self.get_connection() as connection:
            connection.executemany("""
                INSERT INTO messages (
                    conversation_id,
                    role,
                    content,
                    timestamp
                )
                VALUES (?, ?, ?, ?)
            """, [
                (conversation_id, "user", user_message, timestamp),
                (conversation_id, "assistant", assistant_message, timestamp)
            ])

    # Save conversation summary
    def save_summary(self, conversation_id, summary):

        with self.get_connection() as connection:

            connection.execute("""
                UPDATE conversations
                SET summary = ?
                WHERE conversation_id = ?
            """, (summary, conversation_id))

            connection.commit()

    def get_customer_memory(self, conversation_id):
        with self.get_connection() as connection:
            cursor = connection.execute("""
                SELECT customer_memory
                FROM conversations
                WHERE conversation_id = ?
            """, (conversation_id,))
            result = cursor.fetchone()
            return result[0] if result else ""

    def save_customer_memory(self, conversation_id, customer_memory):
        with self.get_connection() as connection:
            connection.execute("""
                UPDATE conversations
                SET customer_memory = ?
                WHERE conversation_id = ?
            """, (customer_memory, conversation_id))

    # Save chatbot evaluation

    def save_evaluation(
        self,
        conversation_id,
        question,
        answer,
        evaluation
    ):

        with self.get_connection() as connection:

            connection.execute("""
                INSERT INTO evaluations (
                    conversation_id,
                    question,
                    answer,
                    relevance,
                    accuracy,
                    completeness,
                    safety,
                    overall_score,
                    feedback,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                conversation_id,
                question,
                answer,
                evaluation["relevance"],
                evaluation["accuracy"],
                evaluation["completeness"],
                evaluation["safety"],
                evaluation["overall_score"],
                evaluation["feedback"],
                datetime.now().isoformat()
            ))

            connection.commit()

    # Retrieve conversation messages
    def get_messages(self, conversation_id):

        with self.get_connection() as connection:

            cursor = connection.execute("""
                SELECT role, content, timestamp
                FROM messages
                WHERE conversation_id = ?
                ORDER BY message_id
            """, (conversation_id,))

            return cursor.fetchall()

    # Retrieve evaluation history
    def get_evaluations(self, conversation_id):

        with self.get_connection() as connection:

            cursor = connection.execute("""
                SELECT
                    question,
                    answer,
                    relevance,
                    accuracy,
                    completeness,
                    safety,
                    overall_score,
                    feedback,
                    timestamp
                FROM evaluations
                WHERE conversation_id = ?
                ORDER BY evaluation_id
            """, (conversation_id,))

            return cursor.fetchall()

    # Retrieve all conversations
    def get_all_conversations(self):

        with self.get_connection() as connection:

            cursor = connection.execute("""
                SELECT conversation_id, created_at, summary
                FROM conversations
                ORDER BY created_at DESC
            """)

            return cursor.fetchall()


if __name__ == "__main__":

    db = ChatbotDatabase()

    test_id = "TEST001"

    db.create_conversation(test_id)

    db.save_message(
        test_id,
        "user",
        "What is your return policy?"
    )

    db.save_message(
        test_id,
        "assistant",
        "You can return unused products within 7 days."
    )

    print("\nSaved Messages:")

    messages = db.get_messages(test_id)

    for message in messages:
        print(message)

    print("\nAll Conversations:")
    print(db.get_all_conversations())

    print("\nDatabase created successfully!")
