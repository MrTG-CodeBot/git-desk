from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, 
                               QPushButton, QTextEdit, QLabel, QFrame, QScrollArea, QProgressBar)
from PySide6.QtCore import Qt, QThreadPool
from app.ai.assistant import AIAssistant
from app.workers.git_worker import GitWorker
from app.core.logger import logger
import os

class AIAssistantPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.repo_path = ""
        self.thread_pool = QThreadPool.globalInstance()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(12)

        # Header Title
        title_lbl = QLabel("AI Git Assistant")
        title_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff;")
        layout.addWidget(title_lbl)

        # Chat Log
        self.txt_chat_log = QTextEdit()
        self.txt_chat_log.setReadOnly(True)
        self.txt_chat_log.setStyleSheet(
            "QTextEdit { background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 8px; padding: 10px; }"
        )
        self.txt_chat_log.append("<div style='color: #5d8cfa; font-weight: bold;'>[GitSphere AI Assistant]</div>"
                                "Hi! I am here to help you navigate Git. You can ask me to explain errors, "
                                "resolve conflicts, generate branch names, or teach you Git concepts.<br>")
        layout.addWidget(self.txt_chat_log)

        # Progress bar (hidden by default)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # Quick Suggestion Prompt Pills
        pills_layout = QHBoxLayout()
        pills_layout.setSpacing(8)
        
        self.btn_pill_conflict = QPushButton("Explain Conflicts")
        self.btn_pill_conflict.clicked.connect(lambda: self.send_prompt("Explain how to resolve Git merge conflicts step-by-step."))
        
        self.btn_pill_branch = QPushButton("Suggest Branch Names")
        self.btn_pill_branch.clicked.connect(lambda: self.send_prompt("Give me 5 conventional Git branch name examples for a feature fixing memory issues."))

        self.btn_pill_health = QPushButton("Repo Health Check")
        self.btn_pill_health.clicked.connect(lambda: self.send_prompt("What are the best practices for maintaining clean commit histories in production Git repositories?"))

        pills_layout.addWidget(self.btn_pill_conflict)
        pills_layout.addWidget(self.btn_pill_branch)
        pills_layout.addWidget(self.btn_pill_health)
        pills_layout.addStretch()
        layout.addLayout(pills_layout)

        # Input Area
        input_layout = QHBoxLayout()
        self.txt_input = QLineEdit()
        self.txt_input.setPlaceholderText("Ask a question about Git...")
        self.txt_input.returnPressed.connect(self.send_user_message)
        
        self.btn_send = QPushButton("Send")
        self.btn_send.setObjectName("primaryButton")
        self.btn_send.clicked.connect(self.send_user_message)
        
        input_layout.addWidget(self.txt_input)
        input_layout.addWidget(self.btn_send)
        layout.addLayout(input_layout)

    def load_repository(self, repo_path: str):
        self.repo_path = repo_path

    def send_prompt(self, prompt_text: str):
        """Helper to send a pre-filled suggestion pill query."""
        self.txt_input.setText(prompt_text)
        self.send_user_message()

    def send_user_message(self):
        """Sends query, starts background worker, and locks input controls."""
        query = self.txt_input.text().strip()
        if not query:
            return

        self.txt_chat_log.append(f"<div style='color: #e3e2e6; font-weight: bold;'>[You]</div>{query}<br>")
        self.txt_input.clear()
        
        # Lock UI
        self.txt_input.setEnabled(False)
        self.btn_send.setEnabled(False)
        self.progress_bar.setVisible(True)

        # Retrieve repository context description to pass to AI if repo is open
        context = ""
        if self.repo_path:
            context = f"Active local repository path: {self.repo_path}."

        # Start AI worker thread
        GitWorker.run_async(
            self.thread_pool,
            AIAssistant.ask_ai,
            query,
            context,
            on_result=self.on_ai_response,
            on_error=self.on_ai_error,
            on_finished=self.on_ai_finished
        )

    def on_ai_response(self, response: str):
        """Appends response output to chat log."""
        formatted_response = response.replace("\n", "<br>")
        self.txt_chat_log.append(f"<div style='color: #5d8cfa; font-weight: bold;'>[GitSphere AI]</div>{formatted_response}<br>")

    def on_ai_error(self, err_tuple):
        exctype, value, tb = err_tuple
        self.txt_chat_log.append(f"<div style='color: #ef4444; font-weight: bold;'>[Error]</div>Could not process request: {value}<br>")

    def on_ai_finished(self):
        # Unlock UI
        self.txt_input.setEnabled(True)
        self.btn_send.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        # Scroll chat log to bottom
        scrollbar = self.txt_chat_log.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
