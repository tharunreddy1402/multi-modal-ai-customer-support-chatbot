
import sqlite3
from pathlib import Path

db_path = Path(__file__).resolve().parent / "chatbot.db"

connection = sqlite3.connect(db_path)
cursor = connection.cursor()

for table in ["conversations", "messages", "evaluations"]:
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]
    print(f"{table}: {count} records")

print("\nSaved conversations:")
cursor.execute("SELECT conversation_id, created_at FROM conversations")
for row in cursor.fetchall():
    print(row)

connection.close()
