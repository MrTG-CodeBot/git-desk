from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, 
                               QPushButton, QLabel, QFileDialog, QProgressBar, QTextEdit)
from PySide6.QtCore import Qt, QThreadPool
from app.git.engine import GitEngine
from app.workers.git_worker import GitWorker
from app.core.db import add_repository
from app.core.logger import logger
import os

class CloneDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Clone Repository")
        self.setMinimumSize(450, 300)
        self.thread_pool = QThreadPool.globalInstance()
        self.cloned_path = ""
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        layout.addWidget(QLabel("Remote Git Repository URL:"))
        self.txt_url = QLineEdit()
        self.txt_url.setPlaceholderText("https://github.com/username/repository.git")
        layout.addWidget(self.txt_url)

        layout.addWidget(QLabel("Target Directory Path:"))
        dir_layout = QHBoxLayout()
        self.txt_dir = QLineEdit()
        self.txt_dir.setPlaceholderText("Select destination folder...")
        self.btn_browse = QPushButton("Browse...")
        self.btn_browse.clicked.connect(self.browse_directory)
        dir_layout.addWidget(self.txt_dir)
        dir_layout.addWidget(self.btn_browse)
        layout.addLayout(dir_layout)

        # Progress elements
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.txt_progress_log = QTextEdit()
        self.txt_progress_log.setReadOnly(True)
        self.txt_progress_log.setFixedHeight(100)
        self.txt_progress_log.setVisible(False)
        self.txt_progress_log.setStyleSheet("background-color: #0c0d0f; color: #a9abb3; font-family: monospace;")
        layout.addWidget(self.txt_progress_log)

        # Buttons
        btns_layout = QHBoxLayout()
        btns_layout.addStretch()
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_clone = QPushButton("Clone")
        self.btn_clone.setObjectName("primaryButton")
        self.btn_clone.clicked.connect(self.start_clone)
        btns_layout.addWidget(self.btn_cancel)
        btns_layout.addWidget(self.btn_clone)
        layout.addLayout(btns_layout)

    def browse_directory(self):
        selected_dir = QFileDialog.getExistingDirectory(self, "Select Destination Directory")
        if selected_dir:
            self.txt_dir.setText(selected_dir)

    def start_clone(self):
        url = self.txt_url.text().strip()
        directory = self.txt_dir.text().strip()

        if not url or not directory:
            return

        # Prepare UI
        self.btn_clone.setEnabled(False)
        self.btn_cancel.setEnabled(False)
        self.btn_browse.setEnabled(False)
        
        self.progress_bar.setVisible(True)
        self.txt_progress_log.setVisible(True)
        self.txt_progress_log.clear()
        self.txt_progress_log.append(">>> Starting Git Clone process...")

        self.cloned_path = os.path.join(directory, os.path.basename(url).replace(".git", ""))

        # Run async clone
        GitWorker.run_async(
            self.thread_pool,
            GitEngine.clone_repository,
            url,
            self.cloned_path,
            on_progress=self.on_clone_progress,
            on_result=self.on_clone_result,
            on_finished=self.on_clone_finished
        )

    def on_clone_progress(self, line: str):
        self.txt_progress_log.append(line)

    def on_clone_result(self, result):
        if result and result.is_success():
            # Add clone path to SQLite repositories database
            repo_name = os.path.basename(self.cloned_path)
            add_repository(repo_name, self.cloned_path)
            self.accept()
        else:
            err = result.stderr if result else "Internal threading issue."
            self.txt_progress_log.append(f"\n[Error] Clone failed:\n{err}")
            
            # Reset controls
            self.btn_clone.setEnabled(True)
            self.btn_cancel.setEnabled(True)
            self.btn_browse.setEnabled(True)
            self.progress_bar.setVisible(False)

    def on_clone_finished(self):
        pass
