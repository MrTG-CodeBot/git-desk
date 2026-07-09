from PySide6.QtWidgets import QWidget, QVBoxLayout, QPlainTextEdit
from PySide6.QtCore import QProcess, Qt, Signal, Slot, QEvent
from PySide6.QtGui import QFont, QTextCursor
import os
import sys

class TerminalWidget(QWidget):
    """
    An embedded terminal shell using QProcess.
    Spawns bash/powershell/cmd based on OS and binds standard IO channels.
    """
    command_executed = Signal(str)

    def __init__(self, parent=None, cwd=None):
        super().__init__(parent)
        self.cwd = cwd or os.path.expanduser("~")
        self.process = None
        self.init_ui()
        self.start_shell()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.console = QPlainTextEdit(self)
        self.console.setStyleSheet(
            "background-color: #0c0d0f; color: #00ff00; border: 1px solid #2a2b2f; border-radius: 6px;"
        )
        
        font = QFont("Consolas", 10)
        font.setStyleHint(QFont.Monospace)
        self.console.setFont(font)
        
        # Intercept keyboard input
        self.console.installEventFilter(self)

        layout.addWidget(self.console)

    def start_shell(self):
        """Launches the system shell process."""
        if self.process:
            self.process.kill()

        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.setWorkingDirectory(self.cwd)

        # Detect operating system shell
        if os.name == 'nt':
            # Use PowerShell on Windows
            shell_cmd = "powershell.exe"
            shell_args = ["-NoLogo"]
        else:
            # Use Bash on Unix-like systems
            shell_cmd = "bash"
            shell_args = ["-i"]

        self.process.readyRead.connect(self.read_from_process)
        self.process.start(shell_cmd, shell_args)

    def change_directory(self, path: str):
        """Updates directory path in active shell."""
        if os.path.exists(path):
            self.cwd = path
            # Instead of restarting process, write cd command to current shell
            cd_cmd = f'cd "{path}"\r\n'
            self.write_to_process(cd_cmd)

    def read_from_process(self):
        """Appends output from process to console text area."""
        data = self.process.readAll().data()
        try:
            # Try UTF-8 first, fallback to OEM if on Windows
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = data.decode(sys.stdout.encoding or "cp1252")
            except Exception:
                text = str(data)
                
        self.console.moveCursor(QTextCursor.End)
        self.console.insertPlainText(text)
        self.console.moveCursor(QTextCursor.End)

    def write_to_process(self, text: str):
        """Writes text input to shell process stdin."""
        if self.process and self.process.state() == QProcess.Running:
            self.process.write(text.encode("utf-8"))

    def eventFilter(self, obj, event):
        """Captures user key presses to send to terminal process."""
        if obj == self.console and event.type() == QEvent.KeyPress:
            # Check for navigation keys or enter
            key = event.key()
            text = event.text()

            if key == Qt.Key_Return or key == Qt.Key_Enter:
                # Get current line text
                cursor = self.console.textCursor()
                cursor.movePosition(QTextCursor.StartOfLine, QTextCursor.KeepAnchor)
                line_text = cursor.selectedText()
                
                # Send the input to shell process
                self.write_to_process("\r\n")
                return True
                
            elif key == Qt.Key_Backspace:
                # Pass backspace to process
                self.write_to_process("\b")
                return True
                
            elif text:
                # Standard character write
                self.write_to_process(text)
                return True

        return super().eventFilter(obj, event)

    def closeEvent(self, event):
        """Cleans up background shell process on closure."""
        if self.process:
            self.process.kill()
        super().closeEvent(event)
