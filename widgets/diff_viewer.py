from PySide6.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QHBoxLayout, QPushButton, QLabel
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt
import html
class DiffViewer(QWidget):
    """
    A custom widget that displays diff files with visual line highlighting
    (green for additions, red for deletions, blue for metadata).
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        # Top bar with file name and view options
        self.top_bar = QHBoxLayout()
        self.lbl_filename = QLabel("Select a file to view differences")
        self.lbl_filename.setStyleSheet("font-weight: bold; font-size: 13px; color: #5d8cfa;")
        
        self.btn_toggle_view = QPushButton("Inline View")
        self.btn_toggle_view.setFixedWidth(100)
        self.btn_toggle_view.setEnabled(False) # For future side-by-side implementation
        
        self.top_bar.addWidget(self.lbl_filename)
        self.top_bar.addStretch()
        self.top_bar.addWidget(self.btn_toggle_view)
        layout.addLayout(self.top_bar)

        # The Diff editor canvas
        self.txt_diff = QTextEdit()
        self.txt_diff.setReadOnly(True)
        self.txt_diff.setLineWrapMode(QTextEdit.NoWrap)
        
        font = QFont("Consolas", 10)
        font.setStyleHint(QFont.Monospace)
        self.txt_diff.setFont(font)
        
        layout.addWidget(self.txt_diff)

    def set_diff(self, filename: str, diff_text: str):
        """Displays formatted diff text with line highlights."""
        self.lbl_filename.setText(filename)
        
        if not diff_text:
            self.txt_diff.setHtml("<div style='color: #8c8d94; padding: 10px;'>No changes or binary file.</div>")
            return

        html_lines = []
        
        # Split diff into lines
        lines = diff_text.splitlines()
        
        for line in lines:
            escaped_line = html.escape(line)
            # Standard color themes
            bg_color = "transparent"
            text_color = "#e3e2e6"
            font_weight = "normal"
            
            if line.startswith("+++") or line.startswith("---"):
                # Header file targets
                text_color = "#b9bbc3"
                font_weight = "bold"
            elif line.startswith("+"):
                # Addition line
                bg_color = "#1e3a24"
                text_color = "#a5f3bc"
            elif line.startswith("-"):
                # Deletion line
                bg_color = "#4c1a1a"
                text_color = "#fca5a5"
            elif line.startswith("@@"):
                # Metadata line
                bg_color = "#152438"
                text_color = "#60a5fa"
                font_weight = "bold"
            elif line.startswith("diff --git"):
                text_color = "#5d8cfa"
                font_weight = "bold"
                
            style = f"background-color: {bg_color}; color: {text_color}; font-weight: {font_weight}; display: block; white-space: pre; padding: 2px 4px;"
            html_lines.append(f"<div style='{style}'>{escaped_line}</div>")

        # Join and set HTML content
        full_html = f"<div style='background-color: #1d1e22; font-family: monospace;'>{''.join(html_lines)}</div>"
        self.txt_diff.setHtml(full_html)
