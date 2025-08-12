from PyQt5.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt, pyqtSignal


class Footer(QWidget):
    """
    Footer component with status label and control buttons.
    """
    
    # Define signals
    start_clicked = pyqtSignal()
    cancel_clicked = pyqtSignal()
    exit_clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        """
        Initialize the footer.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """
        Set up the user interface.
        """
        # Modern button styling - consistent with dialogs
        button_style = """
            QPushButton {
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 500;
                min-width: 100px;
                min-height: 32px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a4a4a, stop:1 #3a3a3a);
                color: #ffffff;
                border: 2px solid #4a4a4a;
                border-radius: 6px;
            }
            QPushButton:hover {
                border: 2px solid #0078d4;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #106ebe, stop:1 #0078d4);
            }
            QPushButton:disabled {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2a2a2a, stop:1 #1a1a1a);
                color: #666666;
                border: 2px solid #2a2a2a;
            }
        """
        
        # Modern Primary button style for Start Collection - Muted Blue Theme
        start_button_style = """
            QPushButton {
                padding: 4px 12px;
                font-size: 12px;
                font-weight: 500;
                min-width: 120px;
                min-height: 24px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #4a5568, stop:0.5 #2d3748, stop:1 #1a202c);
                color: #ffffff;
                border: 2px solid #4a5568;
                border-radius: 6px;
                text-align: center;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #5a6578, stop:0.5 #4a5568, stop:1 #2d3748);
                border: 2px solid #5a6578;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #2d3748, stop:0.5 #1a202c, stop:1 #171923);
                border: 2px solid #2d3748;
            }
            QPushButton:disabled {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #404040, stop:1 #2a2a2a);
                color: #888888;
                border: 2px solid #404040;
            }
        """
        
        # Warning button style for Cancel
        cancel_button_style = """
            QPushButton {
                padding: 4px 12px;
                font-size: 12px;
                font-weight: 500;
                min-width: 100px;
                min-height: 24px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffc107, stop:1 #e0a800);
                color: #212529;
                border: 2px solid #ffc107;
                border-radius: 6px;
            }
            QPushButton:hover {
                border: 2px solid #ffcd39;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffcd39, stop:1 #ffc107);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e0a800, stop:1 #d39e00);
            }
            QPushButton:disabled {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2a2a2a, stop:1 #1a1a1a);
                color: #666666;
                border: 2px solid #2a2a2a;
            }
        """
        
        # Danger button style for Exit
        exit_button_style = """
            QPushButton {
                padding: 4px 12px;
                font-size: 12px;
                font-weight: 500;
                min-width: 80px;
                min-height: 24px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #dc3545, stop:1 #c82333);
                color: #ffffff;
                border: 2px solid #dc3545;
                border-radius: 6px;
            }
            QPushButton:hover {
                border: 2px solid #e4606d;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e4606d, stop:1 #dc3545);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #c82333, stop:1 #bd2130);
            }
        """
        
        # Main layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 10, 20, 10)
        layout.setSpacing(12)
        
        # Status label with fixed width to prevent button movement
        self.status_label = QLabel("Ready")
        self.status_label.setFixedWidth(200)  # Fixed width to prevent layout shifts
        self.status_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                font-weight: 500;
                color: #4ecdc4;
                padding: 4px 8px;
                background: transparent;
            }
        """)
        layout.addWidget(self.status_label)
        
        # Add more spacing to move buttons further right
        layout.addSpacing(180)
        
        # Cancel button (center-left position)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setStyleSheet(cancel_button_style)
        self.cancel_button.setToolTip("Cancel the current collection process")
        self.cancel_button.setEnabled(False)  # Disabled by default
        self.cancel_button.clicked.connect(self.cancel_clicked)
        layout.addWidget(self.cancel_button)
        
        # Start button (center-left position)
        self.start_button = QPushButton("Start Collection")
        self.start_button.setStyleSheet(start_button_style)
        self.start_button.setToolTip("Begin the data collection process")
        self.start_button.clicked.connect(self.start_clicked)
        layout.addWidget(self.start_button)
        
        # Add a spacer to push exit button to the right
        layout.addStretch()
        
        # Exit button (right position)
        self.exit_button = QPushButton("Exit")
        self.exit_button.setStyleSheet(exit_button_style)
        self.exit_button.setToolTip("Exit the application")
        self.exit_button.clicked.connect(self.exit_clicked)
        layout.addWidget(self.exit_button)
        
        # Set a fixed height for the footer
        self.setFixedHeight(60)
        
        # Set background color to match dark theme
        self.setStyleSheet("""
            Footer {
                background: rgba(0, 0, 0, 0.1);
                border-top: 1px solid rgba(255, 255, 255, 0.1);
            }
        """)
    
    def update_status(self, message):
        """
        Update the status label.
        
        Args:
            message: Status message to display.
        """
        self.status_label.setText(message)
    
    def set_collection_in_progress(self, in_progress):
        """
        Update the UI based on collection status.
        
        Args:
            in_progress: True if collection is in progress, False otherwise.
        """
        self.start_button.setEnabled(not in_progress)
        self.cancel_button.setEnabled(in_progress)
        
        if in_progress:
            self.update_status("Collection in progress...")
        else:
            self.update_status("Ready")