from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QListWidget, 
                               QPushButton, QLineEdit, QLabel, QSplitter, QMessageBox, QInputDialog)
from PySide6.QtCore import Qt, Signal
from app.git.engine import GitEngine
from app.core.logger import logger

class BranchesPage(QWidget):
    # Signals to main window
    branch_updated = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.repo_path = ""
        self.active_branch = ""
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Header Title
        title_lbl = QLabel("Branch Manager")
        title_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff;")
        layout.addWidget(title_lbl)

        # Splitter dividing list and detail/operations pane
        splitter = QSplitter(Qt.Horizontal)

        # Left Panel (Branch Lists)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        lbl_local = QLabel("LOCAL BRANCHES")
        lbl_local.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        left_layout.addWidget(lbl_local)
        
        self.lst_local = QListWidget()
        self.lst_local.setStyleSheet("QListWidget { background-color: #1d1e22; border-radius: 6px; }")
        self.lst_local.itemClicked.connect(self.on_local_branch_selected)
        left_layout.addWidget(self.lst_local)

        lbl_remote = QLabel("REMOTE BRANCHES")
        lbl_remote.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        left_layout.addWidget(lbl_remote)

        self.lst_remote = QListWidget()
        self.lst_remote.setStyleSheet("QListWidget { background-color: #1d1e22; border-radius: 6px; }")
        self.lst_remote.itemClicked.connect(self.on_remote_branch_selected)
        left_layout.addWidget(self.lst_remote)

        splitter.addWidget(left_widget)

        # Right Panel (Operations Card)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(10, 0, 0, 0)
        right_layout.setSpacing(15)

        # Create branch sub-card
        create_group = QWidget()
        create_group.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 6px; padding: 10px;")
        create_layout = QVBoxLayout(create_group)
        
        lbl_c = QLabel("CREATE BRANCH")
        lbl_c.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        create_layout.addWidget(lbl_c)

        self.txt_new_branch = QLineEdit()
        self.txt_new_branch.setPlaceholderText("New branch name...")
        create_layout.addWidget(self.txt_new_branch)

        self.btn_create = QPushButton("Create off Active HEAD")
        self.btn_create.setObjectName("primaryButton")
        self.btn_create.clicked.connect(self.create_branch)
        create_layout.addWidget(self.btn_create)

        right_layout.addWidget(create_group)

        # Branch detail overview actions
        self.detail_group = QWidget()
        self.detail_group.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 6px; padding: 10px;")
        detail_layout = QVBoxLayout(self.detail_group)
        
        self.lbl_selected_title = QLabel("Select a branch")
        self.lbl_selected_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff;")
        detail_layout.addWidget(self.lbl_selected_title)

        self.lbl_tracking = QLabel("Tracking: None")
        detail_layout.addWidget(self.lbl_tracking)

        detail_layout.addSpacing(10)

        # Action Buttons
        self.btn_checkout = QPushButton("Checkout Branch")
        self.btn_checkout.clicked.connect(self.checkout_branch)
        detail_layout.addWidget(self.btn_checkout)

        self.btn_rename = QPushButton("Rename Branch")
        self.btn_rename.clicked.connect(self.rename_branch)
        detail_layout.addWidget(self.btn_rename)

        self.btn_merge = QPushButton("Merge into Active")
        self.btn_merge.clicked.connect(self.merge_branch)
        detail_layout.addWidget(self.btn_merge)

        self.btn_delete = QPushButton("Delete Branch")
        self.btn_delete.setObjectName("dangerButton")
        self.btn_delete.clicked.connect(self.delete_branch)
        detail_layout.addWidget(self.btn_delete)

        right_layout.addWidget(self.detail_group)
        right_layout.addStretch()

        splitter.addWidget(right_widget)
        splitter.setSizes([300, 400])
        layout.addWidget(splitter)

        self.selected_branch_name = ""
        self.selected_is_remote = False
        self.disable_actions()

    def load_repository(self, repo_path: str):
        self.repo_path = repo_path
        self.refresh_branches()

    def refresh_branches(self):
        """Fetches branches and updates the list widgets."""
        if not self.repo_path:
            return

        self.lst_local.clear()
        self.lst_remote.clear()
        self.disable_actions()

        try:
            branches = GitEngine.get_branches(self.repo_path)
            for br in branches:
                name = br["name"]
                is_current = br["is_current"]
                
                if br["is_remote"]:
                    clean_name = name.replace("remotes/", "")
                    self.lst_remote.addItem(clean_name)
                else:
                    display_name = f"* {name}" if is_current else name
                    self.lst_local.addItem(display_name)
                    if is_current:
                        self.active_branch = name
                        
        except Exception as e:
            logger.error(f"Failed to refresh branch lists: {e}")

    def on_local_branch_selected(self, item):
        self.lst_remote.clearSelection()
        name = item.text()
        if name.startswith("* "):
            name = name[2:]
            
        self.selected_branch_name = name
        self.selected_is_remote = False
        self.enable_actions(name)

    def on_remote_branch_selected(self, item):
        self.lst_local.clearSelection()
        name = item.text()
        self.selected_branch_name = name
        self.selected_is_remote = True
        self.enable_actions(name, is_remote=True)

    def disable_actions(self):
        self.detail_group.setEnabled(False)
        self.lbl_selected_title.setText("Select a branch")
        self.lbl_tracking.setText("Tracking: -")

    def enable_actions(self, branch_name: str, is_remote: bool = False):
        self.detail_group.setEnabled(True)
        self.lbl_selected_title.setText(branch_name)
        
        # Determine tracking info
        try:
            branches = GitEngine.get_branches(self.repo_path)
            tracking_info = "None"
            for br in branches:
                name = br["name"].replace("remotes/", "") if br["is_remote"] else br["name"]
                if name == branch_name:
                    tracking_info = br["tracking"] or "None"
                    break
            self.lbl_tracking.setText(f"Tracking Upstream: {tracking_info}")
        except Exception:
            pass

        # Configure button restrictions
        is_active = (branch_name == self.active_branch)
        self.btn_checkout.setEnabled(not is_active)
        self.btn_rename.setEnabled(not is_remote and not is_active)
        self.btn_delete.setEnabled(not is_active)
        self.btn_merge.setEnabled(not is_active)

    def checkout_branch(self):
        if not self.repo_path or not self.selected_branch_name:
            return
            
        try:
            res = GitEngine.checkout(self.repo_path, self.selected_branch_name)
            if res.is_success():
                self.refresh_branches()
                self.branch_updated.emit()
                QMessageBox.information(self, "Success", f"Switched to branch {self.selected_branch_name}")
            else:
                QMessageBox.critical(self, "Error", f"Failed to checkout:\n{res.stderr}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Checkout failed: {e}")

    def create_branch(self):
        name = self.txt_new_branch.text().strip()
        if not name:
            QMessageBox.warning(self, "Input Error", "Please provide a branch name.")
            return

        try:
            res = GitEngine.create_branch(self.repo_path, name)
            if res.is_success():
                self.txt_new_branch.clear()
                self.refresh_branches()
                self.branch_updated.emit()
                QMessageBox.information(self, "Success", f"Branch {name} created successfully.")
            else:
                QMessageBox.critical(self, "Error", f"Failed to create branch:\n{res.stderr}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed: {e}")

    def rename_branch(self):
        if not self.repo_path or not self.selected_branch_name:
            return

        new_name, ok = QInputDialog.getText(self, "Rename Branch", f"Enter new name for '{self.selected_branch_name}':")
        if not ok or not new_name.strip():
            return
            
        new_name = new_name.strip()
        try:
            # git branch -m old new
            res = execute_git_cmd(["branch", "-m", self.selected_branch_name, new_name], cwd=self.repo_path)
            if res.is_success():
                self.refresh_branches()
                self.branch_updated.emit()
                QMessageBox.information(self, "Success", "Branch renamed successfully.")
            else:
                QMessageBox.critical(self, "Error", f"Failed to rename branch:\n{res.stderr}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Rename failed: {e}")

    def delete_branch(self):
        if not self.repo_path or not self.selected_branch_name:
            return

        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete branch '{self.selected_branch_name}'?\nThis action cannot be undone.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        try:
            res = GitEngine.delete_branch(self.repo_path, self.selected_branch_name, force=True)
            if res.is_success():
                self.refresh_branches()
                self.branch_updated.emit()
                QMessageBox.information(self, "Success", f"Branch {self.selected_branch_name} deleted.")
            else:
                QMessageBox.critical(self, "Error", f"Failed to delete branch:\n{res.stderr}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Delete failed: {e}")

    def merge_branch(self):
        if not self.repo_path or not self.selected_branch_name:
            return

        reply = QMessageBox.question(
            self, "Confirm Merge",
            f"Do you want to merge '{self.selected_branch_name}' into active branch '{self.active_branch}'?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        try:
            res = GitEngine.merge(self.repo_path, self.selected_branch_name)
            if res.is_success():
                self.refresh_branches()
                self.branch_updated.emit()
                QMessageBox.information(self, "Merge Complete", f"Merged '{self.selected_branch_name}' successfully.")
            else:
                # Conflict check
                if "CONFLICT" in res.stdout or "CONFLICT" in res.stderr:
                    QMessageBox.warning(self, "Conflicts Detected", "Conflicts occurred during merge. Please open the Working Tree page to resolve them.")
                else:
                    QMessageBox.critical(self, "Error", f"Merge failed:\n{res.stderr}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Merge execution failed: {e}")
