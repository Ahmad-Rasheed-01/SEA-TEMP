"""Network capture dialog for configuring and running tcpdump captures."""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QSpinBox, QComboBox, QCheckBox, QPushButton,
    QTextEdit, QTabWidget, QWidget, QSlider, QProgressBar,
    QDialogButtonBox, QFrame, QFormLayout, QFileDialog, QMessageBox
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QProcess
from PyQt5.QtGui import QFont, QIcon, QKeySequence
import subprocess
import os
import sys
import json
from datetime import datetime
from ..styling.theme import StyleManager


class NetworkCaptureDialog(QDialog):
    """Dialog for configuring and running network traffic captures using tcpdump."""
    
    # Signals
    capture_started = pyqtSignal(str)  # interface_name
    capture_stopped = pyqtSignal()
    capture_error = pyqtSignal(str)  # error_message
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Network Capture Configuration")
        self.setModal(True)
        self.resize(700, 600)
        
        # Initialize variables
        self.output_dir = ""
        self.process = None
        from infrastructure.general.system_utils import SystemUtils
        self.tcpdump_path = SystemUtils.get_binary_path("tcpdump")
        self.capture_active = False  # Track capture state for locking
        self.error_buffer = []  # Buffer to collect error messages
        
        self.init_ui()
        self.check_tcpdump()
        self.load_interfaces()
        self.update_command_preview()
    
    def init_ui(self):
        """Initialize the dialog UI with tabs for different configuration sections."""
        layout = QVBoxLayout(self)
        
        # Header with icon and description
        header_frame = QFrame()
        header_frame.setFrameStyle(QFrame.StyledPanel)
        header_layout = QHBoxLayout(header_frame)
        
        header_icon = QLabel("🔴")
        header_icon.setStyleSheet("font-size: 24px;")
        header_title = QLabel("Live Network Capture Configuration")
        header_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #e74c3c;")
        header_desc = QLabel("Configure tcpdump parameters for live network traffic capture")
        header_desc.setStyleSheet("color: #7f8c8d; font-size: 12px;")
        
        header_text_layout = QVBoxLayout()
        header_text_layout.addWidget(header_title)
        header_text_layout.addWidget(header_desc)
        
        header_layout.addWidget(header_icon)
        header_layout.addLayout(header_text_layout)
        header_layout.addStretch()
        
        layout.addWidget(header_frame)
        
        # Main configuration tabs
        self.tab_widget = QTabWidget()
        
        # Basic Configuration Tab
        self.basic_tab = self.create_basic_tab()
        self.tab_widget.addTab(self.basic_tab, "Basic Settings")
        
        # Advanced Configuration Tab
        self.advanced_tab = self.create_advanced_tab()
        self.tab_widget.addTab(self.advanced_tab, "Advanced")
        
        # Output & Storage Tab
        self.output_tab = self.create_output_tab()
        self.tab_widget.addTab(self.output_tab, "Output | Storage")
        
        layout.addWidget(self.tab_widget)
        
        # Persistent bottom section with command preview and controls
        self.create_persistent_bottom_section(layout)
    
    def create_basic_tab(self):
        """Create the basic configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Modern input field styling - consistent with memory dump dialog
        input_style = """
            QLineEdit, QComboBox, QSpinBox {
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
            QLineEdit:hover, QComboBox:hover, QSpinBox:hover {
                border: 2px solid #0078d4;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
                border: 2px solid #106ebe;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
                outline: none;
            }
            QSpinBox::up-button {
                subcontrol-origin: border;
                subcontrol-position: top right;
                width: 20px;
                border-left: 1px solid #4a4a4a;
                border-bottom: 1px solid #4a4a4a;
                border-top-right-radius: 6px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a4a4a, stop:1 #3a3a3a);
            }
            QSpinBox::up-button:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
            }
            QSpinBox::up-button:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #106ebe, stop:1 #0078d4);
            }
            QSpinBox::up-arrow {
                image: none;
                width: 0;
                height: 0;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-bottom: 6px solid #ffffff;
                margin: 2px;
            }
            QSpinBox::down-button {
                subcontrol-origin: border;
                subcontrol-position: bottom right;
                width: 20px;
                border-left: 1px solid #4a4a4a;
                border-top: 1px solid #4a4a4a;
                border-bottom-right-radius: 6px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a4a4a, stop:1 #3a3a3a);
            }
            QSpinBox::down-button:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
            }
            QSpinBox::down-button:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #106ebe, stop:1 #0078d4);
            }
            QSpinBox::down-arrow {
                image: none;
                width: 0;
                height: 0;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 6px solid #ffffff;
                margin: 2px;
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
        
        # Interface selection
        interface_group = QGroupBox("Network Interface")
        interface_layout = QVBoxLayout(interface_group)
        
        self.interface_combo = QComboBox()
        self.interface_combo.setMinimumWidth(300)
        self.interface_combo.setStyleSheet(input_style)
        self.interface_combo.currentTextChanged.connect(self.update_command_preview)
        interface_layout.addWidget(self.interface_combo)
        
        layout.addWidget(interface_group)
        
        # Output directory
        output_group = QGroupBox("Output Location")
        output_layout = QHBoxLayout(output_group)
        
        self.output_path = QLineEdit()
        self.output_path.setPlaceholderText("Enter or select output directory...")
        self.output_path.setStyleSheet(input_style)
        self.output_path.textChanged.connect(self.on_output_path_changed)
        output_layout.addWidget(self.output_path)
        
        self.browse_button = QPushButton("Browse...")
        self.browse_button.clicked.connect(self.select_output_directory)
        output_layout.addWidget(self.browse_button)
        
        layout.addWidget(output_group)
        
        # Basic filter
        filter_group = QGroupBox("Capture Filter")
        filter_layout = QVBoxLayout(filter_group)
        
        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("Enter BPF filter expression (e.g., 'port 80' or 'host 192.168.1.1')")
        self.filter_input.setStyleSheet(input_style)
        self.filter_input.textChanged.connect(self.update_command_preview)
        filter_layout.addWidget(self.filter_input)
        
        # Filter help text
        filter_help = QLabel("Common filters: 'port 80' (HTTP), 'port 443' (HTTPS), 'icmp' (ping), 'host 192.168.1.1'")
        filter_help.setStyleSheet("color: #7f8c8d; font-size: 10px;")
        filter_layout.addWidget(filter_help)
        
        layout.addWidget(filter_group)
        layout.addStretch()
        
        return widget
    
    def create_advanced_tab(self):
        """Create the advanced configuration tab."""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        # Modern input field styling - consistent with memory dump dialog
        input_style = """
            QLineEdit, QComboBox, QSpinBox {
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
            QLineEdit:hover, QComboBox:hover, QSpinBox:hover {
                border: 2px solid #0078d4;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
                border: 2px solid #106ebe;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
                outline: none;
            }
            QSpinBox::up-button {
                subcontrol-origin: border;
                subcontrol-position: top right;
                width: 20px;
                border-left: 1px solid #4a4a4a;
                border-bottom: 1px solid #4a4a4a;
                border-top-right-radius: 6px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a4a4a, stop:1 #3a3a3a);
            }
            QSpinBox::up-button:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
            }
            QSpinBox::up-button:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #106ebe, stop:1 #0078d4);
            }
            QSpinBox::up-arrow {
                image: none;
                width: 0;
                height: 0;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-bottom: 6px solid #ffffff;
                margin: 2px;
            }
            QSpinBox::down-button {
                subcontrol-origin: border;
                subcontrol-position: bottom right;
                width: 20px;
                border-left: 1px solid #4a4a4a;
                border-top: 1px solid #4a4a4a;
                border-bottom-right-radius: 6px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a4a4a, stop:1 #3a3a3a);
            }
            QSpinBox::down-button:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
            }
            QSpinBox::down-button:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #106ebe, stop:1 #0078d4);
            }
            QSpinBox::down-arrow {
                image: none;
                width: 0;
                height: 0;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 6px solid #ffffff;
                margin: 2px;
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
        """
        
        # BPF Filter
        self.bpf_input = QLineEdit()
        self.bpf_input.setPlaceholderText("Advanced BPF filter expression")
        self.bpf_input.setStyleSheet(input_style)
        self.bpf_input.textChanged.connect(self.update_command_preview)
        layout.addRow("BPF Filter:", self.bpf_input)
        
        # Snapshot length
        self.snaplen_spinbox = QSpinBox()
        self.snaplen_spinbox.setRange(68, 65535)
        self.snaplen_spinbox.setValue(65535)
        self.snaplen_spinbox.setSingleStep(100)
        self.snaplen_spinbox.setStyleSheet(input_style)
        self.snaplen_spinbox.valueChanged.connect(self.update_command_preview)
        layout.addRow("Snapshot Length:", self.snaplen_spinbox)
        
        # Buffer size
        self.buffer_spinbox = QSpinBox()
        self.buffer_spinbox.setRange(1, 100)
        self.buffer_spinbox.setValue(10)
        self.buffer_spinbox.setSingleStep(1)
        self.buffer_spinbox.setSuffix(" MB")
        self.buffer_spinbox.setStyleSheet(input_style)
        self.buffer_spinbox.valueChanged.connect(self.update_command_preview)
        layout.addRow("Buffer Size:", self.buffer_spinbox)
        
        # Promiscuous mode
        self.promisc_checkbox = QCheckBox("Enable")
        self.promisc_checkbox.setChecked(True)
        self.promisc_checkbox.stateChanged.connect(self.update_command_preview)
        layout.addRow("Promiscuous Mode:", self.promisc_checkbox)
        
        # Timestamp precision
        self.timestamp_combo = QComboBox()
        self.timestamp_combo.addItems(["Microsecond", "Nanosecond"])
        self.timestamp_combo.setStyleSheet(input_style)
        self.timestamp_combo.currentTextChanged.connect(self.update_command_preview)
        layout.addRow("Timestamp Precision:", self.timestamp_combo)
        
        return widget
    
    def create_output_tab(self):
        """Create the output and storage configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Modern input field styling - consistent with memory dump dialog
        input_style = """
            QSpinBox {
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
            QSpinBox:hover {
                border: 2px solid #0078d4;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
            }
            QSpinBox:focus {
                border: 2px solid #106ebe;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
                outline: none;
            }
            QSpinBox::up-button {
                subcontrol-origin: border;
                subcontrol-position: top right;
                width: 20px;
                border-left: 1px solid #4a4a4a;
                border-bottom: 1px solid #4a4a4a;
                border-top-right-radius: 6px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a4a4a, stop:1 #3a3a3a);
            }
            QSpinBox::up-button:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
            }
            QSpinBox::up-button:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #106ebe, stop:1 #0078d4);
            }
            QSpinBox::up-arrow {
                image: none;
                width: 0;
                height: 0;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-bottom: 6px solid #ffffff;
                margin: 2px;
            }
            QSpinBox::down-button {
                subcontrol-origin: border;
                subcontrol-position: bottom right;
                width: 20px;
                border-left: 1px solid #4a4a4a;
                border-top: 1px solid #4a4a4a;
                border-bottom-right-radius: 6px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a4a4a, stop:1 #3a3a3a);
            }
            QSpinBox::down-button:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
            }
            QSpinBox::down-button:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #106ebe, stop:1 #0078d4);
            }
            QSpinBox::down-arrow {
                image: none;
                width: 0;
                height: 0;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 6px solid #ffffff;
                margin: 2px;
            }
        """
        
        # File format
        format_group = QGroupBox("File Format")
        format_layout = QVBoxLayout(format_group)
        
        self.pcap_radio = QCheckBox("PCAP (Standard)")
        self.pcap_radio.setChecked(True)
        self.pcap_radio.toggled.connect(self.update_command_preview)
        format_layout.addWidget(self.pcap_radio)
        
        self.pcapng_radio = QCheckBox("PCAPNG (Extended)")
        self.pcapng_radio.toggled.connect(self.update_command_preview)
        format_layout.addWidget(self.pcapng_radio)
        
        format_group.setLayout(format_layout)
        layout.addWidget(format_group)
        
        # File rotation
        rotation_group = QGroupBox("File Rotation")
        rotation_layout = QFormLayout(rotation_group)
        
        self.file_size_spinbox = QSpinBox()
        self.file_size_spinbox.setRange(1, 1000)
        self.file_size_spinbox.setValue(5)
        self.file_size_spinbox.setSuffix(" MB")
        self.file_size_spinbox.setStyleSheet(input_style)
        self.file_size_spinbox.valueChanged.connect(self.update_command_preview)
        rotation_layout.addRow("Rotate after:", self.file_size_spinbox)
        
        self.file_count_spinbox = QSpinBox()
        self.file_count_spinbox.setRange(0, 100)
        self.file_count_spinbox.setValue(0)
        self.file_count_spinbox.setSpecialValueText("Unlimited")
        self.file_count_spinbox.setStyleSheet(input_style)
        self.file_count_spinbox.valueChanged.connect(self.update_command_preview)
        rotation_layout.addRow("Max files:", self.file_count_spinbox)
        
        rotation_group.setLayout(rotation_layout)
        layout.addWidget(rotation_group)
        
        # Metadata
        metadata_group = QGroupBox("Metadata")
        metadata_layout = QVBoxLayout(metadata_group)
        
        self.generate_metadata_checkbox = QCheckBox("Generate metadata file")
        self.generate_metadata_checkbox.setChecked(True)
        metadata_layout.addWidget(self.generate_metadata_checkbox)
        
        metadata_group.setLayout(metadata_layout)
        layout.addWidget(metadata_group)
        
        layout.addStretch()
        return widget
    

    def create_persistent_bottom_section(self, parent_layout):
        """Create the persistent bottom section with command preview and controls."""
        # Separator line
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        parent_layout.addWidget(separator)
        
        # Command preview section
        preview_group = QGroupBox("Command Preview")
        preview_layout = QVBoxLayout(preview_group)
        preview_layout.setContentsMargins(5, 5, 5, 5)  # Reduce margins
        preview_layout.setSpacing(0)  # Remove spacing
        
        self.command_preview = QTextEdit()
        self.command_preview.setReadOnly(True)
        # Fixed height with scrolling instead of auto-resize
        self.command_preview.setFixedHeight(120)  # Fixed height for scrollable area
        self.command_preview.setStyleSheet("font-family: monospace; background-color: #f0f0f0; color: #333333;")
        # Remove document margins to eliminate extra spacing
        self.command_preview.document().setDocumentMargin(2)
        # Enable auto-scroll to bottom when content changes
        self.command_preview.textChanged.connect(self.auto_scroll_to_bottom)
        preview_layout.addWidget(self.command_preview)
        
        parent_layout.addWidget(preview_group)
        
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
        
        self.start_button = QPushButton("Start Capture")
        self.start_button.clicked.connect(self.start_capture)
        self.start_button.setMinimumWidth(120)
        self.start_button.setStyleSheet("QPushButton { background-color: #27ae60; color: white; padding: 8px; }")
        button_layout.addWidget(self.start_button)
        
        self.stop_button = QPushButton("Stop Capture")
        self.stop_button.clicked.connect(self.stop_capture)
        self.stop_button.setEnabled(False)
        self.stop_button.setMinimumWidth(120)
        self.stop_button.setStyleSheet("QPushButton { background-color: #e74c3c; color: white; padding: 8px; }")
        button_layout.addWidget(self.stop_button)
        
        controls_layout.addLayout(button_layout)
        
        parent_layout.addWidget(controls_frame)
    
    def check_tcpdump(self):
        """Check if tcpdump binary exists and is executable."""
        if not os.path.exists(self.tcpdump_path):
            QMessageBox.critical(
                self, 
                "Error", 
                f"tcpdump binary not found.\nExpected location: {self.tcpdump_path}\n\nPlease ensure tcpdump is installed in the bin directory."
            )
            self.start_button.setEnabled(False)
            return False
        
        if not os.access(self.tcpdump_path, os.X_OK):
            try:
                os.chmod(self.tcpdump_path, 0o755)
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Permission Error",
                    f"Cannot make tcpdump executable: {str(e)}"
                )
                self.start_button.setEnabled(False)
                return False
        
        return True
    
    def load_interfaces(self):
        """Load available network interfaces."""
        self.interface_combo.clear()
        
        try:
            result = subprocess.run(
                [self.tcpdump_path, '-D'],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                raise subprocess.CalledProcessError(result.returncode, 'tcpdump -D')
            
            lines = result.stdout.strip().split('\n')
            if not lines:
                raise ValueError("No output from tcpdump -D")
            
            found = False
            for line in lines:
                if '.' in line:
                    iface_info = line.split('.', 1)[1].strip()
                    iface_name = iface_info.split(' ')[0]
                    if iface_name:
                        self.interface_combo.addItem(iface_name)
                        found = True
            
            if not found:
                self.interface_combo.addItem("No interfaces found")
                self.start_button.setEnabled(False)
            else:
                self.start_button.setEnabled(True)
                
        except Exception as e:
            QMessageBox.warning(
                self,
                "Interface Detection Failed",
                f"Failed to load network interfaces: {str(e)}\n\nYou may need to run as administrator."
            )
            self.interface_combo.addItem("Interface detection failed")
            self.start_button.setEnabled(False)
    
    def on_output_path_changed(self):
        """Handle manual text input in the output directory field."""
        path = self.output_path.text().strip()
        if path:
            # Always update the output_dir with what the user entered
            # The update_command_preview method will validate if it exists
            self.output_dir = path
            self.update_command_preview()
        else:
            self.output_dir = ""
            self.update_command_preview()
    
    def select_output_directory(self):
        """Open a file dialog to select the output directory."""
        # Use current working directory as starting point for consistency
        current_dir = self.output_path.text() or os.getcwd()
        path = QFileDialog.getExistingDirectory(
            self,
            "Select Output Directory",
            current_dir
        )
        
        if path:
            self.output_dir = path
            # Temporarily disconnect to avoid duplicate calls
            self.output_path.blockSignals(True)
            self.output_path.setText(path)
            self.output_path.blockSignals(False)
            self.update_command_preview()
    
    def auto_scroll_to_bottom(self):
        """Auto-scroll to bottom when content changes."""
        # Use QTimer.singleShot to delay scrolling until after layout update
        QTimer.singleShot(0, self._perform_scroll_to_bottom)
    
    def _perform_scroll_to_bottom(self):
        """Perform the actual scroll to bottom."""
        scrollbar = self.command_preview.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def set_tabs_enabled(self, enabled):
        """Enable or disable configuration tabs."""
        for i in range(self.tab_widget.tabBar().count()):
            self.tab_widget.tabBar().setTabEnabled(i, enabled)
    
    def update_command_preview(self):
        """Update the command preview based on current settings."""
        if not hasattr(self, 'command_preview'):
            return
            
        interface = self.interface_combo.currentText()
        if not interface or interface in ["No interfaces found", "Interface detection failed"]:
            self.command_preview.setText("Please select a valid interface")
            return
        
        if not self.output_dir:
            self.command_preview.setText("Please enter or select an output directory")
            return
        
        # Validate that the output directory exists
        if not os.path.isdir(self.output_dir):
            self.command_preview.setText(f"Warning: The directory '{self.output_dir}' does not exist. Please enter a valid directory path.")
            return
        
        # Build command with sea_nc filename for preview
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        date = datetime.now().strftime("%Y%m%d")
        hostname = os.environ.get('COMPUTERNAME', 'unknown') if os.name == 'nt' else os.uname().nodename
        safe_hostname = ''.join(c for c in hostname if c.isalnum() or c in '-_').lower()
        output_file = os.path.join(self.output_dir, f"sea_nc_{safe_hostname}_{date}_{timestamp}", f"sea_nc_{safe_hostname}_{date}_{timestamp}.pcap")
        cmd = [self.tcpdump_path, '-i', interface]
        
        # Add options based on settings
        if hasattr(self, 'promisc_checkbox') and not self.promisc_checkbox.isChecked():
            cmd.append('-p')  # Disable promiscuous mode
        
        # Snapshot length
        if hasattr(self, 'snaplen_spinbox') and self.snaplen_spinbox.value() != 65535:
            cmd.extend(['-s', str(self.snaplen_spinbox.value())])
        
        # Buffer size
        if hasattr(self, 'buffer_spinbox'):
            cmd.extend(['-B', str(self.buffer_spinbox.value() * 1024)])
        
        # File size limit for rotation
        if hasattr(self, 'file_size_spinbox'):
            cmd.extend(['-C', str(self.file_size_spinbox.value())])
        
        # File count limit
        if hasattr(self, 'file_count_spinbox') and self.file_count_spinbox.value() > 0:
            cmd.extend(['-W', str(self.file_count_spinbox.value())])
        
        # Timestamp precision
        if hasattr(self, 'timestamp_combo') and self.timestamp_combo.currentText() == "Nanosecond":
            cmd.append('-j')
        
        # Output file
        cmd.extend(['-w', output_file])
        
        # Filter expression
        filter_expr = ""
        if hasattr(self, 'filter_input') and self.filter_input.text().strip():
            filter_expr = self.filter_input.text().strip()
        elif hasattr(self, 'bpf_input') and self.bpf_input.text().strip():
            filter_expr = self.bpf_input.text().strip()
        
        if filter_expr:
            cmd.append(filter_expr)
        
        # Update preview
        self.command_preview.setText(' '.join(cmd))
    
    def start_capture(self):
        """Start the network capture."""
        # Validate configuration
        if not self.output_dir:
            QMessageBox.warning(self, "No Output Path", "Please enter or select an output directory first.")
            return
        
        interface = self.interface_combo.currentText().strip()
        if not interface or interface in ["No interfaces found", "Interface detection failed"]:
            QMessageBox.critical(self, "No Interface", "No valid interface selected.")
            return
        
        # Check if the output directory exists and create it if necessary
        if not os.path.exists(self.output_dir):
            try:
                os.makedirs(self.output_dir, exist_ok=True)
            except Exception as e:
                QMessageBox.critical(self, "Directory Error", f"Failed to create output directory '{self.output_dir}': {str(e)}")
                return
        
        # Generate timestamp and hostname for consistent naming
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        date = datetime.now().strftime("%Y%m%d")
        hostname = os.environ.get('COMPUTERNAME', 'unknown') if os.name == 'nt' else os.uname().nodename
        safe_hostname = ''.join(c for c in hostname if c.isalnum() or c in '-_').lower()
        
        # Create capture subdirectory with sea_nc naming convention
        capture_dir = os.path.join(self.output_dir, f"sea_nc_{safe_hostname}_{date}_{timestamp}")
        try:
            os.makedirs(capture_dir, exist_ok=True)
        except Exception as e:
            QMessageBox.critical(self, "Directory Error", f"Failed to create capture directory: {str(e)}")
            return
        
        # Build tcpdump command with sea_nc filename convention
        output_file = os.path.join(capture_dir, f"sea_nc_{safe_hostname}_{date}_{timestamp}.pcap")
        cmd = [self.tcpdump_path, '-i', interface, '-w', output_file]
        
        # Add options based on settings
        if not self.promisc_checkbox.isChecked():
            cmd.append('-p')  # Disable promiscuous mode
        
        # Snapshot length
        if self.snaplen_spinbox.value() != 65535:
            cmd.extend(['-s', str(self.snaplen_spinbox.value())])
        
        # Buffer size
        cmd.extend(['-B', str(self.buffer_spinbox.value() * 1024)])
        
        # File size limit for rotation
        cmd.extend(['-C', str(self.file_size_spinbox.value())])
        
        # File count limit
        if self.file_count_spinbox.value() > 0:
            cmd.extend(['-W', str(self.file_count_spinbox.value())])
        
        # Timestamp precision
        if self.timestamp_combo.currentText() == "Nanosecond":
            cmd.append('-j')
        
        # Filter expression
        filter_expr = ""
        if self.filter_input.text().strip():
            filter_expr = self.filter_input.text().strip()
        elif self.bpf_input.text().strip():
            filter_expr = self.bpf_input.text().strip()
        
        if filter_expr:
            cmd.append(filter_expr)
        
        # Store capture start time and output path for completion metadata
        self.capture_start_time = datetime.now()
        self.current_output_file = output_file
        
        # Generate comprehensive metadata file
        if self.generate_metadata_checkbox.isChecked():
            # Get system information
            import platform
            import psutil
            
            # Create comprehensive metadata with sea_nc naming convention
            sea_nc_name = f"sea_nc_{safe_hostname}_{date}_{timestamp}"
            metadata_file = os.path.join(capture_dir, f"{sea_nc_name}_metadata.json")
            
            metadata = {
                "collection_info": {
                    "start_timestamp": self.capture_start_time.isoformat(),
                    "collection_type": "network_capture",
                    "interface": interface,
                    "filter_expression": filter_expr,
                    "capture_settings": {
                        "promiscuous_mode": self.promisc_checkbox.isChecked(),
                        "snapshot_length": self.snaplen_spinbox.value(),
                        "buffer_size_mb": self.buffer_spinbox.value(),
                        "file_size_limit_mb": self.file_size_spinbox.value(),
                        "file_count_limit": self.file_count_spinbox.value(),
                        "timestamp_precision": self.timestamp_combo.currentText()
                    }
                },
                "system_info": {
                    "hostname": safe_hostname,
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
                    "command": ' '.join(cmd),
                    "tcpdump_path": self.tcpdump_path,
                    "working_directory": os.getcwd()
                },
                "output_info": {
                    "output_file": output_file,
                    "output_directory": capture_dir,
                    "filename": f"{sea_nc_name}.pcap",
                    "metadata_file": f"{sea_nc_name}_metadata.json"
                },
                "status": "in_progress"
            }
            
            try:
                with open(metadata_file, 'w') as f:
                    json.dump(metadata, f, indent=2)
            except Exception as e:
                QMessageBox.warning(
                    self,
                    "Metadata Warning",
                    f"Failed to create metadata file: {str(e)}"
                )
        
        # Clear error buffer for new capture
        self.error_buffer.clear()
        
        # Start the process
        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(self.handle_stdout)
        self.process.readyReadStandardError.connect(self.handle_stderr)
        self.process.finished.connect(self.capture_finished)
        self.process.start(cmd[0], cmd[1:])
        
        # Update UI
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.status_label.setText("Capturing")
        self.status_label.setStyleSheet("color: #ffffff; font-size: 14px;")  # White for active
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        
        # Store current tab index to preserve user's selection
        current_tab_index = self.tab_widget.currentIndex()
        
        # Lock configuration tabs during capture
        self.capture_active = True
        self.set_tabs_enabled(False)
        
        # Restore the current tab index to prevent automatic switching
        self.tab_widget.setCurrentIndex(current_tab_index)
        
        # Emit signal
        self.capture_started.emit(interface)
    
    def stop_capture(self):
        """Stop the network capture."""
        if self.process:
            self.process.terminate()
            if not self.process.waitForFinished(3000):
                self.process.kill()
            self.process = None
        
        # Update UI
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.status_label.setText("Stopped")
        self.status_label.setStyleSheet("color: #ffffff; font-size: 14px;")  # White for stopped
        
        # Reset to Ready after 3 seconds
        QTimer.singleShot(3000, lambda: self.status_label.setText("Ready"))
        self.progress_bar.setVisible(False)
        
        # Unlock configuration tabs
        self.capture_active = False
        self.set_tabs_enabled(True)
        
        # Emit signal
        self.capture_stopped.emit()
    
    def handle_stdout(self):
        """Handle stdout from tcpdump process."""
        data = self.process.readAllStandardOutput()
        text = str(data, 'utf-8')
        # tcpdump typically doesn't output much to stdout during capture
        print(f"[TCPDUMP STDOUT] {text}")
    
    def handle_stderr(self):
        """Handle stderr from tcpdump process."""
        data = self.process.readAllStandardError()
        text = str(data, 'utf-8')
        # tcpdump outputs status information to stderr
        print(f"[TCPDUMP STDERR] {text}")
        
        # Collect all stderr output for error reporting
        if text.strip():
            self.error_buffer.append(text.strip())
        
        # Update status with packet count if available
        if "packets captured" in text:
            # Extract packet count from tcpdump output
            parts = text.strip().split()
            if len(parts) > 0 and parts[0].isdigit():
                self.status_label.setText(f"Capturing ({parts[0]} packets)")
            else:
                self.status_label.setText("Capturing")
            self.status_label.setStyleSheet("color: #ffffff; font-size: 14px;")  # White for info
    
    def capture_finished(self, exit_code, exit_status):
        """Handle capture process completion."""
        # Calculate completion time and duration
        end_time = datetime.now()
        start_time = getattr(self, 'capture_start_time', end_time)
        duration = (end_time - start_time).total_seconds()
        
        # Unlock configuration tabs
        self.capture_active = False
        self.set_tabs_enabled(True)
        
        # Update UI based on exit status
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.progress_bar.setVisible(False)
        
        # Update metadata with completion information
        self._update_completion_metadata(exit_code, end_time, duration)
        
        if exit_code == 0:
            self.status_label.setText("Capture completed successfully")
            self.status_label.setStyleSheet("color: #51cf66; font-size: 14px;")
            
            # Change status to "Ready" after 3 seconds
            QTimer.singleShot(3000, lambda: (
                self.status_label.setText("Ready"),
                self.status_label.setStyleSheet("color: #4ecdc4; font-size: 14px;")
            ))
            
            # Show success message with file information
            output_file = getattr(self, 'current_output_file', 'Unknown location')
            
            # Get file information from metadata if available
            try:
                output_dir = os.path.dirname(output_file)
                base_name = os.path.splitext(os.path.basename(output_file))[0]
                metadata_path = os.path.join(output_dir, f"{base_name}_metadata.json")
                
                file_count = 1
                total_size_mb = 0
                
                if os.path.exists(metadata_path):
                    with open(metadata_path, 'r') as f:
                        metadata = json.load(f)
                        if 'file_info' in metadata:
                            file_count = metadata['file_info'].get('files_generated', 1)
                            total_size_mb = metadata['file_info'].get('total_size_mb', 0)
                
                if file_count > 1:
                    message = f"Network capture completed successfully.\n\nFiles generated: {file_count} files\nTotal size: {total_size_mb:.2f} MB\nOutput directory: {output_dir}\n\nDuration: {duration:.2f} seconds"
                else:
                    message = f"Network capture completed successfully.\n\nOutput file: {output_file}\n\nDuration: {duration:.2f} seconds"
                    
            except Exception:
                message = f"Network capture completed successfully.\n\nOutput file: {output_file}\n\nDuration: {duration:.2f} seconds"
            
            QMessageBox.information(
                self,
                "Network Capture Complete",
                message
            )
        else:
            self.status_label.setText("Capture failed")
            self.status_label.setStyleSheet("color: #ff6b6b; font-size: 14px;")
            
            # Show detailed error message
            error_details = "\n".join(self.error_buffer) if self.error_buffer else "Unknown error occurred"
            QMessageBox.critical(
                self,
                "Network Capture Failed",
                f"Capture failed with exit code {exit_code}.\n\nError details:\n{error_details}\n\nPlease check your filter syntax and network interface settings."
            )
            
            self.capture_error.emit(f"Network capture failed: {error_details}")
        
        # Clear error buffer for next capture
        self.error_buffer.clear()
        
        self.process = None
    
    def _update_completion_metadata(self, exit_code, end_time, duration):
        """Update metadata file with completion information."""
        try:
            # Get the metadata file path
            output_file = getattr(self, 'current_output_file', '')
            if not output_file:
                return
            
            # Construct metadata file path
            output_dir = os.path.dirname(output_file)
            base_name = os.path.splitext(os.path.basename(output_file))[0]
            metadata_path = os.path.join(output_dir, f"{base_name}_metadata.json")
            
            # Read existing metadata
            metadata = {}
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
            
            # Calculate file information if capture was successful
            file_info = {}
            if exit_code == 0:
                import hashlib
                import glob
                
                # Detect all generated files (including rotated files)
                output_dir = os.path.dirname(output_file)
                base_name = os.path.splitext(os.path.basename(output_file))[0]
                
                # Look for all files matching the pattern (base file + rotated files)
                # tcpdump creates files like: file.pcap, file.pcap1, file.pcap2, etc.
                file_patterns = [
                    output_file,  # Original file (e.g., file.pcap)
                    os.path.join(output_dir, f"{os.path.basename(output_file)}[0-9]*"),  # Numbered rotation files (e.g., file.pcap1, file.pcap2)
                    os.path.join(output_dir, f"{base_name}.[0-9]*")   # Alternative dot-numbered pattern
                ]
                
                all_files = []
                for pattern in file_patterns:
                    matched_files = glob.glob(pattern)
                    all_files.extend(matched_files)
                
                # Also try a more comprehensive search for any files starting with the base name
                comprehensive_pattern = os.path.join(output_dir, f"{base_name}*")
                comprehensive_files = glob.glob(comprehensive_pattern)
                # Filter to only include files that look like capture files (have extensions like .pcap, .pcap1, etc.)
                for file_path in comprehensive_files:
                    filename = os.path.basename(file_path)
                    if filename.startswith(base_name) and ('.pcap' in filename or '.pcapng' in filename):
                        all_files.append(file_path)
                
                # Remove duplicates and sort
                all_files = sorted(list(set(all_files)))
                
                if all_files:
                    files_info = []
                    total_size = 0
                    
                    for file_path in all_files:
                        if os.path.exists(file_path):
                            file_size = os.path.getsize(file_path)
                            total_size += file_size
                            
                            # Calculate hashes for each file
                            md5_hash = hashlib.md5()
                            sha256_hash = hashlib.sha256()
                            
                            with open(file_path, 'rb') as f:
                                for chunk in iter(lambda: f.read(4096), b""):
                                    md5_hash.update(chunk)
                                    sha256_hash.update(chunk)
                            
                            files_info.append({
                                "filename": os.path.basename(file_path),
                                "full_path": file_path,
                                "file_size_bytes": file_size,
                                "file_size_mb": round(file_size / (1024 * 1024), 2),
                                "md5_hash": md5_hash.hexdigest(),
                                "sha256_hash": sha256_hash.hexdigest(),
                                "creation_time": datetime.fromtimestamp(os.path.getctime(file_path)).isoformat(),
                                "modification_time": datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()
                            })
                    
                    file_info = {
                        "files_generated": len(files_info),
                        "total_size_bytes": total_size,
                        "total_size_mb": round(total_size / (1024 * 1024), 2),
                        "total_size_gb": round(total_size / (1024 * 1024 * 1024), 2),
                        "files_info": files_info,
                        "primary_file": os.path.basename(output_file),
                        "file_rotation_used": len(files_info) > 1,
                        "capture_successful": True
                    }
                else:
                    file_info = {
                        "files_generated": 0,
                        "capture_successful": False,
                        "error": "No capture files found"
                    }
            else:
                file_info = {
                    "files_generated": 0,
                    "capture_successful": False,
                    "error": "Capture failed or file not found"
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
            
            # Update metadata
            metadata["completion_info"] = completion_info
            metadata["file_info"] = file_info
            metadata["status"] = "completed" if exit_code == 0 else "failed"
            
            # Add error information if capture failed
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
            print(f"Failed to update completion metadata: {str(e)}")
    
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
            'Are you sure you want to close the Network Capture dialog?',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self.process and self.process.state() == QProcess.Running:
                # Stop the capture process if it's running
                self.stop_capture()
                
                # Wait a moment for the process to stop
                QTimer.singleShot(1000, lambda: event.accept())
                event.ignore()
            else:
                event.accept()
        else:
            event.ignore()