import unittest
import sqlite3
import os
import shutil
from pathlib import Path

# Set up test database environment before importing configs
os.environ["GITSPHERE_TEST"] = "1"

from app.core.config import config
from app.core.db import (init_db, get_connection, add_repository, 
                         get_repositories, set_preference, get_preference, 
                         add_developer_log, get_developer_logs)

class TestDatabaseSubsystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Override DB path for testing to a temporary database file
        cls.test_db_path = Path("./test_gitsphere.db").resolve()
        config.DB_PATH = cls.test_db_path
        init_db()

    @classmethod
    def tearDownClass(cls):
        # Clean up database file
        if cls.test_db_path.exists():
            try:
                os.remove(cls.test_db_path)
            except OSError:
                pass

    def test_repository_tracking(self):
        # Test adding repository tracking paths
        p1 = str(Path("/path/to/test1").resolve().as_posix())
        p2 = str(Path("/path/to/test2").resolve().as_posix())
        add_repository("TestRepo1", p1)
        add_repository("TestRepo2", p2)
        
        repos = get_repositories()
        self.assertTrue(len(repos) >= 2)
        
        # Verify normalization and paths matches
        matched = False
        for r in repos:
            if r["name"] == "TestRepo1":
                self.assertEqual(r["path"], p1)
                matched = True
        self.assertTrue(matched)

    def test_preferences_key_value(self):
        # Test saving and reading settings preferences keys
        set_preference("test_key", "test_val_123")
        val = get_preference("test_key")
        self.assertEqual(val, "test_val_123")
        
        # Non-existent fallback
        val_none = get_preference("nonexistent_key", "fallback")
        self.assertEqual(val_none, "fallback")

    def test_developer_logs_insertion(self):
        # Test developer mode tracking logs table
        add_developer_log(
            command="git status",
            cwd="/cwd/path",
            duration=0.015,
            exit_code=0,
            stdout="staged files",
            stderr=""
        )
        
        logs = get_developer_logs(limit=5)
        self.assertTrue(len(logs) >= 1)
        self.assertEqual(logs[0]["command"], "git status")
        self.assertEqual(logs[0]["exit_code"], 0)
        self.assertEqual(logs[0]["duration"], 0.015)

if __name__ == "__main__":
    unittest.main()
