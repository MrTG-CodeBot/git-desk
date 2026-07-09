from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QSplitter, 
                               QTreeWidget, QTreeWidgetItem, QPushButton, QLineEdit, 
                               QTextEdit, QCheckBox, QLabel, QComboBox, QMessageBox)
from PySide6.QtCore import Qt, Signal
from app.git.engine import GitEngine
from app.widgets.diff_viewer import DiffViewer
from app.core.logger import logger
from app.core.db import get_preference
from app.ai.assistant import AIAssistant
import os

class WorkingTreePage(QWidget):
    # Signal emitted when a commit is successfully created
    commit_created = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.repo_path = ""
        self.selected_file_path = ""
        self.selected_file_staged = False
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # Header Title
        title_lbl = QLabel("Working Tree")
        title_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff;")
        main_layout.addWidget(title_lbl)

        # Horizontal Splitter dividing file list and diff viewer
        splitter = QSplitter(Qt.Horizontal)
        
        # Left Panel (File Status + Commit Form)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        # Bulk Actions
        bulk_layout = QHBoxLayout()
        self.btn_stage_all = QPushButton("Stage All")
        self.btn_unstage_all = QPushButton("Unstage All")
        self.btn_refresh = QPushButton("Refresh Status")
        bulk_layout.addWidget(self.btn_stage_all)
        bulk_layout.addWidget(self.btn_unstage_all)
        bulk_layout.addWidget(self.btn_refresh)
        left_layout.addLayout(bulk_layout)

        # Files Tree List
        self.tree_files = QTreeWidget()
        self.tree_files.setHeaderLabels(["Status", "File"])
        self.tree_files.setColumnWidth(0, 80)
        self.tree_files.setStyleSheet("QTreeView { background-color: #1d1e22; border-radius: 6px; }")
        left_layout.addWidget(self.tree_files)

        # Commit Manager Frame
        commit_frame = QWidget()
        commit_frame.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 6px; padding: 5px;")
        commit_layout = QVBoxLayout(commit_frame)
        commit_layout.setSpacing(8)

        lbl_commit_section = QLabel("COMMIT CHANGES")
        lbl_commit_section.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        commit_layout.addWidget(lbl_commit_section)

        # Title / Summary input
        self.txt_summary = QLineEdit()
        self.txt_summary.setPlaceholderText("Commit Summary (required)")
        commit_layout.addWidget(self.txt_summary)

        # Body / Description input
        self.txt_description = QTextEdit()
        self.txt_description.setPlaceholderText("Detailed description (optional)...")
        self.txt_description.setFixedHeight(60)
        commit_layout.addWidget(self.txt_description)

        # Co-authors overrides
        self.txt_coauthors = QLineEdit()
        self.txt_coauthors.setPlaceholderText("Co-authors (e.g. John Doe <john@doe.com>)")
        commit_layout.addWidget(self.txt_coauthors)

        # Action Buttons for commit & AI help
        commit_actions = QHBoxLayout()
        self.chk_amend = QCheckBox("Amend")
        
        self.btn_ai_gen = QPushButton("AI Generate")
        self.btn_ai_gen.setStyleSheet("background-color: #1a4f32; border-color: #267a4e;")
        
        self.btn_commit = QPushButton("Commit")
        self.btn_commit.setObjectName("primaryButton")
        self.btn_commit.setFixedWidth(100)

        commit_actions.addWidget(self.chk_amend)
        commit_actions.addStretch()
        commit_actions.addWidget(self.btn_ai_gen)
        commit_actions.addWidget(self.btn_commit)
        commit_layout.addLayout(commit_actions)
        
        left_layout.addWidget(commit_frame)

        # Right Panel (Diff Viewer)
        self.diff_viewer = DiffViewer()

        splitter.addWidget(left_widget)
        splitter.addWidget(self.diff_viewer)
        
        # Give more space to diff viewer (3/4 of width)
        splitter.setSizes([300, 700])
        main_layout.addWidget(splitter)

        # Event bindings
        self.btn_refresh.clicked.connect(self.refresh_status)
        self.btn_stage_all.clicked.connect(self.stage_all)
        self.btn_unstage_all.clicked.connect(self.unstage_all)
        self.btn_commit.clicked.connect(self.perform_commit)
        self.btn_ai_gen.clicked.connect(self.generate_ai_commit_msg)
        self.tree_files.itemClicked.connect(self.on_file_selected)
        self.tree_files.itemChanged.connect(self.on_checkbox_toggled)

    def load_repository(self, repo_path: str):
        """Loads and updates working tree statuses for target repository."""
        self.repo_path = repo_path
        self.refresh_status()

    def refresh_status(self):
        """Fetches files statuses and repopulates list."""
        if not self.repo_path:
            return
            
        self.tree_files.blockSignals(True)
        try:
            self.tree_files.clear()
            self.selected_file_path = ""
            self.diff_viewer.set_diff("", "")

            # Get status dictionary
            status_dict = GitEngine.get_status(self.repo_path)
            
            # Populate files
            self.add_status_group("Staged", status_dict["staged"], is_staged=True)
            self.add_status_group("Unstaged", status_dict["unstaged"], is_staged=False)
            self.add_status_group("Untracked", status_dict["untracked"], is_staged=False)
            self.add_status_group("Conflicts", status_dict["conflicts"], is_staged=False)

            self.tree_files.expandAll()
        finally:
            self.tree_files.blockSignals(False)

    def add_status_group(self, group_name: str, files: list, is_staged: bool):
        """Adds group category tree nodes."""
        if not files:
            return
            
        parent = QTreeWidgetItem(self.tree_files)
        parent.setText(0, group_name)
        parent.setFlags(parent.flags() & ~Qt.ItemIsUserCheckable)
        
        # Configure counts in category headers
        parent.setText(1, f"({len(files)} files)")

        for f in files:
            child = QTreeWidgetItem(parent)
            child.setText(0, f["status"])
            child.setText(1, f["path"])
            
            # Set checkbox
            child.setCheckState(0, Qt.Checked if is_staged else Qt.Unchecked)
            child.setFlags(child.flags() | Qt.ItemIsUserCheckable)
            
            # Store custom user data parameters (file path & stage state)
            child.setData(0, Qt.UserRole, f["path"])
            child.setData(1, Qt.UserRole, is_staged)

    def on_file_selected(self, item, column):
        """Invoked when file item clicked, shows diff."""
        file_path = item.data(0, Qt.UserRole)
        is_staged = item.data(1, Qt.UserRole)
        
        if not file_path:
            return # Category header node clicked

        self.selected_file_path = file_path
        self.selected_file_staged = is_staged
        
        # Get diff text
        try:
            diff_content = GitEngine.get_diff(self.repo_path, file_path, staged=is_staged)
            self.diff_viewer.set_diff(file_path, diff_content)
        except Exception as e:
            logger.error(f"Failed to read diff: {e}")
            self.diff_viewer.set_diff(file_path, f"Error loading diff: {e}")

    def on_checkbox_toggled(self, item, column):
        """Handles checkbox updates and stages/unstages immediately."""
        # Prevent triggering during programmatic status reloads
        if column != 0:
            return
            
        file_path = item.data(0, Qt.UserRole)
        if not file_path:
            return

        is_staged = item.data(1, Qt.UserRole)
        checked = item.checkState(0) == Qt.Checked

        # If checked state does not match index status, sync with git
        if checked != is_staged:
            try:
                if checked:
                    # Stage file
                    GitEngine.stage_files(self.repo_path, [file_path])
                else:
                    # Unstage file
                    GitEngine.unstage_files(self.repo_path, [file_path])
                
                # Dynamic status reload to update items
                # We use QTimer or immediate reload. Immediate reload is safe here.
                self.refresh_status()
            except Exception as e:
                logger.error(f"Failed to toggle staging state: {e}")

    def stage_all(self):
        """Stages all working directory modifications."""
        if not self.repo_path:
            return
        try:
            GitEngine.stage_files(self.repo_path, ["."])
            self.refresh_status()
        except Exception as e:
            logger.error(f"Stage all failed: {e}")

    def unstage_all(self):
        """Unstages all modifications."""
        if not self.repo_path:
            return
        try:
            GitEngine.unstage_files(self.repo_path, ["."])
            self.refresh_status()
        except Exception as e:
            logger.error(f"Unstage all failed: {e}")

    def perform_commit(self):
        """Creates git commit."""
        if not self.repo_path:
            return
            
        summary = self.txt_summary.text().strip()
        if not summary:
            QMessageBox.warning(self, "Commit Failed", "Commit summary title is required.")
            return

        description = self.txt_description.toPlainText().strip()
        coauthors = self.txt_coauthors.text().strip()
        co_authors_list = [coauthors] if coauthors else None
        amend = self.chk_amend.isChecked()

        try:
            # Build full message
            msg = summary
            if description:
                msg += "\n\n" + description

            res = GitEngine.commit(self.repo_path, msg, co_authors=co_authors_list, amend=amend)
            if res.is_success():
                self.txt_summary.clear()
                self.txt_description.clear()
                self.txt_coauthors.clear()
                self.chk_amend.setChecked(False)
                self.refresh_status()
                self.commit_created.emit()
                QMessageBox.information(self, "Commit Successful", "Commit created successfully.")
            else:
                QMessageBox.critical(self, "Commit Failed", f"Git commit failed:\n{res.stderr}")
        except Exception as e:
            logger.error(f"Commit operation failed: {e}")
            QMessageBox.critical(self, "Commit Error", f"Failed to commit changes: {e}")

    def generate_ai_commit_msg(self):
        """Generates commit message using active staged differences diff log."""
        if not self.repo_path:
            return
            
        # Get full staged diff list
        try:
            # Check if there are staged changes
            staged_res = execute_git_cmd(["diff", "--cached", "--name-only"], cwd=self.repo_path, log_to_db=False)
            if not staged_res.stdout.strip():
                QMessageBox.warning(self, "No Staged Changes", "Please stage some files first to generate an AI commit message.")
                return
                
            diff_text = execute_git_cmd(["diff", "--cached"], cwd=self.repo_path, log_to_db=False).stdout
            
            # Request AI suggestion
            self.btn_ai_gen.setEnabled(False)
            self.btn_ai_gen.setText("Generating...")
            
            # Simple prompt suggestion
            ai_msg = AIAssistant.generate_commit_message(diff_text)
            
            # Set to summary field
            lines = ai_msg.strip().split("\n\n", 1)
            if lines:
                self.txt_summary.setText(lines[0])
                if len(lines) > 1:
                    self.txt_description.setText(lines[1])
                    
        except Exception as e:
            logger.error(f"AI commit generator failed: {e}")
            QMessageBox.critical(self, "AI Assistant Error", f"Failed to generate commit message: {e}")
        finally:
            self.btn_ai_gen.setEnabled(True)
            self.btn_ai_gen.setText("AI Generate")
