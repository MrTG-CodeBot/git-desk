import unittest
import os
import shutil
import tempfile
from pathlib import Path

from app.git.engine import GitEngine
from app.git.commands import execute_git_cmd

class TestGitEngineSubsystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = Path("./test_gitsphere_git.db").resolve()
        from app.core.config import config
        from app.core.db import init_db
        config.DB_PATH = cls.test_db_path
        init_db()

    @classmethod
    def tearDownClass(cls):
        if cls.test_db_path.exists():
            try:
                os.remove(cls.test_db_path)
            except OSError:
                pass

    def setUp(self):
        # Create a temporary repository directory inside workspace for unit testing
        self.test_dir = tempfile.mkdtemp(prefix="gitsphere_test_repo_")
        self.repo_path = str(Path(self.test_dir).resolve())

    def tearDown(self):
        # Clean up files and folders
        try:
            shutil.rmtree(self.test_dir)
        except OSError:
            pass

    def test_repository_initialization(self):
        # Test git init
        res = GitEngine.init_repository(self.repo_path)
        self.assertTrue(res.is_success())
        self.assertTrue(os.path.exists(os.path.join(self.repo_path, ".git")))

    def test_working_tree_status_parsing(self):
        # Initialize
        GitEngine.init_repository(self.repo_path)
        
        # Configure local dummy credentials to ensure commit actions succeed on testing environments
        execute_git_cmd(["config", "user.name", "TestUser"], cwd=self.repo_path, log_to_db=False)
        execute_git_cmd(["config", "user.email", "test@user.com"], cwd=self.repo_path, log_to_db=False)

        # Create modifications
        test_file = os.path.join(self.repo_path, "sample.txt")
        with open(test_file, "w") as f:
            f.write("Line 1 of sample file.\n")

        # Test Status indicates untracked file
        status = GitEngine.get_status(self.repo_path)
        self.assertTrue(any(f["path"] == "sample.txt" for f in status["untracked"]))

        # Stage file
        stage_res = GitEngine.stage_files(self.repo_path, ["sample.txt"])
        self.assertTrue(stage_res.is_success())

        # Test Status shows staged modifications
        status = GitEngine.get_status(self.repo_path)
        self.assertTrue(any(f["path"] == "sample.txt" for f in status["staged"]))

        # Commit file
        commit_res = GitEngine.commit(self.repo_path, "Initial Commit")
        self.assertTrue(commit_res.is_success())

        # Test Status shows clean working tree
        status = GitEngine.get_status(self.repo_path)
        self.assertEqual(len(status["staged"]), 0)
        self.assertEqual(len(status["unstaged"]), 0)
        self.assertEqual(len(status["untracked"]), 0)

        # Test history query details
        history = GitEngine.get_history(self.repo_path)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["subject"], "Initial Commit")
        self.assertEqual(history[0]["author"], "TestUser")

if __name__ == "__main__":
    unittest.main()
