"""Completion dialog for collection results."""

import os
import subprocess
import platform
from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtCore import pyqtSignal
from .base_dialog import BaseDialog


class CompletionDialog(BaseDialog):
    """Dialog for displaying collection completion results."""
    
    # Signals for button actions
    open_folder_requested = pyqtSignal(str)  # folder_path
    view_results_requested = pyqtSignal(str)  # results_file
    
    def __init__(self, parent=None, results_summary=None):
        self.results_summary = results_summary or {}
        self.output_path = self.results_summary.get('output_path', '')
        self.has_viewable_results = self._check_viewable_results()
        self.user_action_taken = False  # Track if user took an action
        
        # Determine dialog title and message
        title, message = self._build_completion_message()
        icon = QMessageBox.Information if self._is_success() else QMessageBox.Warning
        
        super().__init__(parent, title, message, icon)
        self._setup_buttons()
    
    def _is_success(self):
        """Check if all tasks completed successfully."""
        completed_count = self.results_summary.get('completed_tasks', 0)
        total_count = self.results_summary.get('total_tasks', 0)
        return completed_count == total_count and total_count > 0
    
    def _check_viewable_results(self):
        """Check if there are viewable collection results available."""
        # Check if output directory exists and contains collection files
        if self.output_path and os.path.exists(self.output_path):
            try:
                files_in_dir = os.listdir(self.output_path)
                
                # Check for collection_summary.json (indicates new directory format)
                if 'collection_summary.json' in files_in_dir:
                    return True
                
                # Check for any JSON files (fallback for any collection format)
                for file in files_in_dir:
                    if file.endswith('.json') or file.endswith('.json.gz'):
                        return True
                        
            except (OSError, PermissionError):
                pass
        
        return False
    
    def _build_completion_message(self):
        """Build the completion message based on results."""
        completed_count = self.results_summary.get('completed_tasks', 0)
        total_count = self.results_summary.get('total_tasks', 0)
        failed_count = total_count - completed_count
        
        if failed_count == 0:
            title = "Collection Complete"
            message = f"All {completed_count} collection task(s) completed successfully."
        else:
            title = "Collection Complete with Errors"
            message = f"{completed_count} of {total_count} task(s) completed successfully. {failed_count} task(s) failed."
        
        # Add output path information
        if self.output_path:
            message += f"\n\nResults saved to: {self.output_path}"
        
        return title, message
    
    def _setup_buttons(self):
        """Setup dialog buttons based on available actions."""
        # Add Open Folder button if output path exists
        if self.output_path:
            self.open_folder_btn = self.add_styled_button("Open Folder", QMessageBox.ActionRole, "primary")
        else:
            self.open_folder_btn = None
        
        # Add View Collection button if viewable results exist
        if self.has_viewable_results:
            self.view_results_btn = self.add_styled_button("View Collection", QMessageBox.ActionRole, "success")
        else:
            self.view_results_btn = None
        
        # Always add Close button
        self.close_btn = self.add_styled_button("Close", QMessageBox.RejectRole, "default")
    
    def show_and_handle(self):
        """Show dialog and handle button clicks.
        
        Returns:
            str: Action taken ('close', 'open_folder', 'view_results')
        """
        result = self.show_and_exec()
        clicked_button = self.clickedButton()
        
        # Handle button clicks
        if clicked_button == self.close_btn:
            return 'close'
        elif self.open_folder_btn and clicked_button == self.open_folder_btn:
            self.user_action_taken = True  # User took an action
            self._open_folder()
            return 'open_folder'
        elif self.view_results_btn and clicked_button == self.view_results_btn:
            self.user_action_taken = True  # User took an action
            self._view_results()
            return 'view_results'
        
        return 'close'  # Default action
    
    def _open_folder(self):
        """Open the output folder in the system file manager."""
        if not self.output_path or not os.path.exists(self.output_path):
            return
        
        try:
            if platform.system() == "Windows":
                subprocess.run(["explorer", self.output_path])
            elif platform.system() == "Darwin":  # macOS
                subprocess.run(["open", self.output_path])
            else:  # Linux
                subprocess.run(["xdg-open", self.output_path])
            
            self.open_folder_requested.emit(self.output_path)
        except Exception as e:
            print(f"Error opening folder: {e}")
    
    def _view_results(self):
        """Emit signal to view collection results."""
        collection_path = self._get_collection_path()
        if collection_path:
            self.view_results_requested.emit(collection_path)
    
    def _get_collection_path(self):
        """Get the collection directory path if it contains viewable results."""
        # Return the output directory if it contains collection files
        if self.output_path and os.path.exists(self.output_path):
            try:
                files_in_dir = os.listdir(self.output_path)
                
                # Check if this is a valid collection directory
                has_collection_summary = 'collection_summary.json' in files_in_dir
                has_json_files = any(file.endswith('.json') or file.endswith('.json.gz') 
                                   for file in files_in_dir)
                
                if has_collection_summary or has_json_files:
                    return self.output_path
                    
            except (OSError, PermissionError):
                pass
        
        return None
    
    def should_auto_exit(self):
        """Determine if the application should auto-exit after this dialog.
        
        Returns:
            bool: True if all tasks completed successfully AND user didn't take any action
        """
        # Only auto-exit if collection was successful AND user didn't interact with results
        return self._is_success() and not self.user_action_taken