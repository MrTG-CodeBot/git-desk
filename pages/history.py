from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QSplitter, 
                               QLineEdit, QComboBox, QPushButton, QLabel, QListWidget, QListWidgetItem)
from PySide6.QtCore import Qt, Signal
from app.widgets.branch_tree import BranchTreeWidget
from app.widgets.diff_viewer import DiffViewer
from app.git.engine import GitEngine
from app.git.commands import execute_git_cmd
from app.core.logger import logger
import os

class HistoryPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.repo_path = ""
        self.selected_commit_hash = ""
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Header Filter Bar
        filters_layout = QHBoxLayout()
        filters_layout.setSpacing(10)

        self.lbl_title = QLabel("History")
        self.lbl_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff;")
        filters_layout.addWidget(self.lbl_title)
        filters_layout.addStretch()

        # Branch switcher filter
        self.cmb_branches = QComboBox()
        self.cmb_branches.setFixedWidth(160)
        self.cmb_branches.currentIndexChanged.connect(self.on_branch_filter_changed)
        filters_layout.addWidget(self.cmb_branches)

        # Search bar
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Search commits by message...")
        self.txt_search.setFixedWidth(200)
        self.txt_search.returnPressed.connect(self.refresh_history)
        filters_layout.addWidget(self.txt_search)

        self.btn_search = QPushButton("Filter")
        self.btn_search.clicked.connect(self.refresh_history)
        filters_layout.addWidget(self.btn_search)

        layout.addLayout(filters_layout)

        # Splitter: Top is the commit log table, Bottom is the detail pane
        self.splitter = QSplitter(Qt.Vertical)

        # 1. Commit Log Table (BranchTreeWidget)
        self.branch_tree = BranchTreeWidget()
        self.branch_tree.table.itemSelectionChanged.connect(self.on_commit_selected)
        self.splitter.addWidget(self.branch_tree)

        # 2. Bottom Details Panel
        details_widget = QWidget()
        details_layout = QVBoxLayout(details_widget)
        details_layout.setContentsMargins(0, 5, 0, 0)
        details_layout.setSpacing(5)

        lbl_details_sec = QLabel("COMMIT DETAILS")
        lbl_details_sec.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        details_layout.addWidget(lbl_details_sec)

        # Horizontal Splitter for modified files and diff
        details_splitter = QSplitter(Qt.Horizontal)

        # Left: Modified Files List
        self.lst_files = QListWidget()
        self.lst_files.setStyleSheet("QListWidget { background-color: #1d1e22; border-radius: 6px; }")
        self.lst_files.itemClicked.connect(self.on_file_clicked)
        details_splitter.addWidget(self.lst_files)

        # Right: Diff Viewer
        self.diff_viewer = DiffViewer()
        details_splitter.addWidget(self.diff_viewer)

        # Set ratio: 200px file list, 600px diff viewer
        details_splitter.setSizes([200, 600])

        details_layout.addWidget(details_splitter)
        self.splitter.addWidget(details_widget)

        # Set main splitter sizes: 3/5 top table, 2/5 bottom detail
        self.splitter.setSizes([400, 250])
        layout.addWidget(self.splitter)

    def load_repository(self, repo_path: str):
        self.repo_path = repo_path
        self.populate_branch_filter()
        self.refresh_history()

    def populate_branch_filter(self):
        """Populates the branch list dropdown selector."""
        if not self.repo_path:
            return
        
        self.cmb_branches.blockSignals(True)
        self.cmb_branches.clear()
        self.cmb_branches.addItem("All Branches", None)

        try:
            branches = GitEngine.get_branches(self.repo_path)
            for br in branches:
                # Add local branches
                if not br["is_remote"]:
                    prefix = "*" if br["is_current"] else ""
                    self.cmb_branches.addItem(f"{prefix} {br['name']}", br["name"])
                    if br["is_current"]:
                        # Select active branch by default
                        self.cmb_branches.setCurrentIndex(self.cmb_branches.count() - 1)
        except Exception as e:
            logger.error(f"Failed to populate branch filters: {e}")
            
        self.cmb_branches.blockSignals(False)

    def on_branch_filter_changed(self):
        self.refresh_history()

    def refresh_history(self):
        """Reloads commits with current search text and branch filters."""
        if not self.repo_path:
            return

        search_query = self.txt_search.text().strip() or None
        
        # Get selected branch parameter
        branch_idx = self.cmb_branches.currentIndex()
        branch_name = None
        if branch_idx > 0:
            branch_name = self.cmb_branches.itemData(branch_idx)

        try:
            commits = GitEngine.get_history(self.repo_path, branch=branch_name, search=search_query)
            self.branch_tree.set_commits(commits)
            self.lst_files.clear()
            self.diff_viewer.set_diff("", "")
        except Exception as e:
            logger.error(f"Failed to query history log: {e}")

    def on_commit_selected(self):
        """Invoked when user selects a row in the commit log grid."""
        selected_ranges = self.branch_tree.table.selectedRanges()
        if not selected_ranges:
            return
            
        row = selected_ranges[0].topRow()
        commits = self.branch_tree.delegate.commits_data
        if row >= len(commits):
            return
            
        commit = commits[row]
        commit_hash = commit["hash"]
        self.selected_commit_hash = commit_hash

        # Query files modified in this commit using git diff-tree
        # command: git diff-tree --no-commit-id --name-status -r HASH
        try:
            self.lst_files.clear()
            self.diff_viewer.set_diff("", "")
            
            res = execute_git_cmd(["diff-tree", "--no-commit-id", "--name-status", "-r", commit_hash], cwd=self.repo_path, log_to_db=False)
            if res.is_success():
                lines = res.stdout.splitlines()
                for line in lines:
                    parts = line.split(maxsplit=1)
                    if len(parts) >= 2:
                        status, filepath = parts[0], parts[1]
                        item_text = f"[{status}] {filepath}"
                        item = QListWidgetItem(item_text)
                        # Save file path as custom item user role
                        item.setData(Qt.UserRole, filepath)
                        self.lst_files.addItem(item)
        except Exception as e:
            logger.error(f"Failed to load commit details files: {e}")

    def on_file_clicked(self, item):
        """Displays diff viewer for modified file in selected historical commit."""
        filepath = item.data(Qt.UserRole)
        if not filepath or not self.selected_commit_hash:
            return

        try:
            # Get changes introduced in this commit relative to parent
            diff_text = GitEngine.get_diff(self.repo_path, filepath, commit_hash=self.selected_commit_hash)
            self.diff_viewer.set_diff(filepath, diff_text)
        except Exception as e:
            logger.error(f"Failed to load historical diff: {e}")
            self.diff_viewer.set_diff(filepath, f"Error: {e}")
