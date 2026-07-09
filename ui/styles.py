def get_dark_stylesheet():
    """
    Returns a complete, highly polished Fluent/Material-inspired Dark Mode stylesheet for PySide6.
    """
    return """
    /* Global Defaults */
    QWidget {
        background-color: #1a1b1f;
        color: #e3e2e6;
        font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, "Segoe UI Roboto", Helvetica, Arial, sans-serif;
        font-size: 13px;
        border: none;
    }
    
    QMainWindow {
        background-color: #121316;
    }

    /* Scrollbars */
    QScrollBar:vertical {
        background-color: #1a1b1f;
        width: 10px;
        margin: 0px;
        border-radius: 5px;
    }
    QScrollBar::handle:vertical {
        background-color: #3b3d44;
        min-height: 20px;
        border-radius: 5px;
    }
    QScrollBar::handle:vertical:hover {
        background-color: #4b4e57;
    }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }

    QScrollBar:horizontal {
        background-color: #1a1b1f;
        height: 10px;
        margin: 0px;
        border-radius: 5px;
    }
    QScrollBar::handle:horizontal {
        background-color: #3b3d44;
        min-width: 20px;
        border-radius: 5px;
    }
    QScrollBar::handle:horizontal:hover {
        background-color: #4b4e57;
    }
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
        width: 0px;
    }

    /* Input Fields */
    QLineEdit, QTextEdit, QPlainTextEdit {
        background-color: #212226;
        color: #e3e2e6;
        border: 1px solid #3b3d44;
        border-radius: 6px;
        padding: 6px 10px;
        selection-background-color: #395aa3;
    }
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
        border: 2px solid #5d8cfa;
        background-color: #26282e;
    }

    /* Buttons */
    QPushButton {
        background-color: #2b2d35;
        color: #e3e2e6;
        border: 1px solid #3b3d44;
        border-radius: 6px;
        padding: 6px 14px;
        font-weight: 500;
    }
    QPushButton:hover {
        background-color: #3b3d44;
        border-color: #4b4e57;
    }
    QPushButton:pressed {
        background-color: #212226;
    }
    QPushButton:disabled {
        color: #6a6b70;
        background-color: #1c1d21;
        border-color: #25262a;
    }

    /* Primary Accent Button */
    QPushButton#primaryButton {
        background-color: #395aa3;
        color: #ffffff;
        border: 1px solid #4a6cb3;
    }
    QPushButton#primaryButton:hover {
        background-color: #4366b3;
    }
    QPushButton#primaryButton:pressed {
        background-color: #314f8f;
    }

    /* Danger Button */
    QPushButton#dangerButton {
        background-color: #8c2a2a;
        color: #ffffff;
        border: 1px solid #a33838;
    }
    QPushButton#dangerButton:hover {
        background-color: #9e3333;
    }
    QPushButton#dangerButton:pressed {
        background-color: #732222;
    }

    /* Left Sidebar Navigation Menu */
    QFrame#sidebarFrame {
        background-color: #17181c;
        border-right: 1px solid #2a2b2f;
    }
    
    QPushButton#sidebarButton {
        background-color: transparent;
        color: #a9abb3;
        border: none;
        border-radius: 6px;
        padding: 8px 12px;
        text-align: left;
        font-size: 13px;
    }
    QPushButton#sidebarButton:hover {
        background-color: #212226;
        color: #e3e2e6;
    }
    QPushButton#sidebarButton:checked {
        background-color: #2b2d35;
        color: #5d8cfa;
        font-weight: bold;
    }

    /* Table & List views */
    QTreeView, QTableView, QListView {
        background-color: #1d1e22;
        border: 1px solid #2a2b2f;
        border-radius: 8px;
        gridline-color: #2a2b2f;
        selection-background-color: #262f45;
        selection-color: #e3e2e6;
        padding: 4px;
    }
    QHeaderView::section {
        background-color: #222328;
        color: #b9bbc3;
        padding: 6px;
        border: none;
        border-bottom: 1px solid #2a2b2f;
        font-weight: bold;
    }
    QHeaderView {
        background-color: transparent;
    }
    
    /* Dialog Boxes */
    QDialog {
        background-color: #1a1b1f;
    }

    /* Groupbox & Tab Bars */
    QGroupBox {
        border: 1px solid #2a2b2f;
        border-radius: 8px;
        margin-top: 12px;
        padding-top: 14px;
        font-weight: bold;
        color: #5d8cfa;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 10px;
        padding: 0 4px;
    }

    QTabWidget::pane {
        border: 1px solid #2a2b2f;
        background-color: #1d1e22;
        border-radius: 8px;
        top: -1px;
    }
    QTabBar::tab {
        background-color: #17181c;
        border: 1px solid #2a2b2f;
        border-bottom: none;
        padding: 8px 16px;
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
        margin-right: 2px;
        color: #a9abb3;
    }
    QTabBar::tab:hover {
        background-color: #212226;
        color: #e3e2e6;
    }
    QTabBar::tab:selected {
        background-color: #1d1e22;
        border-bottom: 1px solid #1d1e22;
        color: #5d8cfa;
        font-weight: bold;
    }

    /* Splitters */
    QSplitter::handle {
        background-color: #2a2b2f;
    }
    QSplitter::handle:hover {
        background-color: #5d8cfa;
    }
    
    /* Comboboxes */
    QComboBox {
        background-color: #212226;
        border: 1px solid #3b3d44;
        border-radius: 6px;
        padding: 6px 12px;
        color: #e3e2e6;
        min-width: 80px;
    }
    QComboBox:hover {
        background-color: #25262c;
    }
    QComboBox::drop-down {
        border: none;
        width: 24px;
    }
    QComboBox QAbstractItemView {
        background-color: #212226;
        border: 1px solid #3b3d44;
        selection-background-color: #395aa3;
        selection-color: #ffffff;
    }

    /* Custom Labels and Headers */
    QLabel#titleLabel {
        font-size: 18px;
        font-weight: bold;
        color: #ffffff;
    }
    QLabel#sectionLabel {
        font-size: 14px;
        font-weight: 600;
        color: #5d8cfa;
    }
    QLabel#subText {
        font-size: 11px;
        color: #8c8d94;
    }

    /* Status Bar */
    QStatusBar {
        background-color: #121316;
        border-top: 1px solid #2a2b2f;
        color: #a9abb3;
        font-size: 11px;
    }
    QStatusBar::item {
        border: none;
    }
    """
