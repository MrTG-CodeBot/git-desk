import sys
import os
from pathlib import Path

# Add root folder to python path to ensure clean internal package imports
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont

from app.core.db import init_db
from app.ui.styles import get_dark_stylesheet
from app.ui.main_window import MainWindow
from app.core.logger import logger

def main():
    logger.info("Starting GitSphere application context...")
    
    # 1. Initialize DB migrations
    try:
        init_db()
    except Exception as db_err:
        logger.critical(f"Database initialization failed: {db_err}")
        sys.exit(1)

    # 2. Boot PySide6 GUI Application
    app = QApplication(sys.argv)
    
    # Apply standard fonts
    app_font = QFont("Segoe UI", 9)
    app.setFont(app_font)

    # Apply global stylesheet
    try:
        stylesheet = get_dark_stylesheet()
        app.setStyleSheet(stylesheet)
        logger.info("Successfully loaded application stylesheets.")
    except Exception as style_err:
        logger.error(f"Failed to apply style rules: {style_err}")

    # 3. Open main window
    window = MainWindow()
    window.show()

    logger.info("GitSphere is active. Entering execution loop.")
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
