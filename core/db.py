import sqlite3
import datetime
from pathlib import Path
from app.core.config import config
from app.core.logger import logger

def get_connection():
    """Establishes and returns a connection to the SQLite database."""
    conn = sqlite3.connect(str(config.DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes database tables if they do not exist."""
    logger.info("Initializing database...")
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # 1. Repositories table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS repositories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                path TEXT UNIQUE NOT NULL,
                is_favorite INTEGER DEFAULT 0,
                is_pinned INTEGER DEFAULT 0,
                last_opened TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 2. Developer logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS developer_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                command TEXT NOT NULL,
                cwd TEXT NOT NULL,
                duration REAL NOT NULL,
                exit_code INTEGER NOT NULL,
                stdout TEXT,
                stderr TEXT
            )
        """)
        
        # 3. Preferences table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        
        # 4. Commit Templates table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS commit_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                template TEXT NOT NULL
            )
        """)
        
        conn.commit()
    logger.info("Database initialized successfully.")

# --- Database helpers for UI and core engines ---

def add_repository(name: str, path: str):
    """Adds a new repository path or updates the last_opened time if it already exists."""
    normalized_path = str(Path(path).resolve().as_posix())
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO repositories (name, path, last_opened)
            VALUES (?, ?, ?)
            ON CONFLICT(path) DO UPDATE SET last_opened = excluded.last_opened
        """, (name, normalized_path, datetime.datetime.now()))
        conn.commit()

def get_repositories():
    """Retrieves all tracked repositories sorted by last_opened descending."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM repositories ORDER BY last_opened DESC")
        return [dict(row) for row in cursor.fetchall()]

def update_repository_flags(repo_id: int, is_favorite: bool, is_pinned: bool):
    """Updates favorite and pinned states for a given repository."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE repositories
            SET is_favorite = ?, is_pinned = ?
            WHERE id = ?
        """, (1 if is_favorite else 0, 1 if is_pinned else 0, repo_id))
        conn.commit()

def delete_repository(repo_id: int):
    """Deletes a repository from tracked list."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM repositories WHERE id = ?", (repo_id,))
        conn.commit()

def add_developer_log(command: str, cwd: str, duration: float, exit_code: int, stdout: str, stderr: str):
    """Logs a Git command execution details."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO developer_logs (command, cwd, duration, exit_code, stdout, stderr, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (command, cwd, duration, exit_code, stdout, stderr, datetime.datetime.now()))
        conn.commit()

def get_developer_logs(limit: int = 100):
    """Retrieves executed Git commands log history."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM developer_logs ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]

def set_preference(key: str, value: str):
    """Sets a global preference value."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO preferences (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """, (key, value))
        conn.commit()

def get_preference(key: str, default: str = None) -> str:
    """Retrieves a global preference value."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM preferences WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row[0] if row else default
        
def get_all_preferences() -> dict:
    """Retrieves all global preferences as a key-value dictionary."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM preferences")
        return {row['key']: row['value'] for row in cursor.fetchall()}
