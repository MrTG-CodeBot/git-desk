from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, 
                               QLabel, QPushButton, QFrame, QListWidget, QListWidgetItem, QSizePolicy)
from PySide6.QtCore import Qt, Signal
from app.widgets.commit_heatmap import CommitHeatmap
from app.git.engine import GitEngine
from app.core.logger import logger
import os

class DashboardPage(QWidget):
    # Signals to parent window to trigger actions
    open_repo_requested = Signal()
    clone_repo_requested = Signal()
    init_repo_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.repo_path = ""
        self.init_ui()

    def init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(15)

        # 1. Setup Stack Views (Empty State vs Repo State)
        self.empty_state_widget = QWidget()
        self.setup_empty_state_ui()
        self.main_layout.addWidget(self.empty_state_widget)

        self.repo_state_widget = QWidget()
        self.setup_repo_state_ui()
        self.main_layout.addWidget(self.repo_state_widget)

        # Show empty state by default
        self.show_empty_state()

    def setup_empty_state_ui(self):
        layout = QVBoxLayout(self.empty_state_widget)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(25)

        # Beautiful welcome banner
        title_label = QLabel("Welcome to GitSphere")
        title_label.setObjectName("titleLabel")
        title_label.setStyleSheet("font-size: 28px; font-weight: bold; color: #5d8cfa;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        sub_label = QLabel("Every Git command. Exposed through a stunning interface. Fully asynchronous.")
        sub_label.setStyleSheet("font-size: 14px; color: #a9abb3;")
        sub_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(sub_label)

        # Actions Panel
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(20)
        actions_layout.setAlignment(Qt.AlignCenter)

        # Buttons
        btn_open = QPushButton("Open Repository")
        btn_open.setMinimumSize(180, 50)
        btn_open.setStyleSheet("font-size: 14px; font-weight: bold;")
        btn_open.clicked.connect(self.open_repo_requested.emit)

        btn_clone = QPushButton("Clone Repository")
        btn_clone.setObjectName("primaryButton")
        btn_clone.setMinimumSize(180, 50)
        btn_clone.setStyleSheet("font-size: 14px; font-weight: bold;")
        btn_clone.clicked.connect(self.clone_repo_requested.emit)

        btn_init = QPushButton("Create New Repository")
        btn_init.setMinimumSize(180, 50)
        btn_init.setStyleSheet("font-size: 14px; font-weight: bold;")
        btn_init.clicked.connect(self.init_repo_requested.emit)

        actions_layout.addWidget(btn_open)
        actions_layout.addWidget(btn_clone)
        actions_layout.addWidget(btn_init)
        
        layout.addLayout(actions_layout)

    def setup_repo_state_ui(self):
        layout = QVBoxLayout(self.repo_state_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)

        # Header Title
        self.lbl_repo_name = QLabel("Repository Name")
        self.lbl_repo_name.setObjectName("titleLabel")
        self.lbl_repo_name.setStyleSheet("font-size: 22px; font-weight: 700;")
        layout.addWidget(self.lbl_repo_name)

        # Grid of Cards
        cards_layout = QGridLayout()
        cards_layout.setSpacing(15)

        # Card 1: Repo Path & Details
        self.card_details = QFrame()
        self.card_details.setObjectName("detailsCard")
        self.card_details.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 8px;")
        card1_layout = QVBoxLayout(self.card_details)
        card1_layout.setContentsMargins(15, 15, 15, 15)
        
        lbl_head = QLabel("REPOSITORY METADATA")
        lbl_head.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        card1_layout.addWidget(lbl_head)
        
        self.lbl_path = QLabel("Path: ")
        self.lbl_path.setWordWrap(True)
        self.lbl_branch = QLabel("Active Branch: ")
        self.lbl_remote = QLabel("Remote Target: ")
        self.lbl_git_version = QLabel("Git Version: ")
        
        card1_layout.addWidget(self.lbl_path)
        card1_layout.addWidget(self.lbl_branch)
        card1_layout.addWidget(self.lbl_remote)
        card1_layout.addWidget(self.lbl_git_version)
        card1_layout.addStretch()

        # Card 2: Stats Counts
        self.card_stats = QFrame()
        self.card_stats.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 8px;")
        card2_layout = QVBoxLayout(self.card_stats)
        card2_layout.setContentsMargins(15, 15, 15, 15)
        
        lbl_head2 = QLabel("REPOSITORY METRICS")
        lbl_head2.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        card2_layout.addWidget(lbl_head2)
        
        self.lbl_branch_count = QLabel("Branches: 0")
        self.lbl_tag_count = QLabel("Tags: 0")
        self.lbl_stash_count = QLabel("Stash Items: 0")
        self.lbl_repo_size = QLabel("Directory Size: Calculating...")
        
        card2_layout.addWidget(self.lbl_branch_count)
        card2_layout.addWidget(self.lbl_tag_count)
        card2_layout.addWidget(self.lbl_stash_count)
        card2_layout.addWidget(self.lbl_repo_size)
        card2_layout.addStretch()

        cards_layout.addWidget(self.card_details, 0, 0)
        cards_layout.addWidget(self.card_stats, 0, 1)
        layout.addLayout(cards_layout)

        # Commit Heatmap Panel
        heatmap_frame = QFrame()
        heatmap_frame.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 8px;")
        heatmap_layout = QVBoxLayout(heatmap_frame)
        heatmap_layout.setContentsMargins(15, 15, 15, 15)
        
        lbl_heat_title = QLabel("COMMIT FREQUENCY (LAST 12 MONTHS)")
        lbl_heat_title.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        heatmap_layout.addWidget(lbl_heat_title)
        
        self.heatmap = CommitHeatmap()
        heatmap_layout.addWidget(self.heatmap)
        layout.addWidget(heatmap_frame)

        # Recent Commits Panel
        commits_frame = QFrame()
        commits_frame.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 8px;")
        commits_layout = QVBoxLayout(commits_frame)
        commits_layout.setContentsMargins(15, 15, 15, 15)
        
        lbl_commits_title = QLabel("RECENT COMMIT LOGS")
        lbl_commits_title.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
        commits_layout.addWidget(lbl_commits_title)
        
        self.lst_recent_commits = QListWidget()
        self.lst_recent_commits.setStyleSheet("border: none; background: transparent;")
        self.lst_recent_commits.setFixedHeight(120)
        commits_layout.addWidget(self.lst_recent_commits)
        layout.addWidget(commits_frame)

    def show_empty_state(self):
        self.empty_state_widget.setVisible(True)
        self.repo_state_widget.setVisible(False)

    def show_repo_state(self):
        self.empty_state_widget.setVisible(False)
        self.repo_state_widget.setVisible(True)

    def load_repository(self, repo_path: str):
        """Loads and updates UI metrics for the given repository path."""
        if not repo_path or not os.path.exists(repo_path):
            self.show_empty_state()
            return
            
        self.repo_path = repo_path
        self.show_repo_state()

        # Update metadata
        repo_name = os.path.basename(repo_path)
        self.lbl_repo_name.setText(repo_name)
        self.lbl_path.setText(f"Path: {repo_path}")
        
        # Git execution queries
        try:
            # Active branch
            branches = GitEngine.get_branches(repo_path)
            active_branch = "None"
            for br in branches:
                if br["is_current"]:
                    active_branch = br["name"]
                    break
            self.lbl_branch.setText(f"Active Branch: {active_branch}")
            self.lbl_branch_count.setText(f"Total Branches: {len(branches)}")
            
            # Remotes
            remotes = GitEngine.get_remotes(repo_path)
            remote_str = "None"
            if remotes:
                remote_str = f"{remotes[0]['name']} ({remotes[0]['url']})"
            self.lbl_remote.setText(f"Remote Target: {remote_str}")
            
            # Git version
            self.lbl_git_version.setText(f"Git Version: {GitEngine.get_git_version()}")
            
            # Tags and stashes
            tags = GitEngine.get_tags(repo_path)
            stashes = GitEngine.get_stashes(repo_path)
            self.lbl_tag_count.setText(f"Total Tags: {len(tags)}")
            self.lbl_stash_count.setText(f"Stash Items: {len(stashes)}")
            
            # Commit history loading for heatmap & recent activity
            commits = GitEngine.get_history(repo_path, limit=200)
            self.lst_recent_commits.clear()
            
            # Display last 5 commits
            for commit in commits[:5]:
                item_text = f"[{commit['short_hash']}] {commit['subject']} — {commit['author']} (just now)"
                # In real life, calculate elapsed time since commit['timestamp']
                item = QListWidgetItem(item_text)
                self.lst_recent_commits.addItem(item)
                
            # Heatmap data
            timestamps = [c["timestamp"] for c in commits]
            self.heatmap.set_data(timestamps)

            # Folder Size calculations (approximate, non-blocking could be better, but small folders are fast)
            size_bytes = 0
            count = 0
            for root, dirs, files in os.walk(repo_path):
                # skip .git folder size calculation to save massive time
                if ".git" in root:
                    continue
                for f in files:
                    fp = os.path.join(root, f)
                    try:
                        size_bytes += os.path.getsize(fp)
                        count += 1
                        if count > 500: # Limit check to prevent freezes on massive structures
                            break
                    except OSError:
                        pass
            
            size_mb = size_bytes / (1024 * 1024)
            self.lbl_repo_size.setText(f"Directory Size: {size_mb:.2f} MB")

        except Exception as e:
            logger.error(f"Error loading repository on Dashboard: {e}")
