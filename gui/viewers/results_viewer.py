from PyQt5.QtWidgets import (
    QWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QSplitter, QLabel, QFileDialog, QDesktopWidget,
    QFrame, QApplication
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QClipboard
import json
import os
import gzip
from ..resources.icons import (
    COPY, USER, LOGIN, TASK, SERVICE, PROCESS, NETWORK, SHARE, PORT, 
    CONNECTION, FOLDER, AUDIT, SYSTEM, BROWSER, FIREFOX, FILE
)


class ResultsViewer(QWidget):
    """
    Widget for viewing and navigating collection results.
    """
    
    def __init__(self, parent=None):
        """
        Initialize the results viewer.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
        self.current_data = None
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
        layout.setSpacing(12)
        
        # Create top section with buttons and status
        top_layout = QHBoxLayout()
        top_layout.setSpacing(15)
        
        # Create buttons for loading and exporting results
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        
        self.load_button = QPushButton("Load Collection")
        self.load_button.clicked.connect(lambda: self.load_results())
        self.load_button.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4a90e2, stop:1 #357abd);
                color: white;
                border: 1px solid #2c5aa0;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 500;
                min-width: 120px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #5ba0f2, stop:1 #4a90e2);
                border: 1px solid #357abd;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #357abd, stop:1 #2c5aa0);
            }
        """)
        button_layout.addWidget(self.load_button)
        
        self.export_button = QPushButton("Export Selected")
        self.export_button.clicked.connect(self.export_selected)
        self.export_button.setEnabled(False)
        self.export_button.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #28a745, stop:1 #1e7e34);
                color: white;
                border: 1px solid #155724;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 500;
                min-width: 120px;
            }
            QPushButton:hover:enabled {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #34ce57, stop:1 #28a745);
                border: 1px solid #1e7e34;
            }
            QPushButton:pressed:enabled {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1e7e34, stop:1 #155724);
            }
            QPushButton:disabled {
                background: rgba(255, 255, 255, 0.1);
                color: rgba(255, 255, 255, 0.5);
                border: 1px solid rgba(255, 255, 255, 0.2);
            }
        """)
        button_layout.addWidget(self.export_button)
        
        top_layout.addLayout(button_layout)
        
        # Add status label to the top section
        self.status_label = QLabel("📄 No results loaded")
        self.status_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.status_label.setStyleSheet("""
            QLabel {
                color: #ffffff;
                font-size: 13px;
                font-weight: 500;
                padding: 4px 8px;
                background: transparent;
            }
        """)
        top_layout.addWidget(self.status_label, 1)  # Give it stretch factor for alignment
        
        layout.addLayout(top_layout)
        
        # Add file path labels below buttons
        path_layout = QHBoxLayout()
        path_layout.setSpacing(15)
        
        self.export_path_label = QLabel("📤 Exported to: ")
        self.export_path_label.setVisible(False)
        self.export_path_label.setStyleSheet("""
            QLabel {
                color: #28a745;
                font-size: 12px;
                font-weight: 400;
                padding: 2px 4px;
                background: transparent;
            }
        """)
        path_layout.addWidget(self.export_path_label)
        
        self.load_path_label = QLabel("📂 Loaded from: ")
        self.load_path_label.setVisible(False)
        self.load_path_label.setStyleSheet("""
            QLabel {
                color: #4a90e2;
                font-size: 12px;
                font-weight: 400;
                padding: 2px 4px;
                background: transparent;
            }
        """)
        path_layout.addWidget(self.load_path_label)
        
        layout.addLayout(path_layout)
        
        # Create splitter for tree and content views
        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background: rgba(255, 255, 255, 0.2);
                width: 2px;
            }
            QSplitter::handle:hover {
                background: rgba(255, 255, 255, 0.4);
            }
        """)
        
        # Create tree widget for navigating results
        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabels(["Results Navigation"])
        self.tree_widget.itemClicked.connect(self.on_item_clicked)
        self.tree_widget.itemExpanded.connect(self.on_item_expanded)
        self.tree_widget.itemCollapsed.connect(self.on_item_collapsed)
        # Disable native Qt tree decorations - we'll use custom arrows
        self.tree_widget.setRootIsDecorated(False)
        self.tree_widget.setItemsExpandable(True)
        self.tree_widget.setIndentation(20)
        # Ensure proper selection behavior
        from PyQt5.QtWidgets import QAbstractItemView
        self.tree_widget.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tree_widget.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tree_widget.setStyleSheet("""
            QTreeWidget {
                background: rgba(255, 255, 255, 0.05);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 6px;
                font-size: 13px;
                selection-background-color: rgba(74, 144, 226, 0.3);
                outline: none;
            }
            QTreeWidget::item {
                padding: 6px 8px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            }
            QTreeWidget::item:hover {
                background: rgba(255, 255, 255, 0.1);
            }
            QTreeWidget::item:selected {
                background: rgba(74, 144, 226, 0.3);
                color: #ffffff;
            }
            QTreeWidget::branch {
                border-image: none;
                image: none;
                background: transparent;
                width: 0px;
                height: 0px;
                margin: 0px;
                padding: 0px;
            }
            QTreeWidget::branch:has-siblings:!adjoins-item {
                border-image: none;
                image: none;
                background: transparent;
            }
            QTreeWidget::branch:has-siblings:adjoins-item {
                border-image: none;
                image: none;
                background: transparent;
            }
            QTreeWidget::branch:!has-children:!has-siblings:adjoins-item {
                border-image: none;
                image: none;
                background: transparent;
            }
            QTreeWidget::branch:closed:has-children:has-siblings {
                border-image: none;
                image: none;
                background: transparent;
            }
            QTreeWidget::branch:has-children:!has-siblings:closed {
                border-image: none;
                image: none;
                background: transparent;
            }
            QTreeWidget::branch:open:has-children:has-siblings {
                border-image: none;
                image: none;
                background: transparent;
            }
            QTreeWidget::branch:open:has-children:!has-siblings {
                border-image: none;
                image: none;
                background: transparent;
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
            QHeaderView::section {
                background: rgba(0, 0, 0, 0.2);
                color: #ffffff;
                padding: 8px 12px;
                border: none;
                border-bottom: 2px solid rgba(74, 144, 226, 0.5);
                font-size: 14px;
                font-weight: 600;
            }
        """)
        splitter.addWidget(self.tree_widget)
        
        # Create content view wrapper with copy button
        content_wrapper = self.create_content_wrapper()
        splitter.addWidget(content_wrapper)
        
        # Set initial splitter sizes
        splitter.setSizes([250, 450])
        
        # Set minimum height for the splitter to increase results window length
        splitter.setMinimumHeight(500)  # Increased from default
        
        layout.addWidget(splitter, 1)  # Give it stretch factor
    
    def create_content_wrapper(self):
        """
        Create a wrapper widget for the content view with copy button.
        
        Returns:
            QWidget: Wrapper widget containing content view and copy button.
        """
        wrapper = QWidget()
        wrapper_layout = QVBoxLayout(wrapper)
        wrapper_layout.setContentsMargins(0, 0, 0, 0)
        wrapper_layout.setSpacing(0)
        
        # Create header with copy button
        header_frame = QFrame()
        header_frame.setFixedHeight(35)
        header_frame.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.03);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
        """)
        
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(12, 5, 8, 5)
        
        # Add title label
        title_label = QLabel("Content Preview")
        title_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 255, 255, 0.8);
                font-size: 12px;
                font-weight: 500;
                background: transparent;
                border: none;
            }
        """)
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        # Add copy button
        self.copy_button = QPushButton(f"{COPY} Copy")
        self.copy_button.setMinimumSize(95, 26)
        self.copy_button.setMaximumHeight(26)
        self.copy_button.clicked.connect(self.copy_content)
        self.copy_button.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.1);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 4px;
                font-size: 14px;
                padding: 3px 8px;
            }
            QPushButton:hover {
                background: rgba(74, 144, 226, 0.3);
                border: 2px solid rgba(74, 144, 226, 0.8);
            }
            QPushButton:pressed {
                background: rgba(74, 144, 226, 0.5);
            }
            QPushButton:disabled {
                background: rgba(255, 255, 255, 0.05);
                color: rgba(255, 255, 255, 0.3);
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
        """)
        header_layout.addWidget(self.copy_button)
        
        wrapper_layout.addWidget(header_frame)
        
        # Create text edit for displaying content
        self.content_view = QTextEdit()
        self.content_view.setReadOnly(True)
        self.content_view.setPlaceholderText("📋 Select an item from the navigation tree to view its content...")
        self.content_view.setStyleSheet("""
            QTextEdit {
                background: rgba(255, 255, 255, 0.05);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-top: none;
                border-bottom-left-radius: 6px;
                border-bottom-right-radius: 6px;
                font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
                font-size: 12px;
                line-height: 1.4;
                padding: 12px;
            }
            QTextEdit:focus {
                border: 1px solid rgba(74, 144, 226, 0.5);
                border-top: none;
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
        
        wrapper_layout.addWidget(self.content_view)
        
        # Initially disable copy button
        self.copy_button.setEnabled(False)
        
        return wrapper
    
    def copy_content(self):
        """
        Copy the current content to clipboard.
        """
        if not self.content_view.toPlainText().strip():
            return
        
        clipboard = QApplication.clipboard()
        clipboard.setText(self.content_view.toPlainText())
        
        # Provide visual feedback
        original_text = self.copy_button.text()
        self.copy_button.setText(f"{COPY} Copied!")
        self.copy_button.setStyleSheet("""
            QPushButton {
                background: rgba(40, 167, 69, 0.3);
                color: #ffffff;
                border: 1px solid rgba(40, 167, 69, 0.5);
                border-radius: 4px;
                font-size: 14px;
                padding: 3px 8px;
            }
            QPushButton:hover {
                background: rgba(40, 167, 69, 0.5);
                border: 2px solid rgba(40, 167, 69, 0.8);
            }
        """)
        
        # Reset button after 1 second
        from PyQt5.QtCore import QTimer
        QTimer.singleShot(1000, lambda: self.reset_copy_button(original_text))
    
    def reset_copy_button(self, original_text):
        """
        Reset copy button to original state.
        
        Args:
            original_text: Original button text to restore.
        """
        self.copy_button.setText(original_text)
        self.copy_button.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.1);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 4px;
                font-size: 12px;
                padding: 3px 8px;
            }
            QPushButton:hover {
                background: rgba(74, 144, 226, 0.3);
                border: 2px solid rgba(74, 144, 226, 0.8);
            }
            QPushButton:pressed {
                background: rgba(74, 144, 226, 0.5);
            }
            QPushButton:disabled {
                background: rgba(255, 255, 255, 0.05);
                color: rgba(255, 255, 255, 0.3);
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
        """)
    
    def load_results(self, file_path=None):
        """
        Load results from a collection directory or individual JSON file.
        
        Args:
            file_path: Path to the collection directory or JSON file. If None, a file dialog will be shown.
        """
        # Handle boolean values being passed as file_path (from Qt signals)
        if isinstance(file_path, bool):
            file_path = None
        
        # If no file path provided, show file dialog
        if file_path is None:
            # Get directory path from dialog for new collection format
            from PyQt5.QtWidgets import QFileDialog
            file_path = QFileDialog.getExistingDirectory(
                self, "Select Collection Directory", ""
            )
            
            # Check if we have a valid directory path
            if not file_path:
                # User canceled or invalid selection
                return
        
        # Ensure file_path is valid before proceeding
        if not file_path or not isinstance(file_path, str):
            error_msg = f"❌ Invalid path: {file_path}"
            self.content_view.setText(error_msg)
            self.status_label.setText("❌ Error loading collection")
            return
        
        try:
            # Update status
            self.status_label.setText("🔄 Loading collection...")
            
            # Validate path exists
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"Path not found: {file_path}")
            
            # Check if it's a directory (new collection format) or file (legacy format)
            if os.path.isdir(file_path):
                # New directory-based collection format
                self.current_data = self._load_collection_directory(file_path)
                collection_name = os.path.basename(file_path)
                self.status_label.setText(f"Collection loaded successfully: {collection_name}")
            else:
                # Legacy single JSON file format (for backward compatibility)
                if not (file_path.endswith('.json') or file_path.endswith('.json.gz')):
                    error_msg = f"⚠️ Unsupported file type. Only collection directories or JSON files are supported.\nFile: {os.path.basename(file_path)}"
                    self.content_view.setText(error_msg)
                    self.status_label.setText("⚠️ Unsupported file type")
                    return
                
                # Check file size and warn for very large files
                file_size = os.path.getsize(file_path)
                file_size_mb = file_size / (1024 * 1024)
                
                if file_size_mb > 100:  # Warn for files larger than 100MB
                    self.status_label.setText(f"🔄 Loading large file ({file_size_mb:.1f}MB) - this may take a moment...")
                
                # Open and load the file (handle both .json and .json.gz)
                if file_path.endswith('.gz'):
                    with gzip.open(file_path, 'rt', encoding='utf-8') as f:
                        self.current_data = json.load(f)
                else:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        self.current_data = json.load(f)
                
                self.status_label.setText(f"Results loaded successfully: {os.path.basename(file_path)}")
            
            # Validate loaded data structure
            if not isinstance(self.current_data, dict):
                raise ValueError("Invalid data structure - expected root object")
            
            self.populate_tree()
            self.export_button.setEnabled(True)
            
            # Show the load path
            self.load_path_label.setText(f"📂 Loaded from: {file_path}")
            self.load_path_label.setVisible(True)
        
        except MemoryError:
            error_msg = "❌ Collection too large to load - insufficient memory"
            self.content_view.setText(error_msg)
            self.status_label.setText("❌ Memory error - collection too large")
        except json.JSONDecodeError as e:
            error_msg = f"❌ Invalid JSON format: {str(e)}"
            self.content_view.setText(error_msg)
            self.status_label.setText("❌ Invalid JSON data")
        except FileNotFoundError as e:
            error_msg = f"❌ Path not found: {str(e)}"
            self.content_view.setText(error_msg)
            self.status_label.setText("❌ Path not found")
        except PermissionError as e:
            error_msg = f"❌ Permission denied: {str(e)}"
            self.content_view.setText(error_msg)
            self.status_label.setText("❌ Permission denied")
        except Exception as e:
            error_msg = f"❌ Error loading collection: {str(e)}"
            self.content_view.setText(error_msg)
            self.status_label.setText("❌ Failed to load collection")
    
    def _load_collection_directory(self, collection_dir):
        """
        Load collection data from a directory containing individual JSON files.
        
        Args:
            collection_dir: Path to the collection directory
            
        Returns:
            dict: Combined collection data in the expected format
        """
        collection_data = {
            "metadata": {},
            "data": {}
        }
        
        # Load collection summary if available
        summary_path = os.path.join(collection_dir, "collection_summary.json")
        if os.path.exists(summary_path):
            with open(summary_path, 'r', encoding='utf-8') as f:
                summary = json.load(f)
                # Extract metadata from summary
                if "metadata" in summary:
                    collection_data["metadata"] = summary["metadata"]
        
        # Load all JSON files in the directory
        for filename in os.listdir(collection_dir):
            if filename.endswith('.json') and filename != 'collection_summary.json':
                file_path = os.path.join(collection_dir, filename)
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        file_data = json.load(f)
                    
                    # Determine the category from filename
                    # Remove .json extension and use as category name
                    category = filename[:-5]  # Remove '.json'
                    
                    # Handle special naming patterns
                    if '_' in category:
                        # Split on underscore and use first part as main category
                        parts = category.split('_')
                        main_category = parts[0]
                        sub_category = '_'.join(parts[1:])
                        
                        # Initialize main category if not exists
                        if main_category not in collection_data["data"]:
                            collection_data["data"][main_category] = {}
                        
                        # Add as subcategory
                        collection_data["data"][main_category][sub_category] = file_data
                    else:
                        # Direct category
                        collection_data["data"][category] = file_data
                        
                except (json.JSONDecodeError, IOError) as e:
                    # Log error but continue loading other files
                    print(f"Warning: Failed to load {filename}: {e}")
                    continue
        
        return collection_data
    
    def populate_tree(self):
        """
        Populate the tree widget with data from the loaded file.
        """
        self.tree_widget.clear()
        
        if not self.current_data:
            return
        
        # Add metadata section
        if "metadata" in self.current_data:
            metadata_item = QTreeWidgetItem(["▶ 📋 Metadata"])
            self.tree_widget.addTopLevelItem(metadata_item)
            
            for key, value in self.current_data["metadata"].items():
                item = QTreeWidgetItem([f"🔧 {key}"])
                metadata_item.addChild(item)
        
        # Add data sections
        if "data" in self.current_data:
            data_item = QTreeWidgetItem(["▶ 📊 Data"])
            self.tree_widget.addTopLevelItem(data_item)
            
            # Define category icons using centralized icons
            category_icons = {
                'users': USER,
                'logins': LOGIN,
                'jobs': TASK,
                'services': SERVICE,
                'processes': PROCESS,
                'network': NETWORK,
                'network_shares': NETWORK,
                'network_ports': NETWORK,
                'established_connections': NETWORK,
                'network_caches': NETWORK,
                'file_system': FOLDER,
                'audit_logs': AUDIT,
                'system': SYSTEM,
                'os_settings': SYSTEM,
                'installed_software': SYSTEM,
                'applied_patches': SYSTEM,
                'browser': BROWSER 
            }
            
            # Define browser subsection icons using centralized icons
            browser_icons = {
                'firefox': FIREFOX  # Updated Firefox icon
            }
            
            # Define custom order to place applied_patches after installed_software
            category_order = [
                'users', 'logins', 'jobs', 'services', 'processes',
                'network', 'network_shares', 'network_ports', 'established_connections', 'network_caches',
                'file_system', 'audit_logs', 'system', 'os_settings', 'installed_software', 'applied_patches',
                'browser'
            ]
            
            # Get categories from data and sort them according to our custom order
            available_categories = list(self.current_data["data"].keys())
            ordered_categories = [cat for cat in category_order if cat in available_categories]
            # Add any categories not in our predefined order at the end
            remaining_categories = [cat for cat in available_categories if cat not in category_order]
            ordered_categories.extend(remaining_categories)
            
            for category in ordered_categories:
                content = self.current_data["data"][category]
                # Get appropriate icon for category
                icon = category_icons.get(category, FILE)
                
                # Check if this category has children
                has_children = isinstance(content, dict) and len(content) > 0
                arrow = "▶ " if has_children else ""
                
                # Special handling for category display names
                if category == 'established_connections':
                    display_name = 'Network Connections'
                else:
                    display_name = category.replace('_', ' ').title()
                
                category_item = QTreeWidgetItem([f"{arrow}{icon} {display_name}"])
                data_item.addChild(category_item)
                
                if isinstance(content, dict):
                    for key in content.keys():
                        # Special handling for browser subsections
                        if category == 'browser' and key in browser_icons:
                            browser_icon = browser_icons[key]
                            # Check if browser subsection has children
                            browser_has_children = isinstance(content[key], dict) and len(content[key]) > 0
                            browser_arrow = "▶ " if browser_has_children else ""
                            item = QTreeWidgetItem([f"{browser_arrow}{browser_icon} {key.title()}"])
                            category_item.addChild(item)
                            
                            # Add children of browser subsection
                            if isinstance(content[key], dict):
                                for subkey in content[key].keys():
                                    subitem = QTreeWidgetItem([f"📄 {subkey}"])
                                    item.addChild(subitem)
                        # Special handling for network connections (established_connections)
                        elif category == 'established_connections':
                            # Check if this is a network connections sub-section
                            if isinstance(content[key], dict) and len(content[key]) > 0:
                                # This is a sub-section like networkConnections, detailedConnections, etc.
                                subsection_arrow = "▶ "
                                item = QTreeWidgetItem([f"{subsection_arrow}🌐 {key}"])
                                category_item.addChild(item)
                                
                                # Add children of network sub-section if they exist
                                for subkey in content[key].keys():
                                    if subkey not in ['timestamp', 'extractor', 'commands_used', 'error']:
                                        subitem = QTreeWidgetItem([f"📄 {subkey}"])
                                        item.addChild(subitem)
                            else:
                                # This is a simple key-value pair
                                item = QTreeWidgetItem([f"📄 {key}"])
                                category_item.addChild(item)
                        else:
                            item = QTreeWidgetItem([f"📄 {key}"])
                            category_item.addChild(item)
        
        # Expand top-level items and update arrows
        for i in range(self.tree_widget.topLevelItemCount()):
            item = self.tree_widget.topLevelItem(i)
            item.setExpanded(True)
            self.update_item_arrow(item, True)
    
    def on_item_clicked(self, item, column):
        """
        Handle tree item click event.
        
        Args:
            item: Clicked tree item.
            column: Clicked column index.
        """
        if not self.current_data:
            return
        
        # Always show content for clicked item, regardless of whether it has children
        # The expand/collapse functionality is handled by itemExpanded/itemCollapsed signals
        
        # Get the path to the clicked item
        path = self.get_item_path(item)
        
        # Navigate to the data using the path
        if path:
            data = self.navigate_to_data(path)
            
            # Display the data with memory-safe handling
            if data is not None:
                try:
                    if isinstance(data, dict) or isinstance(data, list):
                        # Check data size before converting to string
                        data_str = json.dumps(data, indent=4)
                        
                        # Limit display size to prevent memory issues (max 1MB of text)
                        max_display_size = 1024 * 1024  # 1MB
                        if len(data_str) > max_display_size:
                            truncated_str = data_str[:max_display_size]
                            # Find last complete line to avoid cutting off mid-line
                            last_newline = truncated_str.rfind('\n')
                            if last_newline > 0:
                                truncated_str = truncated_str[:last_newline]
                            
                            truncated_str += "\n\n[Content truncated - data too large to display safely]\n"
                            truncated_str += f"[Original size: {len(data_str):,} characters]\n"
                            truncated_str += "[Use Export Selected to save complete data]"
                            self.content_view.setText(truncated_str)
                        else:
                            self.content_view.setText(data_str)
                        
                        # Enable copy button when content is displayed
                        self.copy_button.setEnabled(True)
                    else:
                        data_str = str(data)
                        # Apply same size limit for non-JSON data
                        max_display_size = 1024 * 1024  # 1MB
                        if len(data_str) > max_display_size:
                            truncated_str = data_str[:max_display_size]
                            truncated_str += "\n\n[Content truncated - data too large to display safely]"
                            self.content_view.setText(truncated_str)
                        else:
                            self.content_view.setText(data_str)
                        
                        # Enable copy button when content is displayed
                        self.copy_button.setEnabled(True)
                except MemoryError:
                    self.content_view.setText("❌ Content too large to display - use Export Selected to save data")
                    self.copy_button.setEnabled(False)
                except Exception as e:
                    self.content_view.setText(f"❌ Error displaying content: {str(e)}")
                    self.copy_button.setEnabled(False)
            else:
                self.content_view.setText("")
                self.copy_button.setEnabled(False)
        else:
            self.content_view.setText("")
            self.copy_button.setEnabled(False)
    
    def on_item_expanded(self, item):
        """
        Handle tree item expansion event.
        
        Args:
            item: Expanded tree item.
        """
        self.update_item_arrow(item, True)
    
    def on_item_collapsed(self, item):
        """
        Handle tree item collapse event.
        
        Args:
            item: Collapsed tree item.
        """
        self.update_item_arrow(item, False)
    
    def update_item_arrow(self, item, expanded):
        """
        Update the arrow indicator for a tree item.
        
        Args:
            item: Tree item to update.
            expanded: Whether the item is expanded.
        """
        if item.childCount() > 0:
            text = item.text(0)
            # Remove existing arrows
            if text.startswith("▶ "):
                text = text[2:]
            elif text.startswith("▼ "):
                text = text[2:]
            
            # Add appropriate arrow
            arrow = "▼ " if expanded else "▶ "
            item.setText(0, arrow + text)
    
    def get_item_path(self, item):
        """
        Get the path to a tree item.
        
        Args:
            item: Tree item.
            
        Returns:
            list: Path to the item.
        """
        path = []
        while item is not None:
            path.insert(0, item.text(0))
            item = item.parent()
        return path
    
    def navigate_to_data(self, path):
        """
        Navigate to data using a path.
        
        Args:
            path: Path to the data.
            
        Returns:
            object: Data at the path or None if not found.
        """
        if not path or not self.current_data:
            return None
        
        # Start with the root data
        data = self.current_data
        
        # Navigate through the path
        for i, key in enumerate(path):
            # Remove arrow and icon prefixes from keys for navigation
            clean_key = key
            
            # Remove arrow prefixes first
            if clean_key.startswith("▶ "):
                clean_key = clean_key[2:]
            elif clean_key.startswith("▼ "):
                clean_key = clean_key[2:]
            
            # Remove emoji icons by finding the first space after an emoji
            if " " in clean_key:
                # Split on first space to remove emoji prefix
                parts = clean_key.split(" ", 1)
                if len(parts) > 1:
                    clean_key = parts[1]
            
            # Convert title case back to original format for data navigation
            if clean_key == "Metadata" and "metadata" in data:
                data = data["metadata"]
            elif clean_key == "Data" and "data" in data:
                data = data["data"]
            elif clean_key in data:
                data = data[clean_key]
            else:
                # Try to find the key by converting back from title case
                original_key = clean_key.lower().replace(" ", "_")
                if original_key in data:
                    data = data[original_key]
                # Special handling for Network Connections category
                elif clean_key == "Network Connections" and "established_connections" in data:
                    data = data["established_connections"]
                # Special handling for browser subsections
                elif clean_key.lower() == "firefox" and "firefox" in data:
                    data = data["firefox"]
                elif clean_key.lower() == "browser" and "browser" in data:
                    data = data["browser"]
                # Special handling for network connections sub-sections
                elif clean_key in ["networkConnections", "detailedConnections", "connectionTracking", 
                                 "routingTable", "arpCache", "dnsCache", "networkInterfaces", 
                                 "networkStats", "firewallRules"] and isinstance(data, dict):
                    # Look for the key in the current data level
                    if clean_key in data:
                        data = data[clean_key]
                    else:
                        # If we can't find the exact key, return what we have so far
                        return data
                # Try exact match with original casing
                elif isinstance(data, dict):
                    # Look for exact matches in the data keys
                    for data_key in data.keys():
                        if data_key.lower() == clean_key.lower():
                            data = data[data_key]
                            break
                        elif data_key.replace('_', ' ').lower() == clean_key.lower():
                            data = data[data_key]
                            break
                    else:
                        # If we can't navigate further, return what we have so far
                        return data
                else:
                    # If we can't navigate further, return what we have so far
                    return data
        
        return data
    
    def export_selected(self):
        """
        Export selected data to a file.
        """
        if not self.current_data:
            return
        
        # Get the selected item
        selected_items = self.tree_widget.selectedItems()
        if not selected_items:
            self.status_label.setText("⚠️ No item selected for export")
            return
        
        # Get the path to the selected item
        path = self.get_item_path(selected_items[0])
        
        # Navigate to the data
        data = self.navigate_to_data(path)
        if data is None:
            self.status_label.setText("⚠️ No data to export")
            return
        
        # Get file path for export
        file_path_tuple = QFileDialog.getSaveFileName(
            self, "Export Data", "", "JSON Files (*.json)"
        )
        
        # Check if we have a valid file path from the tuple
        # QFileDialog.getSaveFileName returns (file_path, filter)
        if not file_path_tuple or not file_path_tuple[0]:
            # User canceled or invalid selection
            return
            
        # Extract the file path from the tuple
        file_path = file_path_tuple[0]
        
        # Handle boolean values being passed as file_path
        if isinstance(file_path, bool):
            self.status_label.setText("❌ Error exporting file")
            return
        
        # Ensure file_path is valid before proceeding
        if not file_path or not isinstance(file_path, str):
            self.status_label.setText("❌ Error exporting file")
            return
        
        try:
            # Export based on file extension
            if file_path.endswith(".json"):
                with open(file_path, 'w') as f:
                    json.dump(data, f, indent=4)
            else:
                with open(file_path, 'w') as f:
                    if isinstance(data, dict) or isinstance(data, list):
                        f.write(json.dumps(data, indent=4))
                    else:
                        f.write(str(data))
            
            self.status_label.setText("✅ Export completed successfully")
            
            # Show the export path
            self.export_path_label.setText(f"📤 Exported to: {file_path}")
            self.export_path_label.setVisible(True)
        
        except Exception as e:
            error_msg = f"❌ Export failed: {str(e)}"
            self.status_label.setText(error_msg)
    
    def load_data(self, data):
        """
        Load data directly into the viewer.
        
        Args:
            data: Data to load.
        """
        # Handle boolean values being passed as data
        if isinstance(data, bool):
            self.status_label.setText("Error loading data")
            return
            
        # Ensure data is valid before proceeding
        if data is None:
            self.status_label.setText("Error loading data")
            return
            
        self.current_data = data
        self.populate_tree()
        self.export_button.setEnabled(True)
        self.status_label.setText("Results loaded successfully")
        
    def center_dialog(self):
        """
        Center any active dialog on the screen.
        """
        # Note: This is a placeholder method that would normally center dialogs
        # However, QFileDialog in PyQt5 handles its own positioning
        # This method is kept for API consistency and future enhancements
        pass