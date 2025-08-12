from PyQt5.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QSplitter
from PyQt5.QtCore import Qt

# Import directly from the gui modules
from gui.config_widgets import OutputConfig, CollectionOptions
from gui.viewers import TabsContainer


class ContentArea(QWidget):
    """
    Main content area of the application.
    """
    
    def __init__(self, parent=None):
        """
        Initialize the content area.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """
        Set up the user interface.
        """
        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create a splitter for left and right panels
        self.splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - Configuration and options
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(10, 10, 10, 10)
        
        # Add output configuration
        self.output_config = OutputConfig()
        left_layout.addWidget(self.output_config)
        
        # Add collection options
        self.collection_options = CollectionOptions()
        left_layout.addWidget(self.collection_options)
        
        # Right panel - Tabs container
        self.tabs_container = TabsContainer()
        
        # Add panels to splitter
        self.splitter.addWidget(left_panel)
        self.splitter.addWidget(self.tabs_container)
        
        # Set initial sizes (40% left, 60% right)
        self.splitter.setSizes([400, 600])
        
        # Add splitter to main layout
        layout.addWidget(self.splitter)
    
    def get_output_path(self):
        """
        Get the selected output path.
        
        Returns:
            str: Output path.
        """
        return self.output_config.get_output_path()
    
    def get_collection_options(self):
        """
        Get the selected collection options.
        
        Returns:
            dict: Dictionary of selected collection options.
        """
        return self.collection_options.get_selected_options()
    

    
    def update_status(self, message):
        """
        Update the status message.
        
        Args:
            message: Status message to add.
        """
        self.tabs_container.update_status(message)
    
    def update_progress(self, value):
        """
        Update the progress bar value.
        
        Args:
            value: Progress value (0-100).
        """
        self.tabs_container.update_progress(value)
    
    def reset_status(self):
        """
        Reset the status tab to its initial state.
        """
        self.tabs_container.reset_status()
    
    def load_results(self, results_file):
        """
        Load results into the results tab.
        
        Args:
            results_file: Path to the results JSON file.
        """
        self.tabs_container.load_results(results_file)