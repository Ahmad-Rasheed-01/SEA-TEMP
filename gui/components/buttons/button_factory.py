"""Factory for creating consistently styled buttons."""

from ...common import QPushButton, QSize, QIcon
from ...styling.theme import StyleManager, Theme

# Import existing button classes if they exist
try:
    from .action_buttons import PrimaryButton, SecondaryButton, DangerButton
except ImportError:
    # Create basic button classes if they don't exist
    class PrimaryButton(QPushButton):
        def __init__(self, text, parent=None):
            super().__init__(text, parent)
            self.setObjectName("primaryButton")
    
    class SecondaryButton(QPushButton):
        def __init__(self, text, parent=None):
            super().__init__(text, parent)
            self.setObjectName("secondaryButton")
    
    class DangerButton(QPushButton):
        def __init__(self, text, parent=None):
            super().__init__(text, parent)
            self.setObjectName("dangerButton")


class ButtonFactory:
    """Factory for creating consistently styled buttons."""
    
    # Button type mappings
    BUTTON_TYPES = {
        "primary": PrimaryButton,
        "secondary": SecondaryButton,
        "danger": DangerButton,
        "default": QPushButton
    }
    
    # Standard button sizes
    BUTTON_SIZES = {
        "small": QSize(80, 30),
        "medium": QSize(120, 35),
        "large": QSize(160, 40),
        "extra_large": QSize(200, 45)
    }
    
    @staticmethod
    def create_action_button(text, button_type="primary", size="medium", tooltip=None, icon=None, enabled=True):
        """Create action buttons with consistent styling.
        
        Args:
            text (str): Button text
            button_type (str): Type of button ('primary', 'secondary', 'danger', 'default')
            size (str or QSize): Button size ('small', 'medium', 'large', 'extra_large') or QSize
            tooltip (str, optional): Button tooltip
            icon (QIcon or str, optional): Button icon
            enabled (bool): Whether button is enabled
            
        Returns:
            QPushButton: Configured button
        """
        button_class = ButtonFactory.BUTTON_TYPES.get(button_type, QPushButton)
        button = button_class(text)
        
        # Set size
        if isinstance(size, str):
            button_size = ButtonFactory.BUTTON_SIZES.get(size, ButtonFactory.BUTTON_SIZES["medium"])
            button.setFixedSize(button_size)
        elif isinstance(size, QSize):
            button.setFixedSize(size)
        
        # Set tooltip
        if tooltip:
            button.setToolTip(tooltip)
        
        # Set icon
        if icon:
            if isinstance(icon, str):
                button.setIcon(QIcon(icon))
            elif isinstance(icon, QIcon):
                button.setIcon(icon)
        
        # Set enabled state
        button.setEnabled(enabled)
        
        return button
    
    @staticmethod
    def create_dialog_button(text, button_type="secondary", role="accept"):
        """Create standardized dialog buttons.
        
        Args:
            text (str): Button text
            button_type (str): Type of button
            role (str): Button role ('accept', 'reject', 'cancel', 'help')
            
        Returns:
            QPushButton: Configured dialog button
        """
        button = ButtonFactory.create_action_button(text, button_type, "medium")
        
        # Set object name for styling
        button.setObjectName(f"dialogButton_{role}")
        
        # Set default properties based on role
        if role == "accept":
            button.setDefault(True)
            button.setAutoDefault(True)
        elif role == "cancel":
            button.setAutoDefault(False)
        
        return button
    
    @staticmethod
    def create_toolbar_button(text=None, icon=None, tooltip=None, checkable=False):
        """Create toolbar buttons.
        
        Args:
            text (str, optional): Button text
            icon (QIcon or str, optional): Button icon
            tooltip (str, optional): Button tooltip
            checkable (bool): Whether button is checkable
            
        Returns:
            QPushButton: Configured toolbar button
        """
        button = QPushButton()
        button.setObjectName("toolbarButton")
        
        if text:
            button.setText(text)
        
        if icon:
            if isinstance(icon, str):
                button.setIcon(QIcon(icon))
            elif isinstance(icon, QIcon):
                button.setIcon(icon)
        
        if tooltip:
            button.setToolTip(tooltip)
        
        button.setCheckable(checkable)
        button.setFixedSize(ButtonFactory.BUTTON_SIZES["small"])
        
        return button
    
    @staticmethod
    def create_navigation_button(direction, size="medium", enabled=True):
        """Create navigation buttons (Previous, Next, etc.).
        
        Args:
            direction (str): Direction ('previous', 'next', 'first', 'last')
            size (str): Button size
            enabled (bool): Whether button is enabled
            
        Returns:
            QPushButton: Configured navigation button
        """
        direction_config = {
            "previous": {"text": "Previous", "tooltip": "Go to previous page"},
            "next": {"text": "Next", "tooltip": "Go to next page"},
            "first": {"text": "First", "tooltip": "Go to first page"},
            "last": {"text": "Last", "tooltip": "Go to last page"}
        }
        
        config = direction_config.get(direction, {"text": direction.title(), "tooltip": None})
        
        button = ButtonFactory.create_action_button(
            text=config["text"],
            button_type="secondary",
            size=size,
            tooltip=config["tooltip"],
            enabled=enabled
        )
        
        button.setObjectName(f"navigationButton_{direction}")
        return button
    
    @staticmethod
    def create_toggle_button(text, checked=False, size="medium", tooltip=None):
        """Create toggle buttons.
        
        Args:
            text (str): Button text
            checked (bool): Initial checked state
            size (str): Button size
            tooltip (str, optional): Button tooltip
            
        Returns:
            QPushButton: Configured toggle button
        """
        button = ButtonFactory.create_action_button(
            text=text,
            button_type="secondary",
            size=size,
            tooltip=tooltip
        )
        
        button.setCheckable(True)
        button.setChecked(checked)
        button.setObjectName("toggleButton")
        
        return button
    
    @staticmethod
    def create_icon_button(icon, size="medium", tooltip=None, button_type="default"):
        """Create icon-only buttons.
        
        Args:
            icon (QIcon or str): Button icon
            size (str): Button size
            tooltip (str, optional): Button tooltip
            button_type (str): Type of button
            
        Returns:
            QPushButton: Configured icon button
        """
        button = ButtonFactory.create_action_button(
            text="",
            button_type=button_type,
            size=size,
            tooltip=tooltip,
            icon=icon
        )
        
        button.setObjectName("iconButton")
        return button
    
    @staticmethod
    def create_button_group(buttons_config, layout_direction="horizontal"):
        """Create a group of related buttons.
        
        Args:
            buttons_config (list): List of button configuration dictionaries
            layout_direction (str): Layout direction ('horizontal' or 'vertical')
            
        Returns:
            tuple: (QWidget containing buttons, list of created buttons)
        """
        from PyQt5.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout
        
        container = QWidget()
        
        if layout_direction == "horizontal":
            layout = QHBoxLayout(container)
        else:
            layout = QVBoxLayout(container)
        
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        created_buttons = []
        
        for config in buttons_config:
            button = ButtonFactory.create_action_button(**config)
            layout.addWidget(button)
            created_buttons.append(button)
        
        layout.addStretch()
        
        return container, created_buttons
    
    @staticmethod
    def apply_button_style(button, button_type='primary'):
        """Apply standardized button style.
        
        Args:
            button (QPushButton): Button to style
            button_type (str): Type of button style to apply
        """
        StyleManager.apply_button_style(button, button_type)
    
    @staticmethod
    def get_standard_button_styles():
        """Get standard button style sheets.
        
        Returns:
            dict: Dictionary of style sheets for different button types
        """
        # Use centralized theme for button styles
        return {
            "primary": Theme.get_button_css('primary'),
            "secondary": Theme.get_button_css('secondary'),
            "danger": Theme.get_button_css('danger')
        }