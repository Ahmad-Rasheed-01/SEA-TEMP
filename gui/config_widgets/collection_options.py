from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QCheckBox,
    QPushButton, QScrollArea, QLabel
)
from PyQt5.QtCore import Qt
from ..components.base_config_widget import BaseConfigWidget


class CollectionOptions(BaseConfigWidget):
    """
    Widget for displaying and selecting collection options.
    """
    
    def __init__(self, parent=None):
        """
        Initialize the collection options widget.
        
        Args:
            parent: Parent widget.
        """
        # Initialize checkboxes dictionary for easier management
        self.checkboxes = {}
        super().__init__(parent)
    
    def create_checkbox(self, text, tooltip=None):
        """
        Create a checkbox with consistent styling.
        
        Args:
            text: Checkbox text.
            tooltip: Optional tooltip text.
            
        Returns:
            QCheckBox: Configured checkbox widget.
        """
        # Modern checkbox styling
        checkbox_style = """
            QCheckBox {
                font-size: 12px;
                font-weight: 500;
                spacing: 8px;
                padding: 4px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border: 2px solid #4a4a4a;
                border-radius: 3px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3a3a3a, stop:1 #2d2d2d);
            }
            QCheckBox::indicator:hover {
                border: 2px solid #0078d4;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
            }
            QCheckBox::indicator:checked {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
                border: 2px solid #106ebe;
            }
            QCheckBox::indicator:checked:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #106ebe, stop:1 #0078d4);
            }
        """
        
        checkbox = QCheckBox(text)
        checkbox.setStyleSheet(checkbox_style)
        if tooltip:
            checkbox.setToolTip(tooltip)
        
        # Connect to config change signal
        checkbox.toggled.connect(lambda: self.config_changed.emit(self.get_config()))
        
        return checkbox
    
    def get_config(self):
        """
        Get current configuration as a dictionary.
        
        Returns:
            dict: Current collection options configuration.
        """
        return {
            'collection_options': self.get_selected_options()
        }
    
    def create_content(self):
        """
        Create the collection options content using BaseConfigWidget pattern.
         """
        # Apply clean background styling to the main widget with visible outer boundary
        self.setStyleSheet("""
            CollectionOptions {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 8px;
                color: #ffffff;
                padding: 5px;
            }
        """)
        
        # Modern button styling - consistent with dialogs
        button_style = """
            QPushButton {
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 500;
                min-width: 80px;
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
        """
        
        # Add select/deselect all buttons at the top
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        
        self.select_all_button = QPushButton("✓ Select All")
        self.select_all_button.setStyleSheet(button_style)
        self.select_all_button.setToolTip("Select all collection options")
        self.select_all_button.clicked.connect(self.select_all)
        button_layout.addWidget(self.select_all_button)
        
        self.deselect_all_button = QPushButton("✗ Deselect All")
        self.deselect_all_button.setStyleSheet(button_style)
        self.deselect_all_button.setToolTip("Deselect all collection options")
        self.deselect_all_button.clicked.connect(self.deselect_all)
        button_layout.addWidget(self.deselect_all_button)
        
        # Add category selection buttons
        self.select_recommended_button = QPushButton("⭐ Recommended")
        self.select_recommended_button.setStyleSheet(button_style)
        self.select_recommended_button.setToolTip("Select commonly used collection options")
        self.select_recommended_button.clicked.connect(self.select_recommended)
        button_layout.addWidget(self.select_recommended_button)
        
        self.select_security_button = QPushButton("🔒 Security Focus")
        self.select_security_button.setStyleSheet(button_style)
        self.select_security_button.setToolTip("Select options for security investigations")
        self.select_security_button.clicked.connect(self.select_security_focus)
        button_layout.addWidget(self.select_security_button)
        
        self.select_performance_button = QPushButton("⚡ Performance Focus")
        self.select_performance_button.setStyleSheet(button_style)
        self.select_performance_button.setToolTip("Select options for performance analysis")
        self.select_performance_button.clicked.connect(self.select_performance_focus)
        button_layout.addWidget(self.select_performance_button)
        
        button_layout.addStretch()
        self.main_layout.addLayout(button_layout)
        
        # Clean scroll area styling
        scroll_area_style = """
            QScrollArea {
                background: transparent;
                border: none;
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
        """
        
        # Create a scroll area for the options
        scroll_area = QScrollArea()
        scroll_area.setStyleSheet(scroll_area_style)
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        
        # Create a container widget for the scroll area with outer boundary
        container = QWidget()
        container.setStyleSheet("""
            QWidget {
                background: rgba(255, 255, 255, 0.03);
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 6px;
                margin: 5px;
            }
        """)
        scroll_area.setWidget(container)
        
        # Layout for the options container
        options_layout = QVBoxLayout(container)
        options_layout.setContentsMargins(10, 10, 10, 10)
        options_layout.setSpacing(15)
        
        # Create option groups
        self.create_user_options(options_layout)
        self.create_network_options(options_layout)
        self.create_system_options(options_layout)
        self.create_process_options(options_layout)
        self.create_filesystem_options(options_layout)
        
        # Add a spacer at the bottom
        options_layout.addStretch()
        
        # Add the scroll area to the main layout
        self.main_layout.addWidget(scroll_area, 1)  # Give it stretch factor
    
    def create_user_options(self, parent_layout):
        """
        Create user data collection options.
        
        Args:
            parent_layout: Parent layout to add the options to.
        """
        group_box, layout = self.create_group_box("User Data")
        
        self.checkboxes['users'] = self.create_checkbox("Users", "Collect information about system users")
        layout.addWidget(self.checkboxes['users'])
        
        self.checkboxes['logins'] = self.create_checkbox("Login History", "Collect login history information")
        layout.addWidget(self.checkboxes['logins'])
        
        self.checkboxes['jobs'] = self.create_checkbox("Scheduled Jobs", "Collect information about scheduled jobs")
        layout.addWidget(self.checkboxes['jobs'])
        
        self.checkboxes['firefox_artifacts'] = self.create_checkbox("Browser Artifacts", "Collect comprehensive Firefox browser data including history, downloads, extensions, permissions, and search history")
        layout.addWidget(self.checkboxes['firefox_artifacts'])
        
        parent_layout.addWidget(group_box)
    
    def create_network_options(self, parent_layout):
        """
        Create network data collection options.
        
        Args:
            parent_layout: Parent layout to add the options to.
        """
        group_box, layout = self.create_group_box("Network")
        
        self.checkboxes['network_shares'] = self.create_checkbox("Network Shares", "Collect information about network shares")
        layout.addWidget(self.checkboxes['network_shares'])
        
        self.checkboxes['network_ports'] = self.create_checkbox("Network Ports", "Collect information about open network ports")
        layout.addWidget(self.checkboxes['network_ports'])
        
        self.checkboxes['established_connections'] = self.create_checkbox("Network Connections", "Collect information about established network connections")
        layout.addWidget(self.checkboxes['established_connections'])
        
        self.checkboxes['network_caches'] = self.create_checkbox("Network Caches", "Collect information about network caches")
        layout.addWidget(self.checkboxes['network_caches'])
        
        parent_layout.addWidget(group_box)
    
    def create_system_options(self, parent_layout):
        """
        Create system configuration collection options.
        
        Args:
            parent_layout: Parent layout to add the options to.
        """
        group_box, layout = self.create_group_box("System Configuration")
        
        self.checkboxes['os_settings'] = self.create_checkbox("OS Settings", "Collect operating system settings")
        layout.addWidget(self.checkboxes['os_settings'])
        
        self.checkboxes['services'] = self.create_checkbox("Services", "Collect information about system services")
        layout.addWidget(self.checkboxes['services'])
        
        self.checkboxes['installed_software'] = self.create_checkbox("Installed Software", "Collect information about installed software")
        layout.addWidget(self.checkboxes['installed_software'])
        
        self.checkboxes['applied_patches'] = self.create_checkbox("Applied Patches", "Collect information about applied system patches")
        layout.addWidget(self.checkboxes['applied_patches'])
        
        self.checkboxes['os_release'] = self.create_checkbox("OS Release", "Collect OS release information")
        layout.addWidget(self.checkboxes['os_release'])
        
        parent_layout.addWidget(group_box)
    
    def create_process_options(self, parent_layout):
        """
        Create process data collection options.
        
        Args:
            parent_layout: Parent layout to add the options to.
        """
        group_box, layout = self.create_group_box("Process Data")
        
        self.checkboxes['processes'] = self.create_checkbox("Processes", "Collect information about running processes")
        layout.addWidget(self.checkboxes['processes'])
        
        self.checkboxes['process_hunting'] = self.create_checkbox("Process Hunting", "Collect metadata and hashes of executable files for running processes")
        layout.addWidget(self.checkboxes['process_hunting'])
        
        self.checkboxes['triggered_tasks'] = self.create_checkbox("Triggered Tasks", "Collect information about triggered tasks")
        layout.addWidget(self.checkboxes['triggered_tasks'])
        
        parent_layout.addWidget(group_box)
    
    def create_filesystem_options(self, parent_layout):
        """
        Create filesystem data collection options.
        
        Args:
            parent_layout: Parent layout to add the options to.
        """
        group_box, layout = self.create_group_box("File System")
        
        
        self.checkboxes['login_logs'] = self.create_checkbox("Logins", "Collect login logs from filesystem")
        layout.addWidget(self.checkboxes['login_logs'])

        self.checkboxes['audit_logs'] = self.create_checkbox("Audit Logs", "Collect system audit logs")
        layout.addWidget(self.checkboxes['audit_logs'])

        self.checkboxes['file_system'] = self.create_checkbox("File System Scan", "Collect information about the file system")
        layout.addWidget(self.checkboxes['file_system'])

        self.checkboxes['data_accessed'] = self.create_checkbox("Interesting Files Metadata", "Comprehensive collection of user-oriented paths with detailed metadata (7 categories: home directories, removable media, user software, temp/shared locations, development tools, system config, and logs). Collects files modified within 60 days with full forensic metadata including MAC times, permissions, ownership, and extended attributes.")
        layout.addWidget(self.checkboxes['data_accessed'])
        
        
        parent_layout.addWidget(group_box)
    
    def select_all(self):
        """
        Select all collection options.
        """
        for checkbox in self.checkboxes.values():
            checkbox.setChecked(True)
    
    def deselect_all(self):
        """
        Deselect all collection options.
        """
        for checkbox in self.checkboxes.values():
            checkbox.setChecked(False)
    
    def select_recommended(self):
        """
        Select commonly recommended collection options for typical investigations.
        """
        # First deselect all
        self.deselect_all()
        
        # Select recommended options based on common investigation needs
        recommended_options = [
            'users',           # User information is always useful
            'logins',          # Login history for timeline analysis
            'login_logs',      # Login logs from filesystem
            'processes',       # Running processes
            'network_connections',  # Network activity
            'system_info',     # Basic system information
            'installed_packages',   # Software inventory
            'services',        # System services
            'file_system',     # File system overview
            'audit_logs'       # System audit logs
        ]
        
        # Check and select recommended options if they exist
        for option in recommended_options:
            if option in self.checkboxes:
                self.checkboxes[option].setChecked(True)
    
    def select_security_focus(self):
        """
        Select collection options focused on security investigations.
        """
        # First deselect all
        self.deselect_all()
        
        # Select security-focused options
        security_options = [
            'users',           # User accounts and permissions
            'logins',          # Login attempts and history
            'login_logs',      # Login logs from filesystem
            'network_connections',  # Network activity
            'services',        # Running services
            'processes',       # Running processes
            'audit_logs',      # Security audit logs
            'file_system_hash', # File integrity
            'applied_patches', # Security patches
            'firefox_artifacts'  # Firefox browser artifacts
        ]
        
        # Check and select security options if they exist
        for option in security_options:
            if option in self.checkboxes:
                self.checkboxes[option].setChecked(True)
    
    def select_performance_focus(self):
        """
        Select collection options focused on performance analysis.
        """
        # First deselect all
        self.deselect_all()
        
        # Select performance-focused options
        performance_options = [
            'system_info',     # System specifications
            'processes',       # Running processes and resource usage
            'services',        # System services
            'network_connections',  # Network performance
            'jobs',           # Scheduled tasks affecting performance
            'installed_packages',   # Software that might impact performance
            'file_system',    # File system status
            'audit_logs'      # System performance logs
        ]
        
        # Check and select performance options if they exist
        for option in performance_options:
            if option in self.checkboxes:
                self.checkboxes[option].setChecked(True)
    
    def get_selected_options(self):
        """
        Get a dictionary of selected collection options.
        
        Returns:
            dict: Dictionary of selected options.
        """
        options = {}
        
        # Get all options from the checkboxes dictionary
        for key, checkbox in self.checkboxes.items():
            options[key] = checkbox.isChecked()
        
        return options