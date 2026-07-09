from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                               QLineEdit, QLabel, QTextEdit, QProgressBar, QFrame, QMessageBox, QCheckBox, QComboBox)
from PySide6.QtCore import Qt, QThreadPool
from app.git.engine import GitEngine
from app.workers.git_worker import GitWorker
from app.core.logger import logger
import os

class RemotesPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.repo_path = ""
        self.active_branch = ""
        self.thread_pool = QThreadPool.globalInstance()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(12)

        # Header Title
        title_lbl = QLabel("Remote Manager")
        title_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff;")
        layout.addWidget(title_lbl)

        # Remotes List / Cards Area
        self.lbl_remotes_list = QLabel("Configured Remotes:")
        self.lbl_remotes_list.setStyleSheet("font-weight: bold; color: #5d8cfa;")
        layout.addWidget(self.lbl_remotes_list)

        self.txt_remotes = QTextEdit()
        self.txt_remotes.setReadOnly(True)
        self.txt_remotes.setFixedHeight(70)
        self.txt_remotes.setStyleSheet("background-color: #1d1e22; border-radius: 6px;")
        layout.addWidget(self.txt_remotes)

        # Operations Panel Card
        op_card = QFrame()
        op_card.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 6px; padding: 10px;")
        op_layout = QVBoxLayout(op_card)
        op_layout.setSpacing(10)

        lbl_ops = QLabel("SYNC OPERATIONS")
        lbl_ops.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        op_layout.addWidget(lbl_ops)

        # Branch Selection Row (Defaulting to main)
        branch_layout = QHBoxLayout()
        lbl_branch = QLabel("Target Branch:")
        lbl_branch.setStyleSheet("color: #b9bbc3; font-weight: bold;")
        self.cmb_branch = QComboBox()
        self.cmb_branch.setEditable(True)
        self.cmb_branch.setMinimumWidth(150)
        branch_layout.addWidget(lbl_branch)
        branch_layout.addWidget(self.cmb_branch)
        branch_layout.addStretch()
        op_layout.addLayout(branch_layout)

        # Controls row
        ctrls_row = QHBoxLayout()
        
        self.btn_fetch = QPushButton("Fetch")
        self.btn_fetch.clicked.connect(self.run_fetch)
        ctrls_row.addWidget(self.btn_fetch)

        self.btn_pull = QPushButton("Pull")
        self.btn_pull.clicked.connect(self.run_pull)
        ctrls_row.addWidget(self.btn_pull)

        self.btn_push = QPushButton("Push")
        self.btn_push.setObjectName("primaryButton")
        self.btn_push.clicked.connect(self.run_push)
        ctrls_row.addWidget(self.btn_push)
        
        op_layout.addLayout(ctrls_row)

        # Advanced flags checkboxes
        flags_row = QHBoxLayout()
        self.chk_rebase = QCheckBox("Pull with Rebase")
        self.chk_force = QCheckBox("Force Push (lease)")
        self.chk_tags = QCheckBox("Include Tags")
        flags_row.addWidget(self.chk_rebase)
        flags_row.addWidget(self.chk_force)
        flags_row.addWidget(self.chk_tags)
        flags_row.addStretch()
        op_layout.addLayout(flags_row)

        layout.addWidget(op_card)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0) # Pulsing progress
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # Live Console Log
        lbl_log = QLabel("Live Console Output:")
        lbl_log.setStyleSheet("font-weight: bold; color: #b9bbc3;")
        layout.addWidget(lbl_log)

        self.txt_console = QTextEdit()
        self.txt_console.setReadOnly(True)
        self.txt_console.setStyleSheet(
            "background-color: #0c0d0f; color: #a9abb3; border: 1px solid #2a2b2f; border-radius: 6px; font-family: monospace;"
        )
        layout.addWidget(self.txt_console)

        # Setup Remote adding card
        add_card = QFrame()
        add_card.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 6px; padding: 10px;")
        add_layout = QVBoxLayout(add_card)
        add_layout.setSpacing(8)

        lbl_add_title = QLabel("ADD REMOTE CONFIGURATION")
        lbl_add_title.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        add_layout.addWidget(lbl_add_title)

        inputs_layout = QHBoxLayout()
        self.txt_remote_name = QLineEdit()
        self.txt_remote_name.setPlaceholderText("Remote name (e.g. origin)")
        self.txt_remote_url = QLineEdit()
        self.txt_remote_url.setPlaceholderText("URL (e.g. https://github.com/user/repo.git)")
        inputs_layout.addWidget(self.txt_remote_name)
        inputs_layout.addWidget(self.txt_remote_url)
        add_layout.addLayout(inputs_layout)

        self.btn_add_remote = QPushButton("Add Remote")
        self.btn_add_remote.clicked.connect(self.add_remote)
        add_layout.addWidget(self.btn_add_remote)

        layout.addWidget(add_card)

    def load_repository(self, repo_path: str):
        self.repo_path = repo_path
        self.cmb_branch.clear()
        self.refresh_remotes()

    def refresh_remotes(self):
        """Loads and updates remotes listings."""
        if not self.repo_path:
            return

        try:
            remotes = GitEngine.get_remotes(self.repo_path)
            branches = GitEngine.get_branches(self.repo_path)
            
            for br in branches:
                if br["is_current"]:
                    self.active_branch = br["name"]
                    break

            # Populate branch selection combobox
            self.cmb_branch.blockSignals(True)
            current_selection = self.cmb_branch.currentText().strip()
            self.cmb_branch.clear()
            
            local_branches = [br["name"] for br in branches if not br["is_remote"]]
            cmb_items = ["main"]
            for br_name in local_branches:
                if br_name != "main":
                    cmb_items.append(br_name)
                    
            for item in cmb_items:
                self.cmb_branch.addItem(item)
            
            if current_selection:
                self.cmb_branch.setCurrentText(current_selection)
            else:
                main_index = self.cmb_branch.findText("main")
                if main_index >= 0:
                    self.cmb_branch.setCurrentIndex(main_index)
                else:
                    self.cmb_branch.setCurrentText("main")
            self.cmb_branch.blockSignals(False)

            if remotes:
                lines = []
                for rm in remotes:
                    lines.append(f"• {rm['name']}: {rm['url']}")
                self.txt_remotes.setText("\n".join(lines))
                self.btn_fetch.setEnabled(True)
                self.btn_pull.setEnabled(True)
                self.btn_push.setEnabled(True)
            else:
                self.txt_remotes.setText("No remotes configured. Add one below.")
                self.btn_fetch.setEnabled(False)
                self.btn_pull.setEnabled(False)
                self.btn_push.setEnabled(False)
        except Exception as e:
            logger.error(f"Failed to fetch remotes list: {e}")

    def add_remote(self):
        name = self.txt_remote_name.text().strip()
        url = self.txt_remote_url.text().strip()

        if not name or not url:
            QMessageBox.warning(self, "Input Error", "Please provide name and URL.")
            return

        try:
            # git remote add name url
            from app.git.commands import execute_git_cmd
            res = execute_git_cmd(["remote", "add", name, url], cwd=self.repo_path)
            if res.is_success():
                self.txt_remote_name.clear()
                self.txt_remote_url.clear()
                self.refresh_remotes()
                QMessageBox.information(self, "Success", f"Remote '{name}' added successfully.")
            else:
                QMessageBox.critical(self, "Error", f"Failed to add remote:\n{res.stderr}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Remote creation failed: {e}")

    def on_worker_started(self):
        self.btn_fetch.setEnabled(False)
        self.btn_pull.setEnabled(False)
        self.btn_push.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.txt_console.clear()
        self.txt_console.append(">>> Starting Git remote sync operation...")

    def on_worker_progress(self, line: str):
        self.txt_console.append(line)

    def on_worker_finished(self):
        self.btn_fetch.setEnabled(True)
        self.btn_pull.setEnabled(True)
        self.btn_push.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.txt_console.append(">>> Sync operation finished.")
        self.refresh_remotes()

    def handle_worker_result(self, result):
        if result and result.is_success():
            QMessageBox.information(self, "Operation Complete", "Git remote sync completed successfully.")
        else:
            err_msg = result.stderr if result else "Unknown error."
            QMessageBox.critical(self, "Operation Failed", f"Git operation encountered an error:\n{err_msg}")

    def run_fetch(self):
        if not self.repo_path:
            return
        
        self.on_worker_started()
        
        # Async runner
        GitWorker.run_async(
            self.thread_pool,
            GitEngine.fetch,
            self.repo_path,
            on_progress=self.on_worker_progress,
            on_result=self.handle_worker_result,
            on_finished=self.on_worker_finished
        )

    def run_pull(self):
        if not self.repo_path or not self.active_branch:
            return
            
        remotes = GitEngine.get_remotes(self.repo_path)
        if not remotes:
            return
        primary_remote = remotes[0]["name"]
        rebase = self.chk_rebase.isChecked()

        self.on_worker_started()
        
        GitWorker.run_async(
            self.thread_pool,
            GitEngine.pull,
            self.repo_path,
            primary_remote,
            self.active_branch,
            rebase=rebase,
            on_progress=self.on_worker_progress,
            on_result=self.handle_worker_result,
            on_finished=self.on_worker_finished
        )

    def run_push(self):
        if not self.repo_path:
            return
            
        remotes = GitEngine.get_remotes(self.repo_path)
        if not remotes:
            return
        primary_remote = remotes[0]["name"]
        
        target_branch = self.cmb_branch.currentText().strip()
        if not target_branch:
            QMessageBox.warning(self, "Input Error", "Please specify a branch to push.")
            return
            
        force = self.chk_force.isChecked()
        tags = self.chk_tags.isChecked()

        self.on_worker_started()

        GitWorker.run_async(
            self.thread_pool,
            GitEngine.push,
            self.repo_path,
            primary_remote,
            target_branch,
            force=force,
            tags=tags,
            on_progress=self.on_worker_progress,
            on_result=self.handle_worker_result,
            on_finished=self.on_worker_finished
        )
