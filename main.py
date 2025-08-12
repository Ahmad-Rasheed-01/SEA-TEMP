#!/usr/bin/env python3
"""
Main entry point for the System Evidence Aggregator (SEA) application.

This is the single entry point for the SEA application.
"""

import sys
import os
import traceback
from PyQt5.QtWidgets import QApplication, QMessageBox
from gui import MainWindow

# Import version from __init__.py
from __init__ import VERSION

# Import logging module
from infrastructure.logging.logger import get_logger, log_application_start, log_application_exit


def handle_exception(exc_type, exc_value, exc_traceback):
    """Handle uncaught exceptions to prevent crashes."""
    if issubclass(exc_type, KeyboardInterrupt):
        # Allow KeyboardInterrupt to be handled normally
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    
    # Log the exception
    error_msg = ''.join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    print(f"Uncaught exception: {error_msg}", file=sys.stderr)
    
    # Try to show a user-friendly error dialog
    try:
        app = QApplication.instance()
        if app is not None:
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Critical)
            msg_box.setWindowTitle("Application Error")
            msg_box.setText("An unexpected error occurred in the SEA application.")
            msg_box.setDetailedText(f"Error details:\n{error_msg}")
            msg_box.setInformativeText("The application will continue running, but some features may not work correctly.")
            msg_box.exec_()
    except:
        # If we can't show the dialog, just print to stderr
        print("Failed to show error dialog", file=sys.stderr)


def main():
    """Initialize and run the SEA application."""
    # Install global exception handler
    sys.excepthook = handle_exception
    
    # Initialize logging - let the logger determine the appropriate directory
    # This ensures logs are created alongside the binary, not within the codebase
    logger = get_logger()
    
    # Log application start
    log_application_start()
    
    # Create application
    app = QApplication(sys.argv)
    
    # Create and show main window
    window = MainWindow()
    window.showMaximized()
    
    try:
        # Run the application
        return_code = app.exec_()
        
        # Log application exit with return code
        log_application_exit(return_code)
        
        # Exit with return code
        sys.exit(return_code)
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        print("\nApplication interrupted by user")
        sys.exit(1)
    except Exception as e:
        # Handle any other exceptions
        print(f"\nApplication error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()