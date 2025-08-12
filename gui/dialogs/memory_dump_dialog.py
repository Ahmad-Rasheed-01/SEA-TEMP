"""Memory dump dialog for the SEA application.

This module provides a dialog for configuring and running memory dumps using AVML.
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QSpinBox, QComboBox, QCheckBox, QPushButton,
    QTextEdit, QTabWidget, QWidget, QSlider, QProgressBar,
    QDialogButtonBox, QFrame, QFormLayout, QFileDialog, QMessageBox,
    QRadioButton, QButtonGroup
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QProcess
from PyQt5.QtGui import QFont, QIcon, QKeySequence
import subprocess
import os
import sys
import json
from datetime import datetime
from ..styling.theme import StyleManager


class MemoryDumpDialog(QDialog):
    """Dialog for configuring and running memory dumps."""
    
    # Signals
    dump_started = pyqtSignal(str)  # output_path
    dump_stopped = pyqtSignal()
    dump_error = pyqtSignal(str)  # error_message
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.process = None
        self.error_buffer = []
        self.current_tab_index = 0
        self.output_dir = ""  # Initialize output directory
        
        # Initialize UI
        self.init_ui()
        
        # Check AVML availability
        self.check_avml()
        
        # Update command preview initially
        self.update_command_preview()
    
    def detect_available_memory_sources(self):
        """Detect which memory sources are available on the system."""
        sources = {
            "/proc/kcore": os.path.exists("/proc/kcore"),
            "/dev/mem": os.path.exists("/dev/mem"),
            "/dev/crash": os.path.exists("/dev/crash")
        }
        return sources
    
    def refresh_memory_source_options(self):
        """Refresh memory source options with current availability status."""
        if not hasattr(self, 'memory_source_combo'):
            return
            
        # Store current selection
        current_selection = self.memory_source_combo.currentData()
        
        # Clear and repopulate
        self.memory_source_combo.clear()
        
        # Check availability and add memory source options with real-time status
        available_sources = self.detect_available_memory_sources()
        
        memory_sources = [
            ("/proc/kcore", "Virtual ELF coredump of kernel memory (most compatible)"),
            ("/dev/mem", "Read-write physical memory (read-only mode)"),
            ("/dev/crash", "Read-only physical memory (requires crash module)")
        ]
        
        for source_path, description in memory_sources:
            is_available = available_sources.get(source_path, False)
            status_icon = "🟢" if is_available else "🔴"
            display_text = f"{status_icon} {source_path} - {description}"
            
            self.memory_source_combo.addItem(display_text, source_path)
            
            # Keep all options selectable - validation will happen at start time
        
        # Restore selection if still available
        if current_selection:
            for i in range(self.memory_source_combo.count()):
                if self.memory_source_combo.itemData(i) == current_selection:
                    self.memory_source_combo.setCurrentIndex(i)
                    break
    
    def analyze_memory_source_used(self):
        """Analyze which memory source was used based on user selection."""
        available_sources = self.detect_available_memory_sources()
        available_list = [source for source, available in available_sources.items() if available]
        
        # Check if a specific source was selected in advanced mode
        if self.advanced_radio.isChecked() and self.memory_source_combo.currentData():
            selected_source = self.memory_source_combo.currentData()
            is_available = available_sources.get(selected_source, False)
            
            return {
                "source_used": selected_source,
                "detection_method": "user_selected",
                "confidence": "high",
                "source_was_available": is_available,
                "available_sources_at_runtime": available_list
            }
        
        # For basic/compressed modes, no specific source selected
        # AVML will auto-detect, but we can't know which one without parsing output
        return {
            "source_used": "auto_detected_by_avml",
            "detection_method": "avml_internal_selection",
            "confidence": "unknown",
            "available_sources_at_runtime": available_list,
            "note": "AVML automatically selected from available sources"
        }
    
    def init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Memory Dump")
        self.setModal(True)
        self.resize(800, 450)
        
        # Apply theme
        StyleManager.apply_dialog_style(self)
        
        # Create main layout
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        self.setLayout(main_layout)
        
        # Add header section like network capture
        self.create_header_section(main_layout)
        
        # Create top section with horizontal layout
        self.create_top_section(main_layout)
        
        # Create bottom section with command preview and controls
        self.create_bottom_section(main_layout)
    
    def create_header_section(self, parent_layout):
        """Create the header section with icon and description."""
        header_frame = QFrame()
        header_frame.setFrameStyle(QFrame.StyledPanel)
        header_layout = QHBoxLayout(header_frame)
        
        header_icon = QLabel("💾")
        header_icon.setStyleSheet("font-size: 24px;")
        header_title = QLabel("Memory Dump Configuration")
        header_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #e74c3c;")
        header_desc = QLabel("Configure AVML parameters for memory dump capture")
        header_desc.setStyleSheet("color: #7f8c8d; font-size: 12px;")
        
        header_text_layout = QVBoxLayout()
        header_text_layout.addWidget(header_title)
        header_text_layout.addWidget(header_desc)
        
        header_layout.addWidget(header_icon)
        header_layout.addLayout(header_text_layout)
        header_layout.addStretch()
        
        parent_layout.addWidget(header_frame)
    
    def create_collection_type_section(self, parent_layout):
        """Create the collection type selection section."""
        collection_group = QGroupBox("Collection Type")
        # Use simpler styling like network capture dialog
        collection_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                margin-top: 10px;
            }
        """)
        
        collection_layout = QVBoxLayout()
        collection_layout.setSpacing(8)
        collection_layout.setContentsMargins(12, 15, 12, 12)
        
        # Collection type radio buttons
        self.collection_type_group = QButtonGroup()
        
        # Radio button styling - simpler like network capture
        radio_style = """
            QRadioButton {
                font-size: 13px;
                spacing: 8px;
                padding: 4px;
            }
        """
        
        # Basic memory dump
        self.basic_radio = QRadioButton("Basic Memory Dump")
        self.basic_radio.setStyleSheet(radio_style)
        basic_tooltip = (
            "What it does:\n"
            "• Creates an uncompressed memory dump file named memory_dump.lime\n"
            "• AVML automatically detects the best memory source (/proc/kcore, /dev/mem, or /dev/crash)\n"
            "• Outputs in LIME format - the standard format for Linux memory forensics\n"
            "• File size will be equal to your system's RAM (e.g., 8GB RAM = 8GB file)\n\n"
            "When to use:\n"
            "• Quick testing or when you have plenty of disk space\n"
            "• When you need maximum compatibility with analysis tools\n"
            "• For systems where compression might be too CPU-intensive"
        )
        self.basic_radio.setToolTip(basic_tooltip)
        self.basic_radio.toggled.connect(self.on_collection_type_changed)
        collection_layout.addWidget(self.basic_radio)
        self.collection_type_group.addButton(self.basic_radio, 0)
        
        # Compressed memory dump (recommended)
        self.compressed_radio = QRadioButton("Compressed Memory Dump (Recommended)")
        self.compressed_radio.setStyleSheet(radio_style)
        compressed_tooltip = (
            "What it does:\n"
            "• Creates a compressed memory dump using Snappy compression\n"
            "• Typically reduces file size by 50-80% (8GB RAM → 2-4GB file)\n"
            "• Still maintains forensic integrity and can be decompressed later\n"
            "• Much faster to transfer and store\n\n"
            "Why recommended:\n"
            "• Saves significant disk space and transfer time\n"
            "• Snappy is fast - minimal CPU overhead during acquisition\n"
            "• Maintains evidence quality - lossless compression\n"
            "• Standard practice in modern forensics"
        )
        self.compressed_radio.setToolTip(compressed_tooltip)
        # No default selection - user must choose
        self.compressed_radio.toggled.connect(self.on_collection_type_changed)
        collection_layout.addWidget(self.compressed_radio)
        self.collection_type_group.addButton(self.compressed_radio, 1)
        
        # Advanced memory dump
        self.advanced_radio = QRadioButton("Advanced (Specify Memory Source)")
        self.advanced_radio.setStyleSheet(radio_style)
        advanced_tooltip = (
            "What it does:\n"
            "• Real-time availability checking: Shows which memory sources are accessible\n"
            "• Manual source selection: Choose from available sources with status indicators\n"
            "• Enables custom AVML arguments for specialized scenarios\n"
            "• Provides fine-grained control over the acquisition process\n\n"
            "When to use:\n"
            "• When you want to specify a particular memory source\n"
            "• When you need additional AVML features (upload, disk limits, etc.)\n"
            "• For research, testing, or specialized forensic scenarios\n"
            "• For troubleshooting memory acquisition issues\n\n"
            "Available sources are marked with 🟢, unavailable ones with 🔴 and disabled."
        )
        self.advanced_radio.setToolTip(advanced_tooltip)
        self.advanced_radio.toggled.connect(self.on_collection_type_changed)
        collection_layout.addWidget(self.advanced_radio)
        self.collection_type_group.addButton(self.advanced_radio, 2)
        
        collection_group.setLayout(collection_layout)
        parent_layout.addWidget(collection_group)
        
    def create_top_section(self, parent_layout):
        """Create the top section with collection type and advanced options."""
        # Collection type and advanced options
        config_widget = QWidget()
        config_layout = QVBoxLayout(config_widget)
        config_layout.setContentsMargins(0, 0, 0, 0)
        config_layout.setSpacing(15)
        
        self.create_collection_type_section(config_layout)
        self.create_advanced_options_section(config_layout)
        
        parent_layout.addWidget(config_widget)
        
        # Output configuration - full width below
        self.create_output_section(parent_layout)
    
    def create_advanced_options_section(self, parent_layout):
        """Create the advanced options section."""
        self.advanced_group = QGroupBox("Advanced Options")
        self.advanced_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                margin-top: 10px;
            }
        """)
        
        advanced_layout = QFormLayout()
        advanced_layout.setSpacing(8)
        advanced_layout.setContentsMargins(12, 15, 12, 12)
        advanced_layout.setLabelAlignment(Qt.AlignRight)
        
        # Modern input field styling with enhanced visual effects
        input_style = """
            QLineEdit, QComboBox {
                padding: 4px 8px;
                font-size: 13px;
                font-weight: 500;
                min-height: 10px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3a3a3a, stop:1 #2d2d2d);
                color: #ffffff;
                border: 2px solid #4a4a4a;
                border-radius: 8px;
                selection-background-color: #0078d4;
            }
            QComboBox:hover {
                border: 2px solid #0078d4;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
            }
            QComboBox:focus {
                border: 2px solid #106ebe;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
                outline: none;
            }
            QComboBox::drop-down {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a4a4a, stop:1 #3a3a3a);
                border: none;
                border-left: 1px solid #555555;
                border-top-right-radius: 6px;
                border-bottom-right-radius: 6px;
                width: 32px;
            }
            QComboBox::drop-down:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 6px solid transparent;
                border-right: 6px solid transparent;
                border-top: 6px solid #ffffff;
                width: 0px;
                height: 0px;
                margin: 2px;
            }
            QComboBox::down-arrow:hover {
                border-top: 6px solid #ffffff;
            }
            QComboBox QAbstractItemView {
                background-color: #2d2d2d;
                alternate-background-color: #2d2d2d;
                color: #ffffff;
                selection-background-color: #0078d4;
                selection-color: #ffffff;
                border: 2px solid #4a4a4a;
                border-radius: 8px;
                padding: 4px;
                font-size: 13px;
                font-weight: 500;
                outline: none;
                gridline-color: #2d2d2d;
            }
            QComboBox QAbstractItemView::item {
                background: #2d2d2d;
                color: #ffffff;
                padding: 6px 10px;
                border-radius: 4px;
                margin: 1px;
                min-height: 16px;
                border: none;
            }
            QComboBox QAbstractItemView::item:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a4a4a, stop:1 #3a3a3a);
                color: #ffffff;
            }
            QComboBox QAbstractItemView::item:selected {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
                color: #ffffff;
                font-weight: 600;
            }

        """
        
        # Label styling - simpler
        label_style = """
            QLabel {
                font-size: 12px;
                padding-right: 10px;
            }
        """
        
        # Memory source
        memory_source_label = QLabel("Memory Source:")
        memory_source_label.setStyleSheet(label_style)
        self.memory_source_combo = QComboBox()
        self.memory_source_combo.setStyleSheet(input_style)
        
        # Check availability and add memory source options with real-time status
        available_sources = self.detect_available_memory_sources()
        
        memory_sources = [
            ("/proc/kcore", "Virtual ELF coredump of kernel memory (most compatible)"),
            ("/dev/mem", "Read-write physical memory (read-only mode)"),
            ("/dev/crash", "Read-only physical memory (requires crash module)")
        ]
        
        for source_path, description in memory_sources:
            is_available = available_sources.get(source_path, False)
            status_icon = "🟢" if is_available else "🔴"
            display_text = f"{status_icon} {source_path} - {description}"
            
            self.memory_source_combo.addItem(display_text, source_path)
            
            # Disable unavailable options
            if not is_available:
                item_index = self.memory_source_combo.count() - 1
                item = self.memory_source_combo.model().item(item_index)
                item.setEnabled(False)
                # Make text gray for disabled items with consistent styling
                from PyQt5.QtGui import QColor
                item.setData(QColor(136, 136, 136), Qt.ForegroundRole)
        
        # Add tooltip explaining memory source options
        memory_source_tooltip = (
            "Memory source selection for AVML:\n\n"
            "Real-time availability checking shows which sources are accessible:\n\n"
            "• /proc/kcore: Most compatible, available on most Linux systems\n"
            "• /dev/mem: May be restricted by CONFIG_STRICT_DEVMEM kernel option\n"
            "• /dev/crash: Requires crash kernel module (crash-utility package)\n\n"
            "🟢 Available sources can be selected\n"
            "🔴 Unavailable sources are disabled and grayed out\n\n"
            # "Choose any available source - AVML will use your selection."
        )
        self.memory_source_combo.setToolTip(memory_source_tooltip)
        
        self.memory_source_combo.currentTextChanged.connect(self.update_command_preview)
        advanced_layout.addRow(memory_source_label, self.memory_source_combo)
        
        # Custom arguments
        custom_args_label = QLabel("Custom Args:")
        custom_args_label.setStyleSheet(label_style)
        self.custom_args_edit = QLineEdit()
        self.custom_args_edit.setStyleSheet(input_style)
        self.custom_args_edit.setPlaceholderText("e.g., --max-disk-usage 1024 --url https://example.com/upload")
        
        # Add comprehensive tooltip with available options
        tooltip_text = (
            "Additional AVML command-line arguments:\n\n"
            "Disk Management:\n"
            "  --max-disk-usage <MB>            Limit disk usage in megabytes\n"
            "  --max-disk-usage-percentage <N>  Limit disk usage percentage\n\n"
            "Upload Options:\n"
            "  --url <URL>                      HTTP PUT upload after capture\n"
            "  --delete                         Delete local file after upload\n\n"
            "Azure Blob Storage:\n"
            "  --sas-url <SAS_URL>              Azure Blob Store upload\n"
            "  --sas-block-size <MiB>           Block size for Azure upload\n"
            "  --sas-block-concurrency <N>      Upload concurrency (default: 10)\n\n"
            "Examples:\n"
            "  --max-disk-usage 2048\n"
            "  --url https://server.com/upload --delete\n"
            "  --max-disk-usage-percentage 75"
        )
        self.custom_args_edit.setToolTip(tooltip_text)
        
        self.custom_args_edit.textChanged.connect(self.update_command_preview)
        advanced_layout.addRow(custom_args_label, self.custom_args_edit)
        
        self.advanced_group.setLayout(advanced_layout)
        self.advanced_group.setVisible(False)  # Initially hidden
        parent_layout.addWidget(self.advanced_group)
    
    def create_output_section(self, parent_layout):
        """Create the output configuration section."""
        output_group = QGroupBox("Output Configuration")
        output_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                margin-top: 10px;
            }
        """)
        
        output_layout = QFormLayout()
        output_layout.setSpacing(8)
        output_layout.setContentsMargins(12, 15, 12, 12)
        output_layout.setLabelAlignment(Qt.AlignRight)
        
        # Input field styling - consistent with advanced options
        input_style = """
            QLineEdit {
                padding: 4px 8px;
                font-size: 13px;
                font-weight: 500;
                min-height: 10px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3a3a3a, stop:1 #2d2d2d);
                color: #ffffff;
                border: 2px solid #4a4a4a;
                border-radius: 8px;
                selection-background-color: #0078d4;
            }
            QLineEdit:hover {
                border: 2px solid #0078d4;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
            }
            QLineEdit:focus {
                border: 2px solid #106ebe;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
                outline: none;
            }
        """
        
        # Button styling - simpler
        button_style = """
            QPushButton {
                padding: 6px 12px;
                font-size: 12px;
                min-width: 80px;
            }
        """
        
        # Label styling - simpler
        label_style = """
            QLabel {
                font-size: 12px;
                padding-right: 10px;
            }
        """
        
        # Output directory
        output_dir_label = QLabel("Output Directory:")
        output_dir_label.setStyleSheet(label_style)
        
        output_dir_layout = QHBoxLayout()
        output_dir_layout.setSpacing(8)
        
        self.output_path_edit = QLineEdit()
        self.output_path_edit.setStyleSheet(input_style)
        self.output_path_edit.setPlaceholderText("Enter or select output directory...")
        self.output_path_edit.textChanged.connect(self.on_output_path_changed)
        
        browse_button = QPushButton("Browse...")
        browse_button.setStyleSheet(button_style)
        browse_button.clicked.connect(self.select_output_directory)
        
        output_dir_layout.addWidget(self.output_path_edit, 1)
        output_dir_layout.addWidget(browse_button, 0)
        output_layout.addRow(output_dir_label, output_dir_layout)
        
        output_group.setLayout(output_layout)
        parent_layout.addWidget(output_group)
    
    def on_collection_type_changed(self):
        """Handle collection type radio button changes."""
        current_width = self.width()
        
        if self.advanced_radio.isChecked():
            self.advanced_group.setVisible(True)
            # Refresh memory source availability when switching to advanced mode
            self.refresh_memory_source_options()
        else:
            self.advanced_group.setVisible(False)
        
        # Force complete layout recalculation with multiple passes
        self.layout().activate()
        self.layout().update()
        self.updateGeometry()
        
        # Process pending events to ensure visibility changes are applied
        from PyQt5.QtWidgets import QApplication
        QApplication.processEvents()
        
        # Check which radio button is selected and resize accordingly
        if self.basic_radio.isChecked():
            # Basic option - contract to minimum height
            self.resize(current_width, 450)
        elif self.compressed_radio.isChecked():
            # Compressed option - contract to minimum height
            self.resize(current_width, 450)
        elif self.advanced_radio.isChecked():
            # Advanced option - allow expansion
            optimal_size = self.sizeHint()
            self.resize(current_width, max(450, optimal_size.height()))
        
        # Final layout update
        self.updateGeometry()
        
        self.update_command_preview()
    
    def on_output_path_changed(self):
        """Handle manual text input in the output directory field."""
        path = self.output_path_edit.text().strip()
        # Always update the output_dir with what the user entered
        # The update_command_preview method will validate if it exists
        self.output_dir = path
        self.update_command_preview()
    

    
    def create_bottom_section(self, parent_layout):
        """Create the bottom section with command preview and controls."""
        # Separator line like network capture
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        parent_layout.addWidget(separator)
        
        # Command preview section - make it more compact
        preview_group = QGroupBox("Command Preview")
        preview_layout = QVBoxLayout(preview_group)
        preview_layout.setContentsMargins(5, 15, 5, 15)
        preview_layout.setSpacing(0)
        
        self.command_preview = QTextEdit()
        self.command_preview.setReadOnly(True)
        self.command_preview.setFixedHeight(80)
        self.command_preview.setStyleSheet("font-family: monospace; background-color: #f0f0f0; color: #333333;")
        self.command_preview.document().setDocumentMargin(2)
        self.command_preview.textChanged.connect(self.auto_scroll_to_bottom)
        
        preview_layout.addWidget(self.command_preview)
        preview_group.setLayout(preview_layout)
        parent_layout.addWidget(preview_group)
        
        # Controls section with status and buttons
        self.create_controls_section(parent_layout)
    
    def create_controls_section(self, parent_layout):
        """Create the controls section with status and buttons."""
        # Status and controls section
        controls_frame = QFrame()
        controls_layout = QHBoxLayout(controls_frame)
        
        # Status section (left side)
        status_layout = QHBoxLayout()
        
        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("color: #4ecdc4; font-size: 14px;")
        status_layout.addWidget(self.status_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMaximumHeight(20)
        self.progress_bar.setMaximumWidth(150)  # Limit width when horizontal
        status_layout.addWidget(self.progress_bar)
        
        controls_layout.addLayout(status_layout)
        controls_layout.addStretch()
        
        # Control buttons (right side)
        button_layout = QHBoxLayout()
        
        self.start_button = QPushButton("Start Dump")
        self.start_button.clicked.connect(self.start_dump)
        self.start_button.setMinimumWidth(120)
        self.start_button.setStyleSheet("QPushButton { background-color: #27ae60; color: white; padding: 8px; }")
        button_layout.addWidget(self.start_button)
        
        self.stop_button = QPushButton("Stop Dump")
        self.stop_button.clicked.connect(self.stop_dump)
        self.stop_button.setEnabled(False)
        self.stop_button.setMinimumWidth(120)
        self.stop_button.setStyleSheet("QPushButton { background-color: #e74c3c; color: white; padding: 8px; }")
        button_layout.addWidget(self.stop_button)
        
        controls_layout.addLayout(button_layout)
        
        parent_layout.addWidget(controls_frame)
    
    def check_avml(self):
        """Check if AVML is available and executable."""
        from infrastructure.general.system_utils import SystemUtils
        avml_path = SystemUtils.get_binary_path("avml")
        
        if not os.path.exists(avml_path):
            self.status_label.setText("AVML not found")
            self.status_label.setStyleSheet("color: #ff6b6b; font-size: 14px;")
            self.start_button.setEnabled(False)
            return False
        
        if not os.access(avml_path, os.X_OK):
            self.status_label.setText("AVML not executable")
            self.status_label.setStyleSheet("color: #ff6b6b; font-size: 14px;")
            self.start_button.setEnabled(False)
            return False
        
        return True
    
    def on_output_path_changed(self):
        """Handle output path changes."""
        self.update_command_preview()
    
    def select_output_directory(self):
        """Open directory selection dialog."""
        # Use current working directory as starting point for consistency
        current_dir = self.output_path_edit.text() or os.getcwd()
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Output Directory",
            current_dir
        )
        if directory:
            self.output_dir = directory
            # Temporarily disconnect to avoid duplicate calls
            self.output_path_edit.blockSignals(True)
            self.output_path_edit.setText(directory)
            self.output_path_edit.blockSignals(False)
            
            # Update command preview
            self.update_command_preview()
    
    def auto_scroll_to_bottom(self):
        """Auto-scroll the command preview to the bottom when content changes."""
        QTimer.singleShot(0, self._perform_scroll_to_bottom)
    
    def _perform_scroll_to_bottom(self):
        """Perform the actual scroll to bottom operation."""
        scrollbar = self.command_preview.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def set_controls_enabled(self, enabled):
        """Enable or disable configuration controls."""
        # Enable/disable collection type selection
        self.basic_radio.setEnabled(enabled)
        self.compressed_radio.setEnabled(enabled)
        self.advanced_radio.setEnabled(enabled)
        
        # Enable/disable advanced options
        self.memory_source_combo.setEnabled(enabled)
        self.custom_args_edit.setEnabled(enabled)
        
        # Enable/disable output configuration
        self.output_path_edit.setEnabled(enabled)
    
    def update_command_preview(self):
        """Update the command preview based on current settings."""
        if not hasattr(self, 'command_preview'):
            return
        
        # Check if collection type is selected
        if not (self.basic_radio.isChecked() or self.compressed_radio.isChecked() or self.advanced_radio.isChecked()):
            self.command_preview.setText("Please select a collection type")
            return
        
        # Check if output directory is specified - check both self.output_dir and text field
        output_path = self.output_dir or self.output_path_edit.text().strip()
        if not output_path:
            self.command_preview.setText("Please enter or select an output directory")
            return
        
        # Ensure self.output_dir is synchronized
        self.output_dir = output_path
        
        # Validate that the output directory exists
        if not os.path.isdir(self.output_dir):
            self.command_preview.setText(f"Warning: The directory '{self.output_dir}' does not exist. Please enter a valid directory path.")
            return
        
        # Build command with proper output file path
        from infrastructure.general.system_utils import SystemUtils
        avml_path = SystemUtils.get_binary_path("avml")
        command = [avml_path]
        
        # Add options based on collection type
        if self.compressed_radio.isChecked():
            command.append("--compress")
        elif self.advanced_radio.isChecked():
            # Add memory source if specified
            memory_source = self.memory_source_combo.currentData()
            if memory_source:  # Only add if not empty
                # Check if the selected memory source is available
                if not os.path.exists(memory_source):
                    from PyQt5.QtWidgets import QMessageBox
                    result = QMessageBox.warning(
                        self, 
                        "Unavailable Memory Source", 
                        f"The selected memory source '{memory_source}' is not available on this system.\n\n"
                        f"This may cause the memory dump to fail. Do you want to continue anyway?",
                        QMessageBox.Yes | QMessageBox.No,
                        QMessageBox.No
                    )
                    if result == QMessageBox.No:
                        return
                command.extend(["--source", memory_source])
            
            # Add custom arguments
            custom_args = self.custom_args_edit.text().strip()
            if custom_args:
                command.extend(custom_args.split())
        
        # Generate output file path with sea_md naming convention
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        date = datetime.now().strftime("%Y%m%d")
        hostname = os.environ.get('COMPUTERNAME', 'unknown') if os.name == 'nt' else os.uname().nodename
        safe_hostname = ''.join(c for c in hostname if c.isalnum() or c in '-_').lower()
        
        # Create sea_md directory and filename
        sea_md_name = f"sea_md_{safe_hostname}_{date}_{timestamp}"
        sea_md_dir = os.path.join(self.output_dir, sea_md_name)
        output_file = os.path.join(sea_md_dir, f"{sea_md_name}.lime")
        command.append(output_file)
        
        # Update preview
        command_str = " ".join(command)
        self.command_preview.setText(command_str)
    
    def start_dump(self):
        """Start the memory dump process."""
        # Clear any previous errors
        self.error_buffer.clear()
        
        # Validate collection type selection
        if not (self.basic_radio.isChecked() or self.compressed_radio.isChecked() or self.advanced_radio.isChecked()):
            QMessageBox.warning(self, "No Collection Type", "Please select a collection type first.")
            return
        
        # Validate output path - check both self.output_dir and text field
        output_path = self.output_dir or self.output_path_edit.text().strip()
        if not output_path:
            QMessageBox.warning(self, "No Output Path", "Please enter or select an output directory first.")
            return
        
        # Ensure self.output_dir is synchronized
        self.output_dir = output_path
        
        # Generate filename using sea_md naming convention
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        date = datetime.now().strftime("%Y%m%d")
        hostname = os.environ.get('COMPUTERNAME', 'unknown') if os.name == 'nt' else os.uname().nodename
        safe_hostname = ''.join(c for c in hostname if c.isalnum() or c in '-_').lower()
        sea_md_name = f"sea_md_{safe_hostname}_{date}_{timestamp}"
        
        # Check if the output directory exists and create it if necessary
        if not os.path.exists(self.output_dir):
            try:
                os.makedirs(self.output_dir, exist_ok=True)
            except Exception as e:
                QMessageBox.critical(self, "Directory Error", f"Failed to create output directory '{self.output_dir}': {str(e)}")
                return
        
        # Build command based on collection type
        from infrastructure.general.system_utils import SystemUtils
        avml_path = SystemUtils.get_binary_path("avml")
        command = [avml_path]
        
        if self.compressed_radio.isChecked():
            command.append("--compress")
        elif self.advanced_radio.isChecked():
            # Add memory source if specified
            memory_source = self.memory_source_combo.currentData()
            if memory_source:  # Only add if not empty
                command.extend(["--source", memory_source])
            
            # Add custom arguments
            custom_args = self.custom_args_edit.text().strip()
            if custom_args:
                command.extend(custom_args.split())
        
        # Create sea_md subdirectory
        sea_md_dir = os.path.join(self.output_dir, sea_md_name)
        try:
            os.makedirs(sea_md_dir, exist_ok=True)
        except Exception as e:
            QMessageBox.critical(self, "Directory Error", f"Failed to create sea_md directory: {str(e)}")
            return
        
        # Add output file with sea_md naming convention
        output_path = os.path.join(sea_md_dir, f"{sea_md_name}.lime")
        command.append(output_path)
        
        # Store the output path for use in dump_finished
        self.current_output_path = output_path
        
        # Create metadata file
        collection_type = "basic"
        if self.compressed_radio.isChecked():
            collection_type = "compressed"
        elif self.advanced_radio.isChecked():
            collection_type = "advanced"
        
        # Store start time for duration calculation
        start_time = datetime.now()
        self.dump_start_time = start_time
        
        # Initialize output buffers
        self.stdout_buffer = []
        self.error_buffer.clear()
        
        # Detect available memory sources
        available_sources = self.detect_available_memory_sources()
        
        # Get system information
        import platform
        import psutil
        
        metadata = {
            "collection_info": {
                "start_timestamp": start_time.isoformat(),
                "collection_type": collection_type,
                "compression": self.compressed_radio.isChecked(),
                "format": "lime",  # AVML always outputs in LIME format
                "verbose": False,  # Verbose option removed (not supported by AVML)
                "custom_args": self.custom_args_edit.text().strip() if self.advanced_radio.isChecked() else "",
                "memory_source_selected": self.memory_source_combo.currentData() if self.advanced_radio.isChecked() and self.memory_source_combo.currentData() else "",
                "user_selected_source": bool(self.advanced_radio.isChecked() and self.memory_source_combo.currentData()),
                "available_memory_sources": available_sources
            },
            "system_info": {
                "hostname": hostname,
                "platform": platform.platform(),
                "architecture": platform.architecture()[0],
                "processor": platform.processor(),
                "python_version": platform.python_version(),
                "total_memory_gb": round(psutil.virtual_memory().total / (1024**3), 2),
                "available_memory_gb": round(psutil.virtual_memory().available / (1024**3), 2),
                "cpu_count": psutil.cpu_count(),
                "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat()
            },
            "command_info": {
                "command": " ".join(command),
                "avml_path": avml_path,
                "working_directory": os.getcwd()
            },
            "output_info": {
                "output_file": output_path,
                "output_directory": sea_md_dir,
                "filename": f"{sea_md_name}.lime",
                "metadata_file": f"{sea_md_name}_metadata.json"
            },
            "status": "in_progress"
        }
        
        metadata_path = os.path.join(sea_md_dir, f"{sea_md_name}_metadata.json")
        try:
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
        except Exception as e:
            QMessageBox.warning(self, "Warning", f"Failed to create metadata file: {str(e)}")
        
        # Start process
        self.process = QProcess(self)
        self.process.finished.connect(self.dump_finished)
        self.process.readyReadStandardOutput.connect(self.handle_stdout)
        self.process.readyReadStandardError.connect(self.handle_stderr)
        
        # Update UI
        self.set_controls_enabled(False)
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.status_label.setText("Dumping memory...")
        self.status_label.setStyleSheet("color: #ffffff; font-size: 14px;")
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        
        # Start the process
        self.process.start(command[0], command[1:])
        
        # Emit signal
        self.dump_started.emit(output_path)
    
    def stop_dump(self):
        """Stop the memory dump process."""
        if self.process and self.process.state() == QProcess.Running:
            self.process.terminate()
            if not self.process.waitForFinished(5000):
                self.process.kill()
        
        self.dump_stopped.emit()
    
    def handle_stdout(self):
        """Handle stdout from the AVML process."""
        if self.process:
            data = self.process.readAllStandardOutput().data().decode('utf-8', errors='ignore')
            if data.strip():
                # Store output for analysis
                if not hasattr(self, 'stdout_buffer'):
                    self.stdout_buffer = []
                self.stdout_buffer.append(data.strip())
                
                current_text = self.command_preview.toPlainText()
                self.command_preview.setPlainText(current_text + "\n" + data.strip())
    
    def handle_stderr(self):
        """Handle stderr from the AVML process."""
        if self.process:
            data = self.process.readAllStandardError().data().decode('utf-8', errors='ignore')
            if data.strip():
                # Collect stderr for error reporting
                self.error_buffer.append(data.strip())
                
                # Also display in command preview
                current_text = self.command_preview.toPlainText()
                self.command_preview.setPlainText(current_text + "\nERROR: " + data.strip())
    
    def dump_finished(self, exit_code, exit_status):
        """Handle completion of the memory dump process."""
        # Calculate completion time and duration
        end_time = datetime.now()
        start_time = getattr(self, 'dump_start_time', end_time)
        duration = (end_time - start_time).total_seconds()
        
        # Update UI
        self.set_controls_enabled(True)
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.progress_bar.setVisible(False)
        
        # Update metadata with completion information
        self._update_completion_metadata(exit_code, end_time, duration)
        
        if exit_code == 0:
            # Analyze memory source used and display info
            memory_analysis = self.analyze_memory_source_used()
            source_info = f" (Source: {memory_analysis['source_used']})"
            
            self.status_label.setText(f"Dump completed successfully{source_info}")
            self.status_label.setStyleSheet("color: #51cf66; font-size: 14px;")
            
            # Show memory source info in command preview
            current_text = self.command_preview.toPlainText()
            source_msg = f"\n\n=== Memory Source Analysis ===\nDetected source: {memory_analysis['source_used']}\nDetection method: {memory_analysis['detection_method']}\nConfidence: {memory_analysis['confidence']}"
            if 'available_sources_at_runtime' in memory_analysis:
                source_msg += f"\nAvailable sources: {', '.join(memory_analysis['available_sources_at_runtime'])}"
            self.command_preview.setPlainText(current_text + source_msg)
            
            # Change status to "Ready" after 5 seconds (longer to read source info)
            QTimer.singleShot(5000, lambda: (
                self.status_label.setText("Ready"),
                self.status_label.setStyleSheet("color: #4ecdc4; font-size: 14px;")
            ))
            
            # Show success message
            output_path = getattr(self, 'current_output_path', 'Unknown location')
            
            # Format duration in hours, minutes and seconds for better readability
            if duration >= 3600:  # 1 hour or more
                hours = int(duration // 3600)
                remaining_minutes = int((duration % 3600) // 60)
                remaining_seconds = duration % 60
                if remaining_minutes > 0:
                    duration_text = f"{hours}h {remaining_minutes}m {remaining_seconds:.1f}s"
                else:
                    duration_text = f"{hours}h {remaining_seconds:.1f}s"
            elif duration >= 60:  # 1 minute or more
                minutes = int(duration // 60)
                seconds = duration % 60
                duration_text = f"{minutes}m {seconds:.1f}s"
            else:  # Less than 1 minute
                duration_text = f"{duration:.1f}s"
            
            QMessageBox.information(
                self,
                "Memory Dump Complete",
                f"Memory dump completed successfully.\n\nOutput file: {output_path}\n\nDuration: {duration_text}"
            )
        else:
            self.status_label.setText("Dump failed")
            self.status_label.setStyleSheet("color: #ff6b6b; font-size: 14px;")
            
            # Reset status to "Ready" after 10 seconds
            QTimer.singleShot(10000, lambda: (
                self.status_label.setText("Ready"),
                self.status_label.setStyleSheet("color: #4ecdc4; font-size: 14px;")
            ))
            
            # Show detailed error message
            error_details = "\n".join(self.error_buffer) if self.error_buffer else "Unknown error occurred"
            QMessageBox.critical(
                self,
                "Memory Dump Failed",
                f"Memory dump failed with exit code {exit_code}.\n\nError details:\n{error_details}"
            )
            
            self.dump_error.emit(f"Memory dump failed: {error_details}")
        
        # Clear error buffer for next dump
        self.error_buffer.clear()
        
        self.process = None
    
    def _update_completion_metadata(self, exit_code, end_time, duration):
        """Update metadata file with completion information."""
        try:
            # Get the metadata file path
            output_path = getattr(self, 'current_output_path', '')
            if not output_path:
                return
            
            # Construct metadata file path
            output_dir = os.path.dirname(output_path)
            base_name = os.path.splitext(os.path.basename(output_path))[0]
            metadata_path = os.path.join(output_dir, f"{base_name}_metadata.json")
            
            # Read existing metadata
            metadata = {}
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
            
            # Calculate file information if dump was successful
            file_info = {}
            if exit_code == 0 and os.path.exists(output_path):
                import hashlib
                
                # Get file size
                file_size = os.path.getsize(output_path)
                
                # Calculate MD5 and SHA256 hashes
                md5_hash = hashlib.md5()
                sha256_hash = hashlib.sha256()
                
                with open(output_path, 'rb') as f:
                    for chunk in iter(lambda: f.read(4096), b""):
                        md5_hash.update(chunk)
                        sha256_hash.update(chunk)
                
                file_info = {
                    "file_size_bytes": file_size,
                    "file_size_mb": round(file_size / (1024 * 1024), 2),
                    "file_size_gb": round(file_size / (1024 * 1024 * 1024), 2),
                    "md5_hash": md5_hash.hexdigest(),
                    "sha256_hash": sha256_hash.hexdigest(),
                    "file_exists": True
                }
            else:
                file_info = {
                    "file_exists": False,
                    "error": "Dump failed or file not found"
                }
            
            # Add completion information
            completion_info = {
                "end_timestamp": end_time.isoformat(),
                "duration_seconds": round(duration, 2),
                "duration_formatted": f"{int(duration // 60)}m {int(duration % 60)}s",
                "exit_code": exit_code,
                "status": "completed" if exit_code == 0 else "failed",
                "success": exit_code == 0
            }
            
            # Analyze which memory source was actually used
            memory_source_analysis = self.analyze_memory_source_used()
            
            # Update metadata
            metadata["completion_info"] = completion_info
            metadata["file_info"] = file_info
            metadata["memory_source_analysis"] = memory_source_analysis
            metadata["status"] = "completed" if exit_code == 0 else "failed"
            
            # Add error information if dump failed
            if exit_code != 0:
                error_details = "\n".join(self.error_buffer) if hasattr(self, 'error_buffer') and self.error_buffer else "Unknown error"
                metadata["error_info"] = {
                    "error_details": error_details,
                    "exit_code": exit_code
                }
            
            # Write updated metadata
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
                
        except Exception as e:
            print(f"Error updating metadata: {e}")
    
    def keyPressEvent(self, event):
        """Handle key press events, especially ESC key."""
        if event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)
    
    def closeEvent(self, event):
        """Handle dialog close event with confirmation."""
        # Show confirmation dialog
        reply = QMessageBox.question(
            self, 
            'Confirm Exit',
            'Are you sure you want to close the Memory Dump dialog?',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self.process and self.process.state() == QProcess.Running:
                # Stop the dump process if it's running
                self.stop_dump()
            event.accept()
        else:
            event.ignore()