from PyQt5.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QProgressBar
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve


class StatusTab(QWidget):
    """
    Tab widget for displaying collection status and progress.
    """
    
    def __init__(self, parent=None):
        """
        Initialize the status tab.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
        self.animation = None
        self.setup_ui()
    
    def setup_ui(self):
        """
        Set up the user interface.
        """
        # Apply dark theme styling to main widget
        self.setStyleSheet("""
            QWidget {
                background: rgba(0, 0, 0, 0.1);
                color: #ffffff;
            }
        """)
        
        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)
        
        # Status text area
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        self.status_text.setPlaceholderText("📊 Collection status will appear here...")
        self.status_text.setStyleSheet("""
            QTextEdit {
                background: rgba(255, 255, 255, 0.05);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 6px;
                font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
                font-size: 13px;
                line-height: 1.4;
                padding: 12px;
            }
            QTextEdit:focus {
                border: 1px solid rgba(74, 144, 226, 0.5);
                background: rgba(255, 255, 255, 0.08);
            }
            QScrollBar:vertical {
                background: transparent;
                width: 6px;
                border: none;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(255, 255, 255, 0.2),
                    stop:1 rgba(255, 255, 255, 0.4));
                border-radius: 3px;
                min-height: 40px;
                margin: 1px;
            }
            QScrollBar::handle:vertical:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(74, 144, 226, 0.4),
                    stop:1 rgba(74, 144, 226, 0.6));
                width: 8px;
                margin: 0px;
            }
            QScrollBar::handle:vertical:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(74, 144, 226, 0.6),
                    stop:1 rgba(74, 144, 226, 0.8));
                width: 8px;
                margin: 0px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                background: transparent;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)
        layout.addWidget(self.status_text)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("⏳ %p% Complete")
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background: rgba(255, 255, 255, 0.1);
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 8px;
                text-align: center;
                font-size: 13px;
                font-weight: 500;
                color: #ffffff;
                height: 24px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4a90e2, stop:0.5 #5ba0f2, stop:1 #4a90e2);
                border-radius: 7px;
                margin: 1px;
            }
            QProgressBar[value="100"]::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #28a745, stop:0.5 #34ce57, stop:1 #28a745);
            }
        """)
        layout.addWidget(self.progress_bar)
        
        # Initialize animation for smooth progress transitions
        self.animation = QPropertyAnimation(self.progress_bar, b"value")
        self.animation.setDuration(300)  # 300ms animation duration
        self.animation.setEasingCurve(QEasingCurve.OutCubic)  # Smooth easing
    
    def update_status(self, message):
        """
        Update the status text with a new message.
        
        Args:
            message: Status message to add.
        """
        self.status_text.append(message)
        # Scroll to the bottom to show the latest message
        scrollbar = self.status_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def update_progress(self, value):
        """
        Update the progress bar value with smooth animation.
        
        Args:
            value: Progress value (0-100).
        """
        # Ensure value is within valid range
        value = max(0, min(100, value))
        
        # Stop any existing animation
        if self.animation.state() == QPropertyAnimation.Running:
            self.animation.stop()
        
        # Set up animation from current value to new value
        current_value = self.progress_bar.value()
        if current_value != value:
            self.animation.setStartValue(current_value)
            self.animation.setEndValue(value)
            self.animation.start()
    
    def reset(self):
        """
        Reset the status tab to its initial state.
        """
        self.status_text.clear()
        
        # Stop any running animation and reset progress bar
        if self.animation.state() == QPropertyAnimation.Running:
            self.animation.stop()
        self.progress_bar.setValue(0)