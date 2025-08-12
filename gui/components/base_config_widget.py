"""Base configuration widget with common UI patterns."""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, 
    QLabel, QCheckBox, QPushButton
)
from PyQt5.QtCore import pyqtSignal, QObject


class BaseConfigWidget(QWidget):
    """Base class for configuration widgets with common UI patterns."""
    
    config_changed = pyqtSignal(dict)  # Emitted when configuration changes
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.config_data = {}
        self.setup_ui()
        self.connect_signals()
    
    def setup_ui(self):
        """Setup the main UI layout."""
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(15)
        
        # Create content - to be implemented by subclasses
        self.create_content()
        
        # Add stretch to push content to top
        self.main_layout.addStretch()
    
    def create_content(self):
        """Override in subclasses to create specific content."""
        raise NotImplementedError("Subclasses must implement create_content()")
    
    def connect_signals(self):
        """Connect signals - can be overridden by subclasses."""
        pass
    
    def create_group_box(self, title, layout_type=QVBoxLayout):
        """Helper to create consistent group boxes."""
        # Clean, elegant group box styling with centered alignment
        group_box_style = """
            QGroupBox {
                font-size: 14px;
                font-weight: 500;
                color: #ffffff;
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 8px;
                text-align: center;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top center;
                color: #ffffff;
                padding: 2px 6px;
                font-weight: 600;
                background: transparent;
            }
            QGroupBox QCheckBox {
                color: #ffffff;
            }
            QGroupBox QLabel {
                color: #ffffff;
            }
        """
        
        group_box = QGroupBox(title)
        group_box.setStyleSheet(group_box_style)
        layout = layout_type(group_box)
        layout.setContentsMargins(12, 16, 12, 12)
        layout.setSpacing(8)
        return group_box, layout
    
    def create_checkbox_option(self, text, key, default=False, tooltip=None):
        """Helper to create checkbox options with consistent styling."""
        checkbox = QCheckBox(text)
        checkbox.setChecked(default)
        
        if tooltip:
            checkbox.setToolTip(tooltip)
        
        # Connect to config update
        checkbox.toggled.connect(lambda checked: self.update_config(key, checked))
        
        return checkbox
    
    def create_option_row(self, widgets, spacing=10):
        """Helper to create horizontal rows of widgets."""
        row_layout = QHBoxLayout()
        row_layout.setSpacing(spacing)
        
        for widget in widgets:
            if isinstance(widget, str):  # Text label
                label = QLabel(widget)
                row_layout.addWidget(label)
            else:  # Widget
                row_layout.addWidget(widget)
        
        row_layout.addStretch()
        return row_layout
    
    def update_config(self, key, value):
        """Update configuration and emit signal."""
        self.config_data[key] = value
        self.config_changed.emit(self.config_data.copy())
    
    def get_config(self):
        """Get current configuration."""
        return self.config_data.copy()
    
    def set_config(self, config):
        """Set configuration from external source."""
        self.config_data.update(config)
        self.apply_config_to_ui()
    
    def apply_config_to_ui(self):
        """Apply configuration to UI elements - to be implemented by subclasses."""
        pass
    
    def validate_config(self):
        """Validate current configuration - can be overridden by subclasses."""
        return []  # Return list of error messages
    
    def reset_to_defaults(self):
        """Reset configuration to default values - to be implemented by subclasses."""
        pass