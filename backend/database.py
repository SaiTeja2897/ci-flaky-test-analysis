"""
SQLite Database Layer for CI Flaky Test Analysis.
Provides connection management, schema initialization, and transactional operations.
"""
import sqlite3
import os
from pathlib import Path
from contextlib import contextmanager

DB_DIR = Path(__file__).resolve().parent.parent / "data"
DB_FILE = DB_DIR / "ci_flaky_analysis.db"

def get_db_path() -> Path:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    return DB_FILE

_initialized = False

@contextmanager
def get_db_connection():
    global _initialized
    db_path = get_db_path()
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    if not _initialized:
        init_db_tables(conn)
        _initialized = True
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db_tables(conn: sqlite3.Connection):
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS datasets (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        filename TEXT NOT NULL,
        is_demo INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        record_count INTEGER NOT NULL DEFAULT 0,
        platform_summary TEXT DEFAULT ''
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS test_executions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dataset_id TEXT NOT NULL,
        repository TEXT NOT NULL,
        platform TEXT NOT NULL,
        workflow TEXT NOT NULL,
        run_id TEXT NOT NULL,
        test_name TEXT NOT NULL,
        status TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        duration REAL DEFAULT 0.0,
        error_message TEXT DEFAULT '',
        commit_sha TEXT DEFAULT '',
        branch TEXT DEFAULT '',
        job_name TEXT DEFAULT '',
        retry_count INTEGER DEFAULT 0,
        deployment_status TEXT DEFAULT 'none',
        FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_exec_dataset_test 
    ON test_executions(dataset_id, repository, test_name);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_exec_run_id 
    ON test_executions(dataset_id, run_id);
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS flaky_analysis_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dataset_id TEXT NOT NULL,
        repository TEXT NOT NULL,
        platform TEXT NOT NULL,
        workflow TEXT NOT NULL,
        test_name TEXT NOT NULL,
        total_executions INTEGER NOT NULL,
        pass_count INTEGER NOT NULL,
        fail_count INTEGER NOT NULL,
        transitions INTEGER NOT NULL,
        flakiness_score REAL NOT NULL,
        is_flaky INTEGER NOT NULL DEFAULT 0,
        is_stable_fail INTEGER NOT NULL DEFAULT 0,
        root_cause TEXT NOT NULL DEFAULT 'Unknown',
        confidence TEXT NOT NULL DEFAULT 'Low',
        evidence TEXT DEFAULT '',
        FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_flaky_dataset 
    ON flaky_analysis_results(dataset_id);
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS analysis_config (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dataset_id TEXT NOT NULL,
        min_executions INTEGER NOT NULL DEFAULT 3,
        min_failure_rate REAL NOT NULL DEFAULT 0.05,
        min_transitions INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
    );
    """)

def init_db():
    """Create tables if they do not exist."""
    db_path = get_db_path()
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    try:
        init_db_tables(conn)
        conn.commit()
    finally:
        conn.close()

