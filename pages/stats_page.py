from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, 
                               QLabel, QListWidget, QListWidgetItem, QFrame, QScrollArea)
from PySide6.QtCore import Qt
from app.git.engine import GitEngine
from app.core.logger import logger
import os

class StatsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.repo_path = ""
        self.init_ui()

    def init_ui(self):
        # We wrap in scroll area to support varying screens
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")
        
        main_content = QWidget()
        self.main_layout = QVBoxLayout(main_content)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(15)

        # Header Title
        title_lbl = QLabel("Repository Statistics")
        title_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff;")
        self.main_layout.addWidget(title_lbl)

        # Grid layout for panels
        self.grid = QGridLayout()
        self.grid.setSpacing(15)
        self.main_layout.addLayout(self.grid)

        scroll.setWidget(main_content)
        
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll)

    def load_repository(self, repo_path: str):
        self.repo_path = repo_path
        self.refresh_stats()

    def refresh_stats(self):
        """Calculates and renders repository analysis metrics."""
        if not self.repo_path:
            return

        # Clear existing items in grid
        for i in reversed(range(self.grid.count())):
            widget = self.grid.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()

        try:
            commits = GitEngine.get_history(self.repo_path, limit=500)
            
            # 1. Contributor statistics
            contributors = {}
            for c in commits:
                author = c["author"]
                contributors[author] = contributors.get(author, 0) + 1
                
            sorted_contributors = sorted(contributors.items(), key=lambda x: x[1], reverse=True)

            # 2. File and language statistics
            languages = {}
            largest_files = []
            
            # Limit count to save performance
            f_count = 0
            for root, dirs, files in os.walk(self.repo_path):
                if ".git" in root:
                    continue
                for f in files:
                    fp = os.path.join(root, f)
                    try:
                        ext = os.path.splitext(f)[1].lower() or "no extension"
                        f_size = os.path.getsize(fp)
                        
                        languages[ext] = languages.get(ext, 0) + f_size
                        largest_files.append((f, f_size))
                        
                        f_count += 1
                        if f_count > 1000: # safety cutoff
                            break
                    except OSError:
                        pass
                if f_count > 1000:
                    break

            largest_files = sorted(largest_files, key=lambda x: x[1], reverse=True)[:5]
            
            # RENDER CARDS

            # Panel 1: Top Contributors
            card1 = QFrame()
            card1.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 8px; padding: 10px;")
            c1_layout = QVBoxLayout(card1)
            lbl1 = QLabel("TOP CONTRIBUTORS")
            lbl1.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
            c1_layout.addWidget(lbl1)
            
            lst1 = QListWidget()
            lst1.setStyleSheet("border: none; background: transparent;")
            for name, count in sorted_contributors[:5]:
                lst1.addItem(QListWidgetItem(f"{name} — {count} commits"))
            c1_layout.addWidget(lst1)
            self.grid.addWidget(card1, 0, 0)

            # Panel 2: Language Distribution
            card2 = QFrame()
            card2.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 8px; padding: 10px;")
            c2_layout = QVBoxLayout(card2)
            lbl2 = QLabel("LANGUAGE SIZE DISTRIBUTION")
            lbl2.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
            c2_layout.addWidget(lbl2)
            
            lst2 = QListWidget()
            lst2.setStyleSheet("border: none; background: transparent;")
            sorted_langs = sorted(languages.items(), key=lambda x: x[1], reverse=True)[:5]
            for ext, bytes_val in sorted_langs:
                mb_val = bytes_val / (1024 * 1024)
                lst2.addItem(QListWidgetItem(f"{ext} — {mb_val:.2f} MB"))
            c2_layout.addWidget(lst2)
            self.grid.addWidget(card2, 0, 1)

            # Panel 3: Largest Files
            card3 = QFrame()
            card3.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 8px; padding: 10px;")
            c3_layout = QVBoxLayout(card3)
            lbl3 = QLabel("LARGEST FILES IN TREE")
            lbl3.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
            c3_layout.addWidget(lbl3)
            
            lst3 = QListWidget()
            lst3.setStyleSheet("border: none; background: transparent;")
            for name, bytes_val in largest_files:
                size_str = f"{bytes_val / 1024:.1f} KB" if bytes_val < 1024*1024 else f"{bytes_val / (1024*1024):.1f} MB"
                lst3.addItem(QListWidgetItem(f"{name} — {size_str}"))
            c3_layout.addWidget(lst3)
            self.grid.addWidget(card3, 1, 0)

            # Panel 4: Summary Metrics
            card4 = QFrame()
            card4.setStyleSheet("background-color: #1d1e22; border: 1px solid #2a2b2f; border-radius: 8px; padding: 10px;")
            c4_layout = QVBoxLayout(card4)
            lbl4 = QLabel("SUMMARY GENERAL METRICS")
            lbl4.setStyleSheet("color: #5d8cfa; font-weight: bold; font-size: 11px;")
            c4_layout.addWidget(lbl4)
            
            # Simple aggregations
            total_commits = len(commits)
            total_authors = len(contributors)
            
            c4_layout.addWidget(QLabel(f"Total Analysed Commits: {total_commits}"))
            c4_layout.addWidget(QLabel(f"Total Unique Contributors: {total_authors}"))
            c4_layout.addWidget(QLabel(f"Files Monitored: {f_count}"))
            c4_layout.addStretch()
            self.grid.addWidget(card4, 1, 1)

        except Exception as e:
            logger.error(f"Failed to generate statistics: {e}")
