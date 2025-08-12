from PyQt5.QtWidgets import QTabWidget

# Import directly from the gui modules
from .status_tab import StatusTab
from .results_viewer import ResultsViewer


class TabsContainer(QTabWidget):
    """
    Container for all tabs in the application.
    """
    
    def __init__(self, parent=None):
        """
        Initialize the tabs container.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """
        Set up the user interface.
        """
        # Apply dark theme styling to tab widget
        self.setStyleSheet("""
            QTabWidget {
                background: rgba(0, 0, 0, 0.1);
                border: none;
            }
            QTabWidget::pane {
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 6px;
                background: rgba(0, 0, 0, 0.05);
                margin-top: -1px;
            }
            QTabWidget::tab-bar {
                 alignment: left;
             }
            QTabBar::tab {
                background: rgba(255, 255, 255, 0.1);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                padding: 8px 20px;
                margin-right: 2px;
                font-size: 13px;
                font-weight: 500;
                min-width: 80px;
            }
            QTabBar::tab:selected {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(74, 144, 226, 0.3), stop:1 rgba(74, 144, 226, 0.1));
                border: 1px solid rgba(74, 144, 226, 0.5);
                border-bottom: none;
                color: #ffffff;
            }
            QTabBar::tab:hover:!selected {
                background: rgba(255, 255, 255, 0.15);
                border: 1px solid rgba(255, 255, 255, 0.3);
                border-bottom: none;
            }
            QTabBar::tab:first {
                margin-left: 0;
            }
        """)
        
        # Create tabs
        self.status_tab = StatusTab()
        self.results_tab = ResultsViewer()
        
        # Add tabs to the container
        self.addTab(self.status_tab, "Status")
        self.addTab(self.results_tab, "Results")
        
        # Set the status tab as the default
        self.setCurrentIndex(0)
    
    def update_status(self, message):
        """
        Update the status message in the status tab.
        
        Args:
            message: Status message to add.
        """
        self.status_tab.update_status(message)
        
        # Switch to the status tab if not already active
        if self.currentIndex() != 0:
            self.setCurrentIndex(0)
    
    def update_progress(self, value):
        """
        Update the progress bar in the status tab.
        
        Args:
            value: Progress value (0-100).
        """
        self.status_tab.update_progress(value)
    
    def reset_status(self):
        """
        Reset the status tab to its initial state.
        """
        self.status_tab.reset()
    
    def load_results(self, results_file):
        """
        Load results into the results tab.
        
        Args:
            results_file: Path to the results JSON file.
        """
        self.results_tab.load_results(results_file)
        
        # Switch to the results tab
        self.setCurrentIndex(1)