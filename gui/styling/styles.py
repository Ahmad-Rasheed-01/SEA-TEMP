from PyQt5.QtWidgets import QApplication

def apply_styles(widget):
    """
    Apply application-wide styles to the widget.
    
    Args:
        widget: The widget to apply styles to.
    """
    # Set the application style
    widget.setStyleSheet("""
        QMainWindow {
            background-color: #2D3250;
        }
        
        QWidget {
            background-color: #2D3250;
            color: #FFFFFF;
        }
        
        QGroupBox {
            border: 1px solid #676F9D;
            border-radius: 5px;
            margin-top: 10px;
            font-weight: bold;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top center;
            padding: 0 5px;
        }
        
        QPushButton {
            background-color: #676F9D;
            color: #FFFFFF;
            border: none;
            border-radius: 3px;
            padding: 5px 10px;
        }
        
        QPushButton:hover {
            background-color: #7C84B4;
        }
        
        QPushButton:pressed {
            background-color: #535B7E;
        }
        
        QPushButton:disabled {
            background-color: #3A3F5F;
            color: #888888;
        }
        
        QLineEdit {
            background-color: #1E2235;
            color: #FFFFFF;
            border: 1px solid #676F9D;
            border-radius: 3px;
            padding: 3px;
        }
        
        QTextEdit {
            background-color: #1E2235;
            color: #FFFFFF;
            border: 1px solid #676F9D;
            border-radius: 3px;
        }
        
        QProgressBar {
            border: 1px solid #676F9D;
            border-radius: 5px;
            background-color: #1E2235;
            text-align: center;
            color: #FFFFFF;
            font-weight: bold;
            height: 20px;
        }
        
        QProgressBar::chunk {
            background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                                      stop: 0 #7C84B4, stop: 1 #676F9D);
            border-radius: 4px;
            margin: 1px;
        }
        
        QTabWidget::pane {
            border: 1px solid #676F9D;
            border-radius: 3px;
        }
        
        QTabBar::tab {
            background-color: #2D3250;
            color: #AAAAAA;
            border: 1px solid #676F9D;
            border-bottom: none;
            border-top-left-radius: 3px;
            border-top-right-radius: 3px;
            padding: 5px 10px;
        }
        
        QTabBar::tab:selected {
            background-color: #3A3F5F;
            color: #FFFFFF;
        }
        
        QTreeWidget {
            background-color: #1E2235;
            color: #FFFFFF;
            border: 1px solid #676F9D;
            border-radius: 3px;
        }
        
        QTreeWidget::item:selected {
            background-color: #676F9D;
        }
        
        QCheckBox {
            spacing: 5px;
        }
        
        QCheckBox::indicator {
            width: 15px;
            height: 15px;
        }
        
        QCheckBox::indicator:unchecked {
            border: 1px solid #676F9D;
            background-color: #1E2235;
        }
        
        QCheckBox::indicator:checked {
            border: 1px solid #676F9D;
            background-color: #676F9D;
        }
        
        /* Modern flat scrollbar styling */
        QScrollBar:vertical {
            background-color: #1E2235;
            width: 12px;
            border: none;
            border-radius: 6px;
            margin: 8px 0px 8px 0px;
        }
        
        QScrollBar::handle:vertical {
            background-color: #676F9D;
            border: none;
            border-radius: 4px;
            min-height: 10px;
            margin: 2px;
        }
        
        QScrollBar::handle:vertical:hover {
            background-color: #7C84B4;
        }
        
        QScrollBar::handle:vertical:pressed {
            background-color: #535B7E;
        }
        
        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical {
            border: none;
            background: none;
            height: 0px;
        }
        
        QScrollBar::add-page:vertical,
        QScrollBar::sub-page:vertical {
            background: none;
        }
        
        QScrollBar:horizontal {
            background-color: #1E2235;
            height: 12px;
            border: none;
            border-radius: 6px;
            margin: 0px 8px 0px 8px;
        }
        
        QScrollBar::handle:horizontal {
            background-color: #676F9D;
            border: none;
            border-radius: 4px;
            min-width: 10px;
            margin: 2px;
        }
        
        QScrollBar::handle:horizontal:hover {
            background-color: #7C84B4;
        }
        
        QScrollBar::handle:horizontal:pressed {
            background-color: #535B7E;
        }
        
        QScrollBar::add-line:horizontal,
        QScrollBar::sub-line:horizontal {
            border: none;
            background: none;
            width: 0px;
        }
        
        QScrollBar::add-page:horizontal,
        QScrollBar::sub-page:horizontal {
            background: none;
        }
        
        /* Modern Menu Bar Styling */
        QMenuBar {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #3A3F5F, stop:1 #2D3250);
            color: #FFFFFF;
            border: none;
            border-bottom: 1px solid #676F9D;
            padding: 2px 0px;
            font-size: 13px;
            font-weight: 500;
        }
        
        QMenuBar::item {
            background: transparent;
            color: #FFFFFF;
            padding: 6px 12px;
            margin: 0px 2px;
            border-radius: 4px;
        }
        
        QMenuBar::item:selected {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 rgba(74, 144, 226, 0.3), stop:1 rgba(74, 144, 226, 0.1));
            border: 1px solid rgba(74, 144, 226, 0.5);
            color: #FFFFFF;
        }
        
        QMenuBar::item:pressed {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 rgba(74, 144, 226, 0.4), stop:1 rgba(74, 144, 226, 0.2));
            border: 1px solid rgba(74, 144, 226, 0.7);
        }
        
        /* Modern Menu Styling */
        QMenu {
            background: #2D3250;
            color: #FFFFFF;
            border: 1px solid #676F9D;
            border-radius: 6px;
            padding: 4px 0px;
            font-size: 13px;
            min-width: 150px;
        }
        
        QMenu::item {
            background: transparent;
            color: #FFFFFF;
            padding: 8px 16px;
            margin: 1px 4px;
            border-radius: 4px;
        }
        
        QMenu::item:selected {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 rgba(74, 144, 226, 0.3), stop:1 rgba(74, 144, 226, 0.1));
            border: 1px solid rgba(74, 144, 226, 0.5);
            color: #FFFFFF;
        }
        
        QMenu::item:disabled {
            color: #888888;
            background: transparent;
        }
        
        QMenu::separator {
            height: 1px;
            background: #676F9D;
            margin: 4px 8px;
        }
        
        QMenu::indicator {
            width: 16px;
            height: 16px;
            margin-left: 4px;
        }
        
        QMenu::indicator:checked {
            background: #0078d4;
            border: 1px solid #676F9D;
            border-radius: 2px;
        }
        
        QMenu::indicator:unchecked {
            background: #1E2235;
            border: 1px solid #676F9D;
            border-radius: 2px;
        }
    """)