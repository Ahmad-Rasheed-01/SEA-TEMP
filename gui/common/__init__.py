"""Common GUI imports and utilities.

This module centralizes frequently used PyQt5 imports to reduce code duplication
across GUI components.
"""

# Core PyQt5 imports
from PyQt5.QtCore import (
    Qt, QObject, QThread, QTimer, QSize, QRect, QPoint,
    pyqtSignal, pyqtSlot, QPropertyAnimation, QEasingCurve
)

from PyQt5.QtGui import (
    QFont, QIcon, QPixmap, QPainter, QPen, QBrush, QColor,
    QFontMetrics, QPalette, QCursor
)

from PyQt5.QtWidgets import (
    # Main window and dialog classes
    QMainWindow, QDialog, QWidget, QMessageBox,
    
    # Layout classes
    QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QStackedLayout, QSplitter,
    
    # Input widgets
    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox,
    QDoubleSpinBox, QComboBox, QCheckBox, QRadioButton,
    QSlider, QProgressBar, QDateEdit, QTimeEdit, QDateTimeEdit,
    
    # Display widgets
    QLabel, QTextBrowser, QLCDNumber,
    
    # Button widgets
    QPushButton, QToolButton, QRadioButton, QCheckBox,
    
    # Container widgets
    QGroupBox, QTabWidget, QScrollArea, QFrame,
    QStackedWidget, QToolBox,
    
    # Item widgets
    QListWidget, QListWidgetItem, QTreeWidget, QTreeWidgetItem,
    QTableWidget, QTableWidgetItem,
    
    # Menu and toolbar
    QMenuBar, QMenu, QAction, QToolBar, QStatusBar,
    
    # File and directory
    QFileDialog, QColorDialog, QFontDialog,
    
    # System
    QApplication, QDesktopWidget, QSystemTrayIcon,
    
    # Spacers
    QSpacerItem, QSizePolicy
)

# Common widget configurations
class WidgetDefaults:
    """Default configurations for common widgets."""
    
    BUTTON_MIN_WIDTH = 90
    BUTTON_HEIGHT = 32
    
    DIALOG_MIN_WIDTH = 400
    DIALOG_MIN_HEIGHT = 200
    
    PROGRESS_BAR_HEIGHT = 25
    
    FONT_SIZES = {
        'small': 9,
        'normal': 11,
        'large': 13,
        'title': 16
    }
    
    MARGINS = {
        'none': (0, 0, 0, 0),
        'small': (5, 5, 5, 5),
        'normal': (10, 10, 10, 10),
        'large': (20, 20, 20, 20)
    }
    
    SPACING = {
        'none': 0,
        'small': 5,
        'normal': 10,
        'large': 20
    }


class CommonSignals(QObject):
    """Common signals used across the application."""
    
    # Progress signals
    progress_updated = pyqtSignal(int)  # progress value (0-100)
    status_updated = pyqtSignal(str)    # status message
    
    # Operation signals
    operation_started = pyqtSignal()
    operation_completed = pyqtSignal()
    operation_cancelled = pyqtSignal()
    operation_failed = pyqtSignal(str)  # error message
    
    # UI state signals
    ui_enabled = pyqtSignal(bool)
    ui_reset = pyqtSignal()
    
    # Data signals
    data_changed = pyqtSignal()
    selection_changed = pyqtSignal()


def create_standard_layout(layout_type='vertical', margins='normal', spacing='normal'):
    """Create a standard layout with common settings.
    
    Args:
        layout_type (str): Type of layout ('vertical', 'horizontal', 'grid', 'form')
        margins (str): Margin size ('none', 'small', 'normal', 'large')
        spacing (str): Spacing size ('none', 'small', 'normal', 'large')
        
    Returns:
        QLayout: Configured layout
    """
    layout_classes = {
        'vertical': QVBoxLayout,
        'horizontal': QHBoxLayout,
        'grid': QGridLayout,
        'form': QFormLayout
    }
    
    layout_class = layout_classes.get(layout_type, QVBoxLayout)
    layout = layout_class()
    
    # Set margins
    margin_values = WidgetDefaults.MARGINS.get(margins, WidgetDefaults.MARGINS['normal'])
    layout.setContentsMargins(*margin_values)
    
    # Set spacing (not applicable to QGridLayout and QFormLayout)
    if hasattr(layout, 'setSpacing'):
        spacing_value = WidgetDefaults.SPACING.get(spacing, WidgetDefaults.SPACING['normal'])
        layout.setSpacing(spacing_value)
    
    return layout


def create_standard_font(size='normal', bold=False, italic=False):
    """Create a standard font with common settings.
    
    Args:
        size (str or int): Font size ('small', 'normal', 'large', 'title') or point size
        bold (bool): Whether font should be bold
        italic (bool): Whether font should be italic
        
    Returns:
        QFont: Configured font
    """
    font = QFont()
    
    # Set size
    if isinstance(size, str):
        point_size = WidgetDefaults.FONT_SIZES.get(size, WidgetDefaults.FONT_SIZES['normal'])
    else:
        point_size = size
    
    font.setPointSize(point_size)
    font.setBold(bold)
    font.setItalic(italic)
    
    return font


def center_widget_on_screen(widget):
    """Center a widget on the screen.
    
    Args:
        widget: Widget to center
    """
    # Show the widget first to get accurate size
    widget.show()
    
    # Get screen geometry
    desktop = QDesktopWidget().availableGeometry()
    
    # Calculate center position
    x = (desktop.width() - widget.width()) // 2
    y = (desktop.height() - widget.height()) // 2
    
    # Move to center
    widget.move(x, y)


def set_widget_fixed_size(widget, width=None, height=None):
    """Set fixed size for a widget with optional defaults.
    
    Args:
        widget: Widget to resize
        width (int, optional): Fixed width
        height (int, optional): Fixed height
    """
    if width is not None and height is not None:
        widget.setFixedSize(width, height)
    elif width is not None:
        widget.setFixedWidth(width)
    elif height is not None:
        widget.setFixedHeight(height)


# Export commonly used items
__all__ = [
    # Qt Core
    'Qt', 'QObject', 'QThread', 'QTimer', 'QSize', 'QRect', 'QPoint',
    'pyqtSignal', 'pyqtSlot', 'QPropertyAnimation', 'QEasingCurve',
    
    # Qt GUI
    'QFont', 'QIcon', 'QPixmap', 'QPainter', 'QPen', 'QBrush', 'QColor',
    'QFontMetrics', 'QPalette', 'QCursor',
    
    # Qt Widgets - Main
    'QMainWindow', 'QDialog', 'QWidget', 'QMessageBox',
    
    # Qt Widgets - Layouts
    'QVBoxLayout', 'QHBoxLayout', 'QGridLayout', 'QFormLayout',
    'QStackedLayout', 'QSplitter',
    
    # Qt Widgets - Input
    'QLineEdit', 'QTextEdit', 'QPlainTextEdit', 'QSpinBox',
    'QDoubleSpinBox', 'QComboBox', 'QCheckBox', 'QRadioButton',
    'QSlider', 'QProgressBar', 'QDateEdit', 'QTimeEdit', 'QDateTimeEdit',
    
    # Qt Widgets - Display
    'QLabel', 'QTextBrowser', 'QLCDNumber',
    
    # Qt Widgets - Buttons
    'QPushButton', 'QToolButton',
    
    # Qt Widgets - Containers
    'QGroupBox', 'QTabWidget', 'QScrollArea', 'QFrame',
    'QStackedWidget', 'QToolBox',
    
    # Qt Widgets - Items
    'QListWidget', 'QListWidgetItem', 'QTreeWidget', 'QTreeWidgetItem',
    'QTableWidget', 'QTableWidgetItem',
    
    # Qt Widgets - Menu/Toolbar
    'QMenuBar', 'QMenu', 'QAction', 'QToolBar', 'QStatusBar',
    
    # Qt Widgets - Dialogs
    'QFileDialog', 'QColorDialog', 'QFontDialog',
    
    # Qt Widgets - System
    'QApplication', 'QDesktopWidget', 'QSystemTrayIcon',
    
    # Qt Widgets - Spacers
    'QSpacerItem', 'QSizePolicy',
    
    # Utility classes and functions
    'WidgetDefaults', 'CommonSignals',
    'create_standard_layout', 'create_standard_font',
    'center_widget_on_screen', 'set_widget_fixed_size'
]