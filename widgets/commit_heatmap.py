from PySide6.QtCore import QSize, Qt, QDate
from PySide6.QtGui import QPainter, QColor, QBrush, QPen
from PySide6.QtWidgets import QWidget
import datetime

class CommitHeatmap(QWidget):
    """
    A custom QWidget that renders a GitHub-style 52-week activity heatmap.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.commit_data = {}  # Format: {"YYYY-MM-DD": count}
        self.setMinimumSize(QSize(620, 110))
        
    def set_data(self, commit_timestamps: list):
        """Updates data and triggers repaint. Inputs: list of unix timestamps."""
        self.commit_data = {}
        for ts in commit_timestamps:
            try:
                date_str = datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
                self.commit_data[date_str] = self.commit_data.get(date_str, 0) + 1
            except Exception:
                continue
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Colors for intensity levels
        colors = [
            QColor("#2a2b2f"),  # Level 0 (no commits)
            QColor("#0e4429"),  # Level 1
            QColor("#006d32"),  # Level 2
            QColor("#26a641"),  # Level 3
            QColor("#39d353")   # Level 4+
        ]
        
        cell_size = 8
        cell_spacing = 2
        
        # Start drawing 52 weeks back
        current_date = QDate.currentDate()
        start_date = current_date.addDays(-364)  # 52 weeks ago
        
        # Adjust start_date to be the beginning of the week (Sunday/Monday)
        # Qt: Monday = 1, Sunday = 7
        day_of_week = start_date.dayOfWeek()
        if day_of_week != 7:  # Adjust to preceding Sunday
            start_date = start_date.addDays(-day_of_week)
            
        x_offset = 25
        y_offset = 15
        
        # Draw day of week labels
        painter.setPen(QColor("#8c8d94"))
        painter.setFont(self.font())
        day_labels = {2: "Tue", 4: "Thu", 6: "Sat"}
        for day, label in day_labels.items():
            painter.drawText(2, y_offset + day * (cell_size + cell_spacing) - 1, label)

        # Iterate over weeks
        draw_date = start_date
        for week in range(53):
            # Draw month labels at top of columns if it's the start of a month
            if draw_date.day() <= 7 and week > 0:
                month_name = draw_date.toString("MMM")
                painter.drawText(x_offset + week * (cell_size + cell_spacing), 10, month_name)

            for day in range(7):
                date_str = draw_date.toString("yyyy-MM-dd")
                count = self.commit_data.get(date_str, 0)
                
                # Determine color level
                if count == 0:
                    level = 0
                elif count <= 2:
                    level = 1
                elif count <= 4:
                    level = 2
                elif count <= 7:
                    level = 3
                else:
                    level = 4
                    
                color = colors[level]
                
                x = x_offset + week * (cell_size + cell_spacing)
                y = y_offset + day * (cell_size + cell_spacing)
                
                # Draw square cell
                painter.fillRect(x, y, cell_size, cell_size, QBrush(color))
                
                # Advance date by 1 day
                draw_date = draw_date.addDays(1)
                
        # Draw Legend at bottom right
        legend_x = self.width() - 110
        legend_y = self.height() - 12
        painter.drawText(legend_x - 30, legend_y + 8, "Less")
        for idx, col in enumerate(colors):
            painter.fillRect(legend_x + idx * 11, legend_y, 8, 8, QBrush(col))
        painter.drawText(legend_x + 58, legend_y + 8, "More")
        
        painter.end()
