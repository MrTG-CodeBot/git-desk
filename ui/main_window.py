import os
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QSplitter, QStackedWidget, QPushButton, QComboBox, 
                               QLabel, QStatusBar, QFileDialog, QMessageBox, QTableWidget, 
                               QTableWidgetItem, QHeaderView, QButtonGroup, QDialog, QPlainTextEdit)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon

from app.core.config import config
from app.core.logger import logger
from app.core.db import get_repositories, add_repository, get_developer_logs
from app.git.engine import GitEngine

# Import Pages
from app.pages.dashboard import DashboardPage
from app.pages.working_tree import WorkingTreePage
from app.pages.history import HistoryPage
from app.pages.branches import BranchesPage
from app.pages.remotes import RemotesPage
from app.pages.stats_page import StatsPage
from app.pages.ai_assistant import AIAssistantPage
from app.pages.settings_page import SettingsPage

# Import Dialogs
from app.dialogs.clone_dialog import CloneDialog

# Optional qtawesome helper
try:
    import qtawesome as qta
    HAS_QTA = True
except ImportError:
    HAS_QTA = False

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GitSphere — Professional Git Client")
        self.setMinimumSize(1024, 768)
        self.current_repo_path = ""
        self.init_ui()
        self.load_repository_list()

    def get_ui_icon(self, fa_name: str, fallback: str) -> QIcon:
        """Returns qtawesome icon if available, empty icon otherwise."""
        if HAS_QTA:
            try:
                return qta.icon(fa_name, color="#a9abb3")
            except Exception:
                pass
        return QIcon()

    def init_ui(self):
        # Base Main Window layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. TOP TOOLBAR BAR
        toolbar = QWidget()
        toolbar.setObjectName("topToolbar")
        toolbar.setStyleSheet("background-color: #17181c; border-bottom: 1px solid #2a2b2f; min-height: 48px;")
        tb_layout = QHBoxLayout(toolbar)
        tb_layout.setContentsMargins(15, 5, 15, 5)
        tb_layout.setSpacing(10)

        # App Logo Label
        lbl_logo = QLabel("GitSphere")
        lbl_logo.setStyleSheet("font-weight: 800; font-size: 15px; color: #5d8cfa; margin-right: 15px;")
        tb_layout.addWidget(lbl_logo)

        # Repository Dropdown Switcher
        tb_layout.addWidget(QLabel("Repository:"))
        self.cmb_repo_selector = QComboBox()
        self.cmb_repo_selector.setMinimumWidth(250)
        self.cmb_repo_selector.currentIndexChanged.connect(self.on_repo_selection_changed)
        tb_layout.addWidget(self.cmb_repo_selector)

        # Quick Actions Buttons
        self.btn_open = QPushButton("Open")
        self.btn_open.setIcon(self.get_ui_icon("fa5s.folder-open", "O"))
        self.btn_open.clicked.connect(self.open_repository_dialog)
        tb_layout.addWidget(self.btn_open)

        self.btn_clone = QPushButton("Clone")
        self.btn_clone.setIcon(self.get_ui_icon("fa5s.clone", "C"))
        self.btn_clone.clicked.connect(self.clone_repository_dialog)
        tb_layout.addWidget(self.btn_clone)

        self.btn_init = QPushButton("Init")
        self.btn_init.setIcon(self.get_ui_icon("fa5s.plus", "I"))
        self.btn_init.clicked.connect(self.init_repository_dialog)
        tb_layout.addWidget(self.btn_init)

        tb_layout.addStretch()

        # Console Toggle Button
        self.btn_toggle_console = QPushButton("Developer Mode Console")
        self.btn_toggle_console.setCheckable(True)
        self.btn_toggle_console.setChecked(True)
        self.btn_toggle_console.clicked.connect(self.toggle_console_drawer)
        tb_layout.addWidget(self.btn_toggle_console)

        main_layout.addWidget(toolbar)

        # 2. MAIN SPLITTER (Sidebar + Content Workspace Panel + Console Drawer)
        # Vertical splitter containing [Horizontal splitter for sidebar/content, console drawer]
        self.vertical_splitter = QSplitter(Qt.Vertical)
        
        # Horizontal Splitter for Left Sidebar + Right Workspace
        self.horizontal_splitter = QSplitter(Qt.Horizontal)

        # Left Sidebar Frame Layout
        sidebar_frame = QWidget()
        sidebar_frame.setObjectName("sidebarFrame")
        sidebar_frame.setStyleSheet("background-color: #121316; border-right: 1px solid #2a2b2f;")
        sidebar_layout = QVBoxLayout(sidebar_frame)
        sidebar_layout.setContentsMargins(8, 15, 8, 15)
        sidebar_layout.setSpacing(6)

        # Navigation buttons mapping
        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)

        self.nav_items = [
            ("Dashboard", 0, "fa5s.chart-line"),
            ("Working Tree", 1, "fa5s.file-signature"),
            ("Commit History", 2, "fa5s.history"),
            ("Branch Manager", 3, "fa5s.code-branch"),
            ("Remote Manager", 4, "fa5s.cloud-upload-alt"),
            ("Git Statistics", 5, "fa5s.chart-bar"),
            ("AI Assistant", 6, "fa5s.robot"),
            ("Settings", 7, "fa5s.cog")
        ]

        self.nav_buttons = {}
        for label, index, icon_name in self.nav_items:
            btn = QPushButton(label)
            btn.setObjectName("sidebarButton")
            btn.setCheckable(True)
            btn.setIcon(self.get_ui_icon(icon_name, ""))
            btn.setIconSize(QSize(16, 16))
            btn.setStyleSheet("text-align: left; padding: 10px 15px;")
            
            # Map button checked to stack page index
            btn.clicked.connect(lambda checked, idx=index: self.stacked_widget.setCurrentIndex(idx))
            
            sidebar_layout.addWidget(btn)
            self.button_group.addButton(btn)
            self.nav_buttons[index] = btn

        # Check the first button (Dashboard)
        if self.nav_buttons:
            self.nav_buttons[0].setChecked(True)

        sidebar_layout.addStretch()
        self.horizontal_splitter.addWidget(sidebar_frame)

        # Right Workspace stack widget
        self.stacked_widget = QStackedWidget()
        self.setup_pages()
        self.horizontal_splitter.addWidget(self.stacked_widget)
        
        # Split ratio: 200px sidebar, 824px workspace content
        self.horizontal_splitter.setSizes([200, 824])
        self.vertical_splitter.addWidget(self.horizontal_splitter)

        # Collapsible Bottom Console (Developer Logs Drawer)
        self.setup_console_drawer()
        self.vertical_splitter.addWidget(self.console_drawer)

        # Split ratio: 550px main UI, 150px console drawer
        self.vertical_splitter.setSizes([550, 150])
        main_layout.addWidget(self.vertical_splitter)

        # 3. STATUS BAR
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.lbl_status_branch = QLabel("Active Branch: None")
        self.lbl_status_git_ver = QLabel("Git: Unknown")
        self.status_bar.addPermanentWidget(self.lbl_status_branch)
        self.status_bar.addPermanentWidget(self.lbl_status_git_ver)
        
        self.status_bar.showMessage("Ready")

    def setup_pages(self):
        """Initializes and registers workspace stacked views."""
        self.page_dashboard = DashboardPage()
        self.page_working_tree = WorkingTreePage()
        self.page_history = HistoryPage()
        self.page_branches = BranchesPage()
        self.page_remotes = RemotesPage()
        self.page_stats = StatsPage()
        self.page_ai = AIAssistantPage()
        self.page_settings = SettingsPage()

        # Connect signals
        self.page_dashboard.open_repo_requested.connect(self.open_repository_dialog)
        self.page_dashboard.clone_repo_requested.connect(self.clone_repository_dialog)
        self.page_dashboard.init_repo_requested.connect(self.init_repository_dialog)
        self.page_working_tree.commit_created.connect(self.on_repository_altered)
        self.page_branches.branch_updated.connect(self.on_repository_altered)

        self.stacked_widget.addWidget(self.page_dashboard)      # Index 0
        self.stacked_widget.addWidget(self.page_working_tree)     # Index 1
        self.stacked_widget.addWidget(self.page_history)          # Index 2
        self.stacked_widget.addWidget(self.page_branches)         # Index 3
        self.stacked_widget.addWidget(self.page_remotes)          # Index 4
        self.stacked_widget.addWidget(self.page_stats)            # Index 5
        self.stacked_widget.addWidget(self.page_ai)               # Index 6
        self.stacked_widget.addWidget(self.page_settings)         # Index 7

    def setup_console_drawer(self):
        """Creates the Developer Mode Console collapsible bottom sheet."""
        self.console_drawer = QWidget()
        self.console_drawer.setObjectName("consoleDrawer")
        self.console_drawer.setStyleSheet("background-color: #121316; border-top: 1px solid #2a2b2f;")
        
        drawer_layout = QVBoxLayout(self.console_drawer)
        drawer_layout.setContentsMargins(10, 5, 10, 5)
        drawer_layout.setSpacing(5)

        # Title bar
        lbl_console_title = QLabel("DEVELOPER MODE: GIT COMMAND LOG HISTORY")
        lbl_console_title.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        drawer_layout.addWidget(lbl_console_title)

        # Log Table
        self.tbl_console_logs = QTableWidget()
        self.tbl_console_logs.setColumnCount(5)
        self.tbl_console_logs.setHorizontalHeaderLabels(["Timestamp", "Git Command", "Duration", "Exit Code", "Working Directory"])
        self.tbl_console_logs.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.tbl_console_logs.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tbl_console_logs.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.tbl_console_logs.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.tbl_console_logs.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        
        self.tbl_console_logs.setSelectionBehavior(QTableWidget.SelectRows)
        self.tbl_console_logs.setSelectionMode(QTableWidget.SingleSelection)
        self.tbl_console_logs.verticalHeader().setVisible(False)
        self.tbl_console_logs.doubleClicked.connect(self.show_detailed_log)
        
        drawer_layout.addWidget(self.tbl_console_logs)
        self.refresh_developer_console()

    def toggle_console_drawer(self):
        """Hides or reveals the developer logs bottom drawer."""
        is_checked = self.btn_toggle_console.isChecked()
        self.console_drawer.setVisible(is_checked)

    def refresh_developer_console(self):
        """Loads execution log history lines from database."""
        try:
            logs = get_developer_logs(limit=25)
            self.tbl_console_logs.setRowCount(len(logs))
            for idx, log in enumerate(logs):
                # Timestamp
                t_item = QTableWidgetItem(str(log["timestamp"]))
                t_item.setFlags(t_item.flags() & ~Qt.ItemIsEditable)
                self.tbl_console_logs.setItem(idx, 0, t_item)

                # Command
                c_item = QTableWidgetItem(log["command"])
                c_item.setFlags(c_item.flags() & ~Qt.ItemIsEditable)
                self.tbl_console_logs.setItem(idx, 1, c_item)

                # Duration
                d_item = QTableWidgetItem(f"{log['duration']:.3f}s")
                d_item.setFlags(d_item.flags() & ~Qt.ItemIsEditable)
                self.tbl_console_logs.setItem(idx, 2, d_item)

                # Exit Code
                e_item = QTableWidgetItem(str(log["exit_code"]))
                e_item.setFlags(e_item.flags() & ~Qt.ItemIsEditable)
                # Color code exit status
                if log["exit_code"] != 0:
                    e_item.setForeground(Qt.red)
                else:
                    e_item.setForeground(Qt.green)
                self.tbl_console_logs.setItem(idx, 3, e_item)

                # CWD
                w_item = QTableWidgetItem(log["cwd"])
                w_item.setFlags(w_item.flags() & ~Qt.ItemIsEditable)
                self.tbl_console_logs.setItem(idx, 4, w_item)
                
                # Store full log record in row item for details query
                t_item.setData(Qt.UserRole, log)
        except Exception as e:
            logger.error(f"Console log table refresh failed: {e}")

    def show_detailed_log(self, model_index):
        """Opens popup dialog detailing command execution outputs (stdout/stderr)."""
        row = model_index.row()
        item = self.tbl_console_logs.item(row, 0)
        if not item:
            return
        log_data = item.data(Qt.UserRole)
        if not log_data:
            return

        # Simple Dialog Popup
        dlg = QDialog(self)
        dlg.setWindowTitle("Execution Details Log")
        dlg.setMinimumSize(600, 450)
        dlg_layout = QVBoxLayout(dlg)

        dlg_layout.addWidget(QLabel(f"<b>Command:</b> {log_data['command']}"))
        dlg_layout.addWidget(QLabel(f"<b>Working Directory:</b> {log_data['cwd']}"))
        dlg_layout.addWidget(QLabel(f"<b>Duration:</b> {log_data['duration']:.3f}s | <b>Exit Code:</b> {log_data['exit_code']}"))

        # Output boxes
        dlg_layout.addWidget(QLabel("<b>Stdout:</b>"))
        txt_stdout = QPlainTextEdit()
        txt_stdout.setReadOnly(True)
        txt_stdout.setPlainText(log_data["stdout"] or "No standard output.")
        dlg_layout.addWidget(txt_stdout)

        dlg_layout.addWidget(QLabel("<b>Stderr / Errors:</b>"))
        txt_stderr = QPlainTextEdit()
        txt_stderr.setReadOnly(True)
        txt_stderr.setPlainText(log_data["stderr"] or "No error output.")
        dlg_layout.addWidget(txt_stderr)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(dlg.accept)
        dlg_layout.addWidget(btn_close)

        dlg.exec()

    def load_repository_list(self):
        """Populates top-level switcher with SQLite tracked paths."""
        self.cmb_repo_selector.blockSignals(True)
        self.cmb_repo_selector.clear()
        
        repositories = get_repositories()
        if repositories:
            for repo in repositories:
                self.cmb_repo_selector.addItem(f"{repo['name']} [{repo['path']}]", repo["path"])
            self.cmb_repo_selector.setEnabled(True)
            self.select_active_repository(repositories[0]["path"])
        else:
            self.cmb_repo_selector.addItem("No repository active", "")
            self.cmb_repo_selector.setEnabled(False)
            self.select_active_repository("")
            
        self.cmb_repo_selector.blockSignals(False)

    def select_active_repository(self, path: str):
        """Loads path context across workspaces."""
        self.current_repo_path = path
        
        # Load directories to all subpages
        self.page_dashboard.load_repository(path)
        self.page_working_tree.load_repository(path)
        self.page_history.load_repository(path)
        self.page_branches.load_repository(path)
        self.page_remotes.load_repository(path)
        self.page_stats.load_repository(path)
        self.page_ai.load_repository(path)

        # Update metadata statuses
        if path:
            self.status_bar.showMessage(f"Active Repository: {path}")
            # Update Active Branch name
            try:
                branches = GitEngine.get_branches(path)
                active_br = "Unknown"
                for br in branches:
                    if br["is_current"]:
                        active_br = br["name"]
                        break
                self.lbl_status_branch.setText(f"Active Branch: {active_br}")
            except Exception:
                self.lbl_status_branch.setText("Active Branch: None")
        else:
            self.status_bar.showMessage("No repository loaded.")
            self.lbl_status_branch.setText("Active Branch: None")

        # Load Git Version
        self.lbl_status_git_ver.setText(f"Git: {GitEngine.get_git_version()}")
        self.refresh_developer_console()

    def on_repo_selection_changed(self, idx):
        """Dropdown selector changed."""
        path = self.cmb_repo_selector.itemData(idx)
        self.select_active_repository(path)

    def on_repository_altered(self):
        """Callback for actions that change repo states (commit, branch checkout)."""
        self.select_active_repository(self.current_repo_path)

    def open_repository_dialog(self):
        """Folder dialog to track existing git folder."""
        dir_path = QFileDialog.getExistingDirectory(self, "Open Existing Git Repository")
        if dir_path:
            # Verify it has a .git folder
            git_folder = os.path.join(dir_path, ".git")
            if not os.path.exists(git_folder):
                QMessageBox.warning(self, "Not a Git Repository", 
                                    "The selected folder does not contain a '.git' directory.")
                return

            repo_name = os.path.basename(dir_path)
            add_repository(repo_name, dir_path)
            self.load_repository_list()

    def clone_repository_dialog(self):
        """Shows the clone dialog popup."""
        dlg = CloneDialog(self)
        if dlg.exec() == QDialog.Accepted:
            self.load_repository_list()

    def init_repository_dialog(self):
        """Folder dialog to run git init."""
        dir_path = QFileDialog.getExistingDirectory(self, "Select Folder to Initialize Git Repository")
        if dir_path:
            try:
                res = GitEngine.init_repository(dir_path)
                if res.is_success():
                    repo_name = os.path.basename(dir_path)
                    add_repository(repo_name, dir_path)
                    self.load_repository_list()
                    QMessageBox.information(self, "Success", f"Git repository initialized successfully at {dir_path}")
                else:
                    QMessageBox.critical(self, "Error", f"Failed to initialize repository:\n{res.stderr}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Initialization failed: {e}")
