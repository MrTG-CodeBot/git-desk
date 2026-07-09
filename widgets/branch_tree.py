from PySide6.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QStyledItemDelegate
from PySide6.QtGui import QPainter, QColor, QPen, QBrush
from PySide6.QtCore import Qt, QRect, QModelIndex
import datetime

class CommitGraphDelegate(QStyledItemDelegate):
    """
    Custom delegate to draw the visual git branch tracks and commit points
    on column 0 of the commit history table.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.commits_data = [] # List of commits, to look up lanes and link parents

    def set_commits_data(self, commits: list):
        self.commits_data = commits
        self.calculate_lanes()

    def calculate_lanes(self):
        """Computes lanes for branch visual lines linking parent-child relationships."""
        # Simple lane allocation algorithm
        self.lanes = {} # commit_hash -> lane_idx
        active_lanes = []
        
        for idx, commit in enumerate(self.commits_data):
            h = commit["hash"]
            parents = commit["parents"]
            
            # Find which lane this commit belongs to
            lane_idx = -1
            for l_idx, active_hash in enumerate(active_lanes):
                if active_hash == h:
                    lane_idx = l_idx
                    break
            
            if lane_idx == -1:
                lane_idx = len(active_lanes)
                active_lanes.append(h)
                
            self.lanes[h] = lane_idx
            
            # Update active lanes for next commits (replace this commit with its primary parent, 
            # and append secondary parents)
            if parents:
                active_lanes[lane_idx] = parents[0]
                for p in parents[1:]:
                    if p not in active_lanes:
                        active_lanes.append(p)
            else:
                # Remove lane if commit has no parents
                if h in active_lanes:
                    active_lanes.remove(h)

    def paint(self, painter, option, index):
        if index.column() != 0:
            super().paint(painter, option, index)
            return

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw cell background if selected
        if option.state & QStyledItemDelegate.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())

        # Colors for lanes
        lane_colors = [
            QColor("#5d8cfa"),  # blue
            QColor("#10b981"),  # emerald
            QColor("#f59e0b"),  # amber
            QColor("#ec4899"),  # pink
            QColor("#8b5cf6"),  # violet
            QColor("#3b82f6"),  # blue-grey
        ]

        row = index.row()
        if row >= len(self.commits_data):
            painter.restore()
            return
            
        commit = self.commits_data[row]
        h = commit["hash"]
        current_lane = self.lanes.get(h, 0)
        
        rect = option.rect
        x_center = rect.left() + 20 + current_lane * 15
        y_center = rect.top() + rect.height() // 2

        # Draw lines from previous/to next commits
        painter.setPen(QPen(QColor("#3b3d44"), 2))
        
        # 1. Draw vertical line from top to commit center
        if row > 0:
            painter.setPen(QPen(lane_colors[current_lane % len(lane_colors)], 2))
            painter.drawLine(x_center, rect.top(), x_center, y_center)
            
        # 2. Draw vertical line from commit center to bottom
        if row < len(self.commits_data) - 1:
            painter.setPen(QPen(lane_colors[current_lane % len(lane_colors)], 2))
            painter.drawLine(x_center, y_center, x_center, rect.bottom())

        # 3. Draw connection lines to parents (for branches/merges)
        parents = commit["parents"]
        for p in parents:
            p_lane = self.lanes.get(p)
            if p_lane is not None and p_lane != current_lane:
                painter.setPen(QPen(lane_colors[p_lane % len(lane_colors)], 2))
                p_x_center = rect.left() + 20 + p_lane * 15
                # Draw diagonal branch/merge link line
                painter.drawLine(x_center, y_center, p_x_center, rect.bottom())

        # Draw commit node dot
        painter.setPen(Qt.NoPen)
        node_color = lane_colors[current_lane % len(lane_colors)]
        painter.setBrush(QBrush(node_color))
        
        # Merge commits have larger ring, standard commits are standard dots
        if len(parents) > 1:
            painter.drawEllipse(x_center - 5, y_center - 5, 10, 10)
            painter.setBrush(QBrush(QColor("#1a1b1f")))
            painter.drawEllipse(x_center - 3, y_center - 3, 6, 6)
        else:
            painter.drawEllipse(x_center - 4, y_center - 4, 8, 8)

        painter.restore()

class BranchTreeWidget(QWidget):
    """
    Table widget displaying visual commit history logs.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Graph", "Hash", "Commit Message", "Author", "Date"])
        
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Interactive)
        self.table.horizontalHeader().resizeSection(0, 120)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(26)
        
        self.delegate = CommitGraphDelegate()
        self.table.setItemDelegateForColumn(0, self.delegate)

        layout.addWidget(self.table)

    def set_commits(self, commits: list):
        """Populates commit log items."""
        self.delegate.set_commits_data(commits)
        self.table.setRowCount(len(commits))
        
        for idx, commit in enumerate(commits):
            # Graph placeholder item (column 0 handled by delegate)
            self.table.setItem(idx, 0, QTableWidgetItem(""))
            
            # Hash item
            hash_item = QTableWidgetItem(commit["short_hash"])
            hash_item.setFlags(hash_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(idx, 1, hash_item)
            
            # Subject Message item
            subject_item = QTableWidgetItem(commit["subject"])
            subject_item.setFlags(subject_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(idx, 2, subject_item)
            
            # Author item
            author_item = QTableWidgetItem(commit["author"])
            author_item.setFlags(author_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(idx, 3, author_item)
            
            # Date item
            date_val = datetime.datetime.fromtimestamp(commit["timestamp"])
            date_str = date_val.strftime("%Y-%m-%d %H:%M")
            date_item = QTableWidgetItem(date_str)
            date_item.setFlags(date_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(idx, 4, date_item)
            
        self.table.viewport().update()
