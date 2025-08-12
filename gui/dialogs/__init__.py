"""Dialog components package."""

from .base_dialog import BaseDialog
from .completion_dialog import CompletionDialog
from .confirmation_dialog import (
    ConfirmationDialog, ExitConfirmationDialog, CancelCollectionDialog,
    DeleteConfirmationDialog, OverwriteConfirmationDialog
)
from .error_dialog import (
    ErrorDialog, CollectionErrorDialog, FileErrorDialog,
    NetworkErrorDialog, PermissionErrorDialog, CriticalErrorDialog
)
from .progress_dialog import (
    ProgressDialog, CollectionProgressDialog
)

__all__ = [
    # Base dialog
    'BaseDialog',
    # Completion dialogs
    'CompletionDialog',
    # Confirmation dialogs
    'ConfirmationDialog', 'ExitConfirmationDialog', 'CancelCollectionDialog',
    'DeleteConfirmationDialog', 'OverwriteConfirmationDialog',
    # Error dialogs
    'ErrorDialog', 'CollectionErrorDialog', 'FileErrorDialog',
    'NetworkErrorDialog', 'PermissionErrorDialog', 'CriticalErrorDialog',
    # Progress dialogs
    'ProgressDialog', 'CollectionProgressDialog'
]