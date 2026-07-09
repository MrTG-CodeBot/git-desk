from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QLineEdit, QPushButton, QComboBox, QFrame, QMessageBox)
from app.core.db import get_preference, set_preference
from app.git.commands import find_git_executable
from app.core.logger import logger

class SettingsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)

        # Header Title
        title_lbl = QLabel("Preferences & Settings")
        title_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff;")
        layout.addWidget(title_lbl)

        # Settings Card Frame
        card = QFrame()
        card.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 8px; padding: 15px;")
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(12)

        # 1. Theme Configuration
        theme_layout = QHBoxLayout()
        theme_layout.addWidget(QLabel("Theme Interface Mode:"))
        self.cmb_theme = QComboBox()
        self.cmb_theme.addItems(["Dark (Fluent)", "Light Mode"])
        theme_layout.addWidget(self.cmb_theme)
        card_layout.addLayout(theme_layout)

        # 2. Git Binary Override
        git_layout = QHBoxLayout()
        git_layout.addWidget(QLabel("Git Binary Path Override:"))
        self.txt_git_path = QLineEdit()
        self.txt_git_path.setPlaceholderText("Detecting automatically...")
        git_layout.addWidget(self.txt_git_path)
        card_layout.addLayout(git_layout)

        # 3. Default Init Branch Name
        branch_layout = QHBoxLayout()
        branch_layout.addWidget(QLabel("Default Initialization Branch:"))
        self.txt_default_branch = QLineEdit()
        self.txt_default_branch.setPlaceholderText("main")
        branch_layout.addWidget(self.txt_default_branch)
        card_layout.addLayout(branch_layout)

        # 4. AI Provider Selection
        ai_prov_layout = QHBoxLayout()
        ai_prov_layout.addWidget(QLabel("AI Provider:"))
        self.cmb_ai_provider = QComboBox()
        self.cmb_ai_provider.addItems(["gemini", "openai"])
        ai_prov_layout.addWidget(self.cmb_ai_provider)
        card_layout.addLayout(ai_prov_layout)

        # 5. AI API Key Input
        ai_key_layout = QHBoxLayout()
        ai_key_layout.addWidget(QLabel("AI API Key Configuration:"))
        self.txt_ai_key = QLineEdit()
        self.txt_ai_key.setEchoMode(QLineEdit.Password)
        self.txt_ai_key.setPlaceholderText("Enter AI API key here...")
        ai_key_layout.addWidget(self.txt_ai_key)
        card_layout.addLayout(ai_key_layout)

        card_layout.addStretch()
        layout.addWidget(card)

        # Bottom Save button
        save_layout = QHBoxLayout()
        save_layout.addStretch()
        self.btn_save = QPushButton("Save Settings")
        self.btn_save.setObjectName("primaryButton")
        self.btn_save.setFixedWidth(150)
        self.btn_save.clicked.connect(self.save_settings)
        save_layout.addWidget(self.btn_save)
        
        layout.addLayout(save_layout)
        
        # Load stored config values
        self.load_settings()

    def load_settings(self):
        """Pre-populates fields with database settings values."""
        try:
            self.cmb_theme.setCurrentText(get_preference("theme", "Dark (Fluent)"))
            
            # Default git binary if not overridden
            current_git = get_preference("git_path", "")
            if not current_git:
                current_git = find_git_executable()
            self.txt_git_path.setText(current_git)
            
            self.txt_default_branch.setText(get_preference("default_branch", "main"))
            self.cmb_ai_provider.setCurrentText(get_preference("ai_provider", "gemini"))
            self.txt_ai_key.setText(get_preference("ai_api_key", ""))
        except Exception as e:
            logger.error(f"Failed to load preferences: {e}")

    def save_settings(self):
        """Saves current widget options to SQLite preferences."""
        try:
            set_preference("theme", self.cmb_theme.currentText())
            set_preference("git_path", self.txt_git_path.text().strip())
            set_preference("default_branch", self.txt_default_branch.text().strip() or "main")
            set_preference("ai_provider", self.cmb_ai_provider.currentText())
            set_preference("ai_api_key", self.txt_ai_key.text().strip())

            QMessageBox.information(self, "Settings Saved", "Preferences updated successfully.")
        except Exception as e:
            logger.error(f"Failed to write settings to SQLite preferences: {e}")
            QMessageBox.critical(self, "Save Error", f"Could not record settings: {e}")
stream = None
