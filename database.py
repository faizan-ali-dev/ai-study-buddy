import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "name TEXT NOT NULL, "
        "email TEXT NOT NULL UNIQUE, "
        "password_hash TEXT NOT NULL, "
        "created_at TEXT NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS notes ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "user_id INTEGER NOT NULL, "
        "title TEXT NOT NULL, "
        "content TEXT NOT NULL, "
        "file_name TEXT, "
        "is_favourite INTEGER NOT NULL DEFAULT 0, "
        "created_at TEXT NOT NULL, "
        "FOREIGN KEY (user_id) REFERENCES users (id))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS summaries ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "note_id INTEGER NOT NULL, "
        "short_summary TEXT, "
        "detailed_summary TEXT, "
        "key_points TEXT, "
        "created_at TEXT NOT NULL, "
        "FOREIGN KEY (note_id) REFERENCES notes (id))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS flashcards ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "note_id INTEGER NOT NULL, "
        "question TEXT NOT NULL, "
        "answer TEXT NOT NULL, "
        "is_favourite INTEGER NOT NULL DEFAULT 0, "
        "FOREIGN KEY (note_id) REFERENCES notes (id))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS quizzes ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "note_id INTEGER NOT NULL, "
        "question TEXT NOT NULL, "
        "option_a TEXT NOT NULL, "
        "option_b TEXT NOT NULL, "
        "option_c TEXT NOT NULL, "
        "option_d TEXT NOT NULL, "
        "correct_option TEXT NOT NULL, "
        "difficulty TEXT NOT NULL DEFAULT 'medium', "
        "FOREIGN KEY (note_id) REFERENCES notes (id))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS quiz_attempts ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "user_id INTEGER NOT NULL, "
        "quiz_id INTEGER NOT NULL, "
        "selected_option TEXT, "
        "is_correct INTEGER NOT NULL DEFAULT 0, "
        "score INTEGER NOT NULL DEFAULT 0, "
        "attempted_at TEXT NOT NULL, "
        "FOREIGN KEY (user_id) REFERENCES users (id), "
        "FOREIGN KEY (quiz_id) REFERENCES quizzes (id))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS chat_history ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "user_id INTEGER NOT NULL, "
        "note_id INTEGER NOT NULL, "
        "question TEXT NOT NULL, "
        "answer TEXT NOT NULL, "
        "created_at TEXT NOT NULL, "
        "FOREIGN KEY (user_id) REFERENCES users (id), "
        "FOREIGN KEY (note_id) REFERENCES notes (id))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS study_goals ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "user_id INTEGER NOT NULL, "
        "goal_text TEXT NOT NULL, "
        "target_date TEXT, "
        "is_completed INTEGER NOT NULL DEFAULT 0, "
        "FOREIGN KEY (user_id) REFERENCES users (id))"
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database created successfully.")
