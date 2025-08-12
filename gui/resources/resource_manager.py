"""Manages GUI resources and prevents memory leaks."""

from PyQt5.QtCore import QObject, QTimer, pyqtSignal
from PyQt5.QtWidgets import QDialog, QWidget
import weakref
import gc


class ResourceManager(QObject):
    """Manages GUI resources and prevents memory leaks."""
    
    resource_cleaned = pyqtSignal(str, int)  # resource_type, count
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.active_dialogs = []
        self.active_widgets = []
        self.signal_connections = []
        self.timers = []
        
        # Cleanup timer for periodic resource management
        self.cleanup_timer = QTimer()
        self.cleanup_timer.timeout.connect(self.periodic_cleanup)
        self.cleanup_timer.start(30000)  # Run every 30 seconds
    
    def register_dialog(self, dialog):
        """Register a dialog for cleanup.
        
        Args:
            dialog (QDialog): Dialog to register
        """
        if not isinstance(dialog, QDialog):
            return
        
        # Use weak reference to avoid circular references
        weak_dialog = weakref.ref(dialog, self._dialog_destroyed)
        self.active_dialogs.append(weak_dialog)
        
        # Connect to finished signal for automatic cleanup
        try:
            dialog.finished.connect(lambda: self.unregister_dialog(dialog))
        except AttributeError:
            # Some dialogs might not have finished signal
            pass
    
    def unregister_dialog(self, dialog):
        """Unregister and cleanup dialog.
        
        Args:
            dialog (QDialog): Dialog to unregister
        """
        # Remove from active dialogs list
        self.active_dialogs = [ref for ref in self.active_dialogs 
                              if ref() is not None and ref() != dialog]
        
        # Schedule for deletion
        if dialog and not dialog.parent():
            dialog.deleteLater()
    
    def register_widget(self, widget):
        """Register a widget for cleanup.
        
        Args:
            widget (QWidget): Widget to register
        """
        if not isinstance(widget, QWidget):
            return
        
        weak_widget = weakref.ref(widget, self._widget_destroyed)
        self.active_widgets.append(weak_widget)
    
    def unregister_widget(self, widget):
        """Unregister and cleanup widget.
        
        Args:
            widget (QWidget): Widget to unregister
        """
        self.active_widgets = [ref for ref in self.active_widgets 
                              if ref() is not None and ref() != widget]
        
        if widget and not widget.parent():
            widget.deleteLater()
    
    def register_signal_connection(self, sender, signal_name, receiver):
        """Register a signal connection for cleanup.
        
        Args:
            sender: Object that emits the signal
            signal_name (str): Name of the signal
            receiver: Object or function that receives the signal
        """
        connection_info = {
            'sender': weakref.ref(sender) if hasattr(sender, '__weakref__') else sender,
            'signal_name': signal_name,
            'receiver': weakref.ref(receiver) if hasattr(receiver, '__weakref__') else receiver
        }
        self.signal_connections.append(connection_info)
    
    def register_timer(self, timer):
        """Register a timer for cleanup.
        
        Args:
            timer (QTimer): Timer to register
        """
        if timer not in self.timers:
            self.timers.append(timer)
    
    def unregister_timer(self, timer):
        """Unregister and cleanup timer.
        
        Args:
            timer (QTimer): Timer to unregister
        """
        if timer in self.timers:
            timer.stop()
            self.timers.remove(timer)
            timer.deleteLater()
    
    def _dialog_destroyed(self, weak_ref):
        """Callback when dialog is destroyed."""
        self.active_dialogs = [ref for ref in self.active_dialogs if ref != weak_ref]
    
    def _widget_destroyed(self, weak_ref):
        """Callback when widget is destroyed."""
        self.active_widgets = [ref for ref in self.active_widgets if ref != weak_ref]
    
    def periodic_cleanup(self):
        """Perform periodic cleanup of dead references."""
        initial_dialog_count = len(self.active_dialogs)
        initial_widget_count = len(self.active_widgets)
        
        # Clean up dead dialog references
        self.active_dialogs = [ref for ref in self.active_dialogs if ref() is not None]
        
        # Clean up dead widget references
        self.active_widgets = [ref for ref in self.active_widgets if ref() is not None]
        
        # Clean up dead signal connections
        valid_connections = []
        for conn in self.signal_connections:
            sender = conn['sender']() if hasattr(conn['sender'], '__call__') else conn['sender']
            receiver = conn['receiver']() if hasattr(conn['receiver'], '__call__') else conn['receiver']
            
            if sender is not None and receiver is not None:
                valid_connections.append(conn)
        
        self.signal_connections = valid_connections
        
        # Emit cleanup signals if resources were cleaned
        dialog_cleaned = initial_dialog_count - len(self.active_dialogs)
        widget_cleaned = initial_widget_count - len(self.active_widgets)
        
        if dialog_cleaned > 0:
            self.resource_cleaned.emit('dialogs', dialog_cleaned)
        
        if widget_cleaned > 0:
            self.resource_cleaned.emit('widgets', widget_cleaned)
        
        # Force garbage collection if significant cleanup occurred
        if dialog_cleaned > 5 or widget_cleaned > 10:
            gc.collect()
    
    def cleanup_all(self):
        """Cleanup all managed resources."""
        # Close all active dialogs
        for dialog_ref in self.active_dialogs.copy():
            dialog = dialog_ref()
            if dialog:
                dialog.close()
        
        # Close all active widgets
        for widget_ref in self.active_widgets.copy():
            widget = widget_ref()
            if widget and not widget.parent():
                widget.close()
        
        # Stop all timers
        for timer in self.timers.copy():
            timer.stop()
        
        # Clear all lists
        self.active_dialogs.clear()
        self.active_widgets.clear()
        self.signal_connections.clear()
        self.timers.clear()
        
        # Stop cleanup timer
        if self.cleanup_timer:
            self.cleanup_timer.stop()
        
        # Force garbage collection
        gc.collect()
    
    def get_resource_stats(self):
        """Get statistics about managed resources.
        
        Returns:
            dict: Resource statistics
        """
        active_dialogs = sum(1 for ref in self.active_dialogs if ref() is not None)
        active_widgets = sum(1 for ref in self.active_widgets if ref() is not None)
        
        return {
            'active_dialogs': active_dialogs,
            'active_widgets': active_widgets,
            'signal_connections': len(self.signal_connections),
            'active_timers': len(self.timers)
        }
    
    def force_cleanup(self):
        """Force immediate cleanup of all resources."""
        self.periodic_cleanup()
        gc.collect()
    
    def __del__(self):
        """Cleanup when ResourceManager is destroyed."""
        try:
            self.cleanup_all()
        except:
            pass  # Ignore errors during destruction