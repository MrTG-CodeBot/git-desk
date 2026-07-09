from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, 
                               QPushButton, QLabel, QSplitter, QMessageBox)
from PySide6.QtCore import Qt
from app.git.commands import execute_git_cmd
from app.core.logger import logger
import re
import os

class ConflictResolverDialog(QDialog):
    def __init__(self, repo_path: str, file_path: str, parent=None):
        super().__init__(parent)
        self.repo_path = repo_path
        self.file_path = file_path
        self.full_path = os.path.join(repo_path, file_path)
        
        self.setWindowTitle(f"Resolve Conflicts - {os.path.basename(file_path)}")
        self.setMinimumSize(800, 600)
        
        self.ours_content = ""
        self.theirs_content = ""
        self.base_content = "" # Resolved draft
        
        self.init_ui()
        self.load_conflict_markers()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Header Title
        self.lbl_head = QLabel(f"Resolving conflicts in file: {self.file_path}")
        self.lbl_head.setStyleSheet("font-weight: bold; font-size: 14px; color: #5d8cfa;")
        layout.addWidget(self.lbl_head)

        # Splitter dividing top comparison panels and bottom result editing panel
        main_splitter = QSplitter(Qt.Vertical)

        # Top half: Side-by-side Ours vs Theirs
        top_widget = QWidget()
        top_layout = QHBoxLayout(top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(10)

        # 1. Ours Panel
        ours_layout = QVBoxLayout()
        ours_layout.addWidget(QLabel("Current Changes (Ours / HEAD)"))
        self.txt_ours = QTextEdit()
        self.txt_ours.setReadOnly(True)
        self.txt_ours.setStyleSheet("background-color: #1a2f23; border: 1px solid #264a34;")
        ours_layout.addWidget(self.txt_ours)
        
        self.btn_accept_ours = QPushButton("Accept Ours")
        self.btn_accept_ours.clicked.connect(self.accept_ours_only)
        ours_layout.addWidget(self.btn_accept_ours)
        top_layout.addLayout(ours_layout)

        # 2. Theirs Panel
        theirs_layout = QVBoxLayout()
        theirs_layout.addWidget(QLabel("Incoming Changes (Theirs)"))
        self.txt_theirs = QTextEdit()
        self.txt_theirs.setReadOnly(True)
        self.txt_theirs.setStyleSheet("background-color: #4a1f1f; border: 1px solid #702d2d;")
        theirs_layout.addWidget(self.txt_theirs)

        self.btn_accept_theirs = QPushButton("Accept Theirs")
        self.btn_accept_theirs.clicked.connect(self.accept_theirs_only)
        theirs_layout.addWidget(self.btn_accept_theirs)
        top_layout.addLayout(theirs_layout)

        top_widget.setLayout(top_layout)
        main_splitter.addWidget(top_widget)

        # Bottom half: Resolved content editing box
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        bottom_layout.setContentsMargins(0, 10, 0, 0)
        bottom_layout.addWidget(QLabel("Resolved Result Draft (Editable):"))
        
        self.txt_result = QTextEdit()
        self.txt_result.setStyleSheet("background-color: #1d1e22; selection-background-color: #395aa3;")
        bottom_layout.addWidget(self.txt_result)
        
        main_splitter.addWidget(bottom_widget)
        main_splitter.setSizes([300, 300])
        layout.addWidget(main_splitter)

        # Footer actions
        footer = QHBoxLayout()
        footer.addStretch()
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        
        self.btn_resolve = QPushButton("Mark Resolved & Stage")
        self.btn_resolve.setObjectName("primaryButton")
        self.btn_resolve.clicked.connect(self.save_resolution)
        
        footer.addWidget(self.btn_cancel)
        footer.addWidget(self.btn_resolve)
        layout.addLayout(footer)

    def load_conflict_markers(self):
        """Reads file contents and extracts conflict segments."""
        if not os.path.exists(self.full_path):
            return

        try:
            with open(self.full_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()

            # Parse conflict markers using Regex
            # Pattern: <<<<<<< ours ======= theirs >>>>>>>
            pattern = re.compile(r"<<<<<<< HEAD\n(.*?)\n=======\n(.*?)\n>>>>>>> [a-zA-Z0-9_\-\/]+", re.DOTALL)
            
            ours_blocks = []
            theirs_blocks = []
            
            # Form clean previews of Ours and Theirs
            matches = list(pattern.finditer(content))
            
            if not matches:
                self.txt_result.setPlainText(content)
                return

            for match in matches:
                ours_blocks.append(match.group(1))
                theirs_blocks.append(match.group(2))

            self.ours_content = "\n\n--- Conflict Block ---\n".join(ours_blocks)
            self.theirs_content = "\n\n--- Conflict Block ---\n".join(theirs_blocks)
            
            self.txt_ours.setPlainText(self.ours_content)
            self.txt_theirs.setPlainText(self.theirs_content)

            # Auto create a baseline by stripping tags out and showing ours/theirs together
            cleaned_draft = pattern.sub(r"\1", content)
            self.txt_result.setPlainText(cleaned_draft)

        except Exception as e:
            logger.error(f"Failed to read conflict markers: {e}")
            QMessageBox.critical(self, "Read Error", f"Could not read conflict markers:\n{e}")

    def accept_ours_only(self):
        """Overwrites editor draft with ours."""
        try:
            with open(self.full_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            pattern = re.compile(r"<<<<<<< HEAD\n(.*?)\n=======\n(.*?)\n>>>>>>> [a-zA-Z0-9_\-\/]+", re.DOTALL)
            cleaned = pattern.sub(r"\1", content)
            self.txt_result.setPlainText(cleaned)
        except Exception:
            pass

    def accept_theirs_only(self):
        """Overwrites editor draft with theirs."""
        try:
            with open(self.full_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            pattern = re.compile(r"<<<<<<< HEAD\n(.*?)\n=======\n(.*?)\n>>>>>>> [a-zA-Z0-9_\-\/]+", re.DOTALL)
            cleaned = pattern.sub(r"\2", content)
            self.txt_result.setPlainText(cleaned)
        except Exception:
            pass

    def save_resolution(self):
        """Saves edited content back to disk and runs git add file."""
        resolved_text = self.txt_result.toPlainText()
        try:
            with open(self.full_path, "w", encoding="utf-8") as f:
                f.write(resolved_text)
            
            # Stage file to tell Git conflicts are solved
            res = execute_git_cmd(["add", self.file_path], cwd=self.repo_path)
            if res.is_success():
                self.accept()
            else:
                QMessageBox.critical(self, "Staging Failed", f"Could not stage resolution:\n{res.stderr}")
        except Exception as e:
            logger.error(f"Failed to save conflict resolution: {e}")
            QMessageBox.critical(self, "Save Failed", f"Could not write file: {e}")
