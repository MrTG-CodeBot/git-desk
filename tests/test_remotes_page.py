import unittest
from unittest.mock import patch, MagicMock
import sys
from PySide6.QtWidgets import QApplication
from app.pages.remotes import RemotesPage
from app.git.commands import GitCommandResult

# Ensure QApplication is initialized once for tests
app = QApplication.instance()
if not app:
    app = QApplication([])

class TestRemotesPage(unittest.TestCase):
    def setUp(self):
        self.page = RemotesPage()

    def test_initial_state(self):
        self.assertIsNotNone(self.page.cmb_branch)
        self.assertTrue(self.page.cmb_branch.isEditable())

    @patch('app.git.engine.GitEngine.get_remotes')
    @patch('app.git.engine.GitEngine.get_branches')
    def test_refresh_remotes_populates_branches_and_defaults_to_main(self, mock_get_branches, mock_get_remotes):
        mock_get_remotes.return_value = [{"name": "origin", "url": "https://github.com/user/repo.git"}]
        mock_get_branches.return_value = [
            {"name": "main", "is_current": True, "is_remote": False},
            {"name": "feature-1", "is_current": False, "is_remote": False},
            {"name": "origin/main", "is_current": False, "is_remote": True}
        ]

        self.page.repo_path = "/dummy/repo"
        self.page.refresh_remotes()

        # Check items in combobox
        items = [self.page.cmb_branch.itemText(i) for i in range(self.page.cmb_branch.count())]
        self.assertIn("main", items)
        self.assertIn("feature-1", items)
        self.assertNotIn("origin/main", items) # Remote branches should be filtered out

        # Default should be main
        self.assertEqual(self.page.cmb_branch.currentText(), "main")

    @patch('app.git.engine.GitEngine.get_remotes')
    @patch('app.git.engine.GitEngine.get_branches')
    def test_refresh_remotes_defaults_to_main_even_if_not_present(self, mock_get_branches, mock_get_remotes):
        mock_get_remotes.return_value = [{"name": "origin", "url": "https://github.com/user/repo.git"}]
        mock_get_branches.return_value = [
            {"name": "feature-1", "is_current": True, "is_remote": False}
        ]

        self.page.repo_path = "/dummy/repo"
        self.page.refresh_remotes()

        items = [self.page.cmb_branch.itemText(i) for i in range(self.page.cmb_branch.count())]
        self.assertIn("main", items)
        self.assertIn("feature-1", items)
        self.assertEqual(self.page.cmb_branch.currentText(), "main")

    @patch('app.git.engine.GitEngine.get_remotes')
    @patch('app.git.engine.GitEngine.get_branches')
    def test_refresh_remotes_preserves_custom_selection(self, mock_get_branches, mock_get_remotes):
        mock_get_remotes.return_value = [{"name": "origin", "url": "https://github.com/user/repo.git"}]
        mock_get_branches.return_value = [
            {"name": "main", "is_current": True, "is_remote": False},
            {"name": "feature-1", "is_current": False, "is_remote": False}
        ]

        self.page.repo_path = "/dummy/repo"
        self.page.refresh_remotes()
        
        # User changes selection
        self.page.cmb_branch.setCurrentText("feature-1")
        
        # Refresh again
        self.page.refresh_remotes()
        self.assertEqual(self.page.cmb_branch.currentText(), "feature-1")

    @patch('app.git.engine.GitEngine.get_remotes')
    @patch('app.workers.git_worker.GitWorker.run_async')
    def test_run_push_uses_selected_branch(self, mock_run_async, mock_get_remotes):
        mock_get_remotes.return_value = [{"name": "origin", "url": "https://github.com/user/repo.git"}]
        
        self.page.repo_path = "/dummy/repo"
        self.page.cmb_branch.setCurrentText("custom-branch")
        
        self.page.run_push()
        
        # Ensure run_async was called with 'custom-branch' as the branch parameter
        mock_run_async.assert_called_once()
        args = mock_run_async.call_args[0]
        self.assertEqual(args[2], "/dummy/repo")
        self.assertEqual(args[3], "origin")
        self.assertEqual(args[4], "custom-branch")

if __name__ == "__main__":
    unittest.main()
