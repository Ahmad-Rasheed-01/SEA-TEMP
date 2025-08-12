#!/usr/bin/env python3
"""
Unified Collection Manager

This module provides a centralized manager for orchestrating multiple collection threads
with unified progress tracking, error handling, and extensible architecture for future additions.
Now enhanced with Cyber Triage-inspired collection capabilities.

Author: Ahmad Rasheed
"""

import os
import datetime
import socket
from typing import Dict, List, Optional, Any, Callable, Union
from PyQt5.QtCore import QObject, QThread, pyqtSignal, pyqtSlot, QTimer
from enum import Enum
import traceback
from infrastructure.logging import get_logger

# Import existing thread classes
from infrastructure.threading import CollectionThread

# Import enhanced collectors (commented out - not implemented yet)
# from core.collectors.enhanced.collection_orchestrator import CollectionOrchestrator
# from core.collectors.enhanced.enhanced_file_collector import EnhancedFileCollector
# from core.collectors.enhanced.enhanced_process_collector import EnhancedProcessCollector
# from core.collectors.enhanced.enhanced_network_collector import EnhancedNetworkCollector
# from core.collectors.enhanced.enhanced_system_collector import EnhancedSystemCollector
# from core.collectors.enhanced.enhanced_user_collector import EnhancedUserCollector

# Constants for configuration
CLASS_PROGRESS_UPDATE_INTERVAL = 500  # milliseconds
CLASS_THREAD_WAIT_TIMEOUT = 1000  # milliseconds
CLASS_DEFAULT_TASK_WEIGHT = 1.0



class CollectionType(Enum):
    """Enumeration of available collection types."""
    ARTIFACTS = "artifacts"
    ENHANCED_ARTIFACTS = "enhanced_artifacts"  # New enhanced collection type
    # Future additions can be easily added here:
    # NETWORK_CAPTURE = "network_capture"
    # DISK_IMAGE = "disk_image"
    # VOLATILE_DATA = "volatile_data"


class CollectionStatus(Enum):
    """Enumeration of collection statuses."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class CollectionTask:
    """Represents a single collection task."""
    
    def __init__(self, task_type: CollectionType, name: str, thread_class: type, 
                 config: Dict[str, Any], weight: float = 1.0):
        """
        Initialize a collection task.
        
        Args:
            task_type: Type of collection
            name: Human-readable name for the task
            thread_class: Thread class to execute the task
            config: Configuration dictionary for the task
            weight: Relative weight for progress calculation (default: 1.0)
        """
        self.task_type = task_type
        self.name = name
        self.thread_class = thread_class
        self.config = config
        self.weight = weight
        self.status = CollectionStatus.PENDING
        self.thread: Optional[QThread] = None
        self.progress = 0
        self.error_message: Optional[str] = None
        self.start_time: Optional[datetime.datetime] = None
        self.end_time: Optional[datetime.datetime] = None
        self.current_message = ""  # Store current status message

    def get_duration(self) -> Optional[float]:
        """Get task duration in seconds."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None


class UnifiedCollectionManager(QObject):
    """Unified manager for orchestrating multiple collection threads."""
    
    # Signals
    progress_updated = pyqtSignal(str, int)  # message, overall_progress
    task_started = pyqtSignal(str, str)  # task_type, task_name
    task_completed = pyqtSignal(str, str)  # task_type, task_name
    task_failed = pyqtSignal(str, str, str)  # task_type, task_name, error
    all_completed = pyqtSignal(dict)  # results summary
    error_occurred = pyqtSignal(str)  # error message
    
    def __init__(self, output_path: str, parent=None):
        """
        Initialize the unified collection manager.
        
        Args:
            output_path: Base output directory for all collections
            parent: Parent QObject
        """
        super().__init__(parent)
        self.output_path = output_path
        self.tasks: List[CollectionTask] = []
        self.active_tasks: Dict[str, CollectionTask] = {}
        self.completed_tasks: List[CollectionTask] = []
        self.failed_tasks: List[CollectionTask] = []
        self.is_running = False
        self.start_time: Optional[datetime.datetime] = None
        self.end_time: Optional[datetime.datetime] = None
        
        # Initialize logger
        self.logger = get_logger()
        
        # Progress tracking
        self.total_weight = 0.0
        self.completed_weight = 0.0
        
        # Enhanced collection orchestrator
        self.enhanced_orchestrator = None
        self._enhanced_collection_active = False
        
        # Timer for progress updates
        self.progress_timer = QTimer()
        self.progress_timer.timeout.connect(self._update_progress)
        
    def add_artifact_collection(self, collection_options: Dict[str, bool], 
                              weight: float = 1.0) -> bool:
        """
        Add artifact collection task.
        
        Args:
            collection_options: Dictionary of collection options
            weight: Relative weight for progress calculation
            
        Returns:
            bool: True if task was added successfully
        """
        if not any(collection_options.values()):
            return False
            
        task = CollectionTask(
            task_type=CollectionType.ARTIFACTS,
            name="Artifact Collection",
            thread_class=CollectionThread,
            config={
                'output_path': self.output_path,
                'collection_options': collection_options
            },
            weight=weight
        )
        self.tasks.append(task)
        self.total_weight += weight
        return True

    def add_enhanced_collection(self, collection_config: Dict[str, Any], 
                              weight: float = 1.0) -> bool:
        """
        Add an enhanced collection task using the new Cyber Triage-inspired collectors.
        
        Args:
            collection_config: Configuration for enhanced collection
            weight: Task weight for progress calculation
            
        Returns:
            True if task was added successfully
        """
        try:
            # Create enhanced collection task
            task = CollectionTask(
                task_type=CollectionType.ENHANCED_ARTIFACTS,
                name="Enhanced Artifact Collection",
                thread_class=None,  # Will use orchestrator directly
                config=collection_config,
                weight=weight
            )
            
            self.tasks.append(task)
            self.total_weight += weight
            
            self.logger.info(f"Added enhanced collection task with weight {weight}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add enhanced collection task: {str(e)}")
            return False

    def add_custom_task(self, task_type: CollectionType, name: str, 
                       thread_class: type, config: Dict[str, Any], 
                       weight: Optional[float] = None) -> bool:
        """
        Add a custom collection task (for future extensions).
        
        Args:
            task_type: Type of collection
            name: Human-readable name
            thread_class: Thread class to execute
            config: Configuration dictionary
            weight: Weight for progress calculation (auto-assigned if None)
            
        Returns:
            bool: True if task was added successfully
        """
        return self.add_task(task_type, name, thread_class, config, weight)
    
    def add_unified_task(self, name: str, output_path: str, collection_options: Dict[str, bool]) -> bool:
        """
        Add a unified collection task that handles artifacts collection.
        
        Args:
            name: Human-readable name for the task
            output_path: Path to save the output file
            collection_options: Dictionary of collection options
            
        Returns:
            bool: True if task was added successfully
        """
        if self.is_running:
            error_msg = "Cannot add tasks while collection is running"
            get_logger().error(error_msg)
            raise RuntimeError(error_msg)
        
        # Calculate weight based on enabled options
        enabled_options = sum(1 for option in collection_options.values() if option)
        weight = enabled_options * CLASS_DEFAULT_TASK_WEIGHT
        
        config = {
            'output_path': output_path,
            'collection_options': collection_options
        }
        
        task = CollectionTask(
            task_type=CollectionType.ARTIFACTS,
            name=name,
            thread_class=CollectionThread,
            config=config,
            weight=weight
        )
        
        self.tasks.append(task)
        self.total_weight += weight
        
        get_logger().info(f"Added unified collection task: {name} (weight: {weight})")
        return True
    
    def add_task(self, task_type: CollectionType, name: str, thread_class: type, 
                 config: Dict[str, Any], weight: Optional[float] = None) -> bool:
        """
        Add a collection task to the manager with automatic weight assignment (legacy method).
        
        Args:
            task_type: Type of collection task
            name: Human-readable name for the task
            thread_class: Thread class to execute the task
            config: Configuration dictionary for the task
            weight: Weight for progress calculation (auto-assigned if None)
            
        Returns:
            bool: True if task was added successfully
            
        Raises:
            RuntimeError: If trying to add tasks while collection is running
            ValueError: If invalid task configuration is provided
        """
        if self.is_running:
            error_msg = "Cannot add tasks while collection is running"
            get_logger().error(error_msg)
            raise RuntimeError(error_msg)
        
        # Auto-assign weight based on task type if not provided
        if weight is None:
            weight = CLASS_DEFAULT_TASK_WEIGHT
        
        # Validate configuration
        if not isinstance(config, dict):
            raise ValueError(f"Config must be a dictionary for task {name}")
        
        if not thread_class:
            raise ValueError(f"Thread class cannot be None for task {name}")
            
        task = CollectionTask(
            task_type=task_type,
            name=name,
            thread_class=thread_class,
            config=config,
            weight=weight
        )
        
        self.tasks.append(task)
        self.total_weight += weight
        
        get_logger().info(f"Added collection task: {name} (type: {task_type.value}, weight: {weight})")
        return True
    
    def start_collection(self) -> bool:
        """
        Start all configured collection tasks.
        For unified tasks, only one task should be started as it handles everything.
        
        Returns:
            bool: True if collection started successfully
        """
        if not self.tasks:
            self.error_occurred.emit("No collection tasks configured")
            return False
            
        if self.is_running:
            self.error_occurred.emit("Collection is already running")
            return False
        
        self.is_running = True
        self.start_time = datetime.datetime.now()
        self.completed_weight = 0.0
        
        # Start progress timer
        self.progress_timer.start(CLASS_PROGRESS_UPDATE_INTERVAL)
        
        # Start the first task (for unified collection, there should only be one)
        if self.tasks:
            self._start_task(self.tasks[0])
            
        return True
    
    def stop_collection(self):
        """Stop all running collection tasks."""
        if not self.is_running:
            return
            
        self.is_running = False
        self.progress_timer.stop()
        
        # Stop all active tasks
        for task in list(self.active_tasks.values()):
            if task.thread and task.thread.isRunning():
                # Call stop method first to properly cancel collections
                if hasattr(task.thread, 'stop'):
                    task.thread.stop()
                elif hasattr(task.thread, 'running'):
                    task.thread.running = False
                task.thread.terminate()
                task.thread.wait(CLASS_THREAD_WAIT_TIMEOUT)
                task.status = CollectionStatus.CANCELLED
                task.end_time = datetime.datetime.now()
                
                # Move cancelled tasks to failed list for proper tracking
                self.failed_tasks.append(task)
        
        self.active_tasks.clear()
        
        # Emit completion signal to notify UI that collection has ended
        if hasattr(self, 'tasks') and self.tasks:
            self._handle_all_complete()
    
    def _start_task(self, task: CollectionTask):
        """Start a single collection task with comprehensive error handling."""
        try:
            # Validate task configuration
            if not task.config:
                raise ValueError(f"No configuration provided for task {task.name}")
            
            # Handle enhanced collection tasks differently
            if task.task_type == CollectionType.ENHANCED_ARTIFACTS:
                self._start_enhanced_collection(task)
                return
            
            # Create thread instance based on task type
            if task.task_type == CollectionType.ARTIFACTS:
                if 'output_path' not in task.config or 'collection_options' not in task.config:
                    raise ValueError(f"Missing required config for artifacts collection: {task.name}")
                
                task.thread = task.thread_class(
                    task.config['output_path'],
                    task.config['collection_options']
                )
            else:
                # For custom tasks, pass all config parameters
                task.thread = task.thread_class(**task.config)
            
            # Validate thread creation
            if not task.thread:
                raise RuntimeError(f"Failed to create thread for task {task.name}")
            
            # Connect signals with proper task object binding and error handling
            try:
                task.thread.update_signal.connect(
                    lambda msg, prog, task_obj=task: self._handle_task_update(task_obj, msg, prog)
                )
                task.thread.complete_signal.connect(
                    lambda result, task_obj=task: self._handle_task_complete(task_obj, result)
                )
                task.thread.error_signal.connect(
                    lambda error, task_obj=task: self._handle_task_error(task_obj, error)
                )
            except Exception as signal_error:
                raise RuntimeError(f"Failed to connect signals for task {task.name}: {signal_error}")
            
            # Start the task
            task.status = CollectionStatus.RUNNING
            task.start_time = datetime.datetime.now()
            self.active_tasks[task.task_type.value] = task
            
            self.logger.info(f"Starting collection task: {task.name} ({task.task_type.value})")
            self.task_started.emit(task.task_type.value, task.name)
            task.thread.start()
            
        except Exception as e:
            error_msg = f"Failed to start task {task.name}: {str(e)}"
            self.logger.error(f"{error_msg}\n{traceback.format_exc()}")
            self.logger.error(error_msg)
            self._handle_task_error(task, error_msg)

    def _start_enhanced_collection(self, task: CollectionTask):
        """Start enhanced collection using the orchestrator."""
        # Enhanced collection not implemented yet
        error_msg = "Enhanced collection is not implemented yet"
        self.logger.warning(error_msg)
        self._handle_task_error(task, error_msg)
            
    def _run_enhanced_collection(self, task: CollectionTask):
        """Run enhanced collection in separate thread."""
        # Enhanced collection not implemented yet
        error_msg = "Enhanced collection is not implemented yet"
        self.logger.warning(error_msg)
        self._handle_task_error(task, error_msg)
            
    def _handle_enhanced_progress(self, task: CollectionTask, task_name: str, 
                                progress: float, status: str):
        """Handle progress updates from enhanced collection."""
        # Update task progress (convert float to int)
        task.progress = int(progress)
        task.current_message = f"{task_name}: {status}"
        
        # Emit progress update
        self._handle_task_update(task, task.current_message, task.progress)

    def _handle_task_update(self, task: CollectionTask, message: str, progress: int):
        """Handle progress update from a task."""
        task.progress = progress
        task.current_message = message  # Store the current message from the task
        
        # Forward individual task messages to the UI immediately
        overall_progress = self._calculate_overall_progress()
        self.progress_updated.emit(message, overall_progress)
    
    def _calculate_overall_progress(self) -> int:
        """Calculate overall progress based on all tasks."""
        if self.total_weight == 0:
            return 0
        
        # Calculate weighted progress
        current_weight = self.completed_weight
        for task in self.active_tasks.values():
            current_weight += (task.progress / 100.0) * task.weight
        
        return int((current_weight / self.total_weight) * 100)
    

    
    def _handle_task_complete(self, task: CollectionTask, result_file_path: str = None):
        """Handle task completion."""
        task.status = CollectionStatus.COMPLETED
        task.end_time = datetime.datetime.now()
        task.progress = 100
        task.result_file_path = result_file_path  # Store the result file path
        
        # Move from active to completed
        if task.task_type.value in self.active_tasks:
            del self.active_tasks[task.task_type.value]
        self.completed_tasks.append(task)
        self.completed_weight += task.weight
        
        self.task_completed.emit(task.task_type.value, task.name)
        
        # Check if all tasks are complete
        if not self.active_tasks:
            self._handle_all_complete()
    
    def _handle_task_error(self, task: CollectionTask, error_message: str):
        """Handle task error."""
        task.status = CollectionStatus.FAILED
        task.end_time = datetime.datetime.now()
        task.error_message = error_message
        
        # Move from active to failed
        if task.task_type.value in self.active_tasks:
            del self.active_tasks[task.task_type.value]
        self.failed_tasks.append(task)
        
        self.task_failed.emit(task.task_type.value, task.name, error_message)
        
        # Check if all tasks are complete (including failed ones)
        if not self.active_tasks:
            self._handle_all_complete()
    
    def _handle_all_complete(self):
        """Handle completion of all tasks."""
        self.is_running = False
        self.end_time = datetime.datetime.now()
        self.progress_timer.stop()
        
        # Determine the actual output path from completed tasks
        actual_output_path = self.output_path  # Default to base path
        
        # Check if we have a completed artifacts task with a collection directory
        for task in self.completed_tasks:
            if (task.task_type == CollectionType.ARTIFACTS and 
                hasattr(task, 'result_file_path') and task.result_file_path):
                actual_output_path = task.result_file_path
                break
        
        # Generate results summary
        results = {
            'total_tasks': len(self.tasks),
            'completed_tasks': len(self.completed_tasks),
            'failed_tasks': len(self.failed_tasks),
            'total_duration': (self.end_time - self.start_time).total_seconds() if self.start_time else 0,
            'output_path': actual_output_path,  # Use actual collection directory path
            'tasks': [
                {
                    'type': task.task_type.value,
                    'name': task.name,
                    'status': task.status.value,
                    'duration': task.get_duration(),
                    'error': task.error_message,
                    'result_file': getattr(task, 'result_file_path', None)
                }
                for task in self.tasks
            ]
        }
        
        # Add specific file paths for easy access
        for task in self.completed_tasks:
            if hasattr(task, 'result_file_path') and task.result_file_path:
                if task.task_type == CollectionType.ARTIFACTS:
                    results['output_file'] = task.result_file_path  # Single unified output file
        
        self.all_completed.emit(results)
    
    def _update_progress(self):
        """Update overall progress based on all active tasks."""
        if not self.is_running or self.total_weight == 0:
            return
        
        overall_progress = self._calculate_overall_progress()
        
        # Reduce repetitive status messages - only emit when there's a meaningful change
        # Individual task messages are handled in _handle_task_update
        if len(self.active_tasks) == 0:
            message = "🔄 Finalizing collection..."
            self.progress_updated.emit(message, overall_progress)
        # For multiple tasks, let individual task updates handle the messaging
    
    def get_status_summary(self) -> Dict[str, Any]:
        """Get current status summary."""
        return {
            'is_running': self.is_running,
            'total_tasks': len(self.tasks),
            'active_tasks': len(self.active_tasks),
            'completed_tasks': len(self.completed_tasks),
            'failed_tasks': len(self.failed_tasks),
            'overall_progress': int((self.completed_weight / self.total_weight) * 100) if self.total_weight > 0 else 0
        }
    
    def clear_tasks(self):
        """Clear all tasks (only when not running)."""
        if self.is_running:
            raise RuntimeError("Cannot clear tasks while collection is running")
        
        self.tasks.clear()
        self.active_tasks.clear()
        self.completed_tasks.clear()
        self.failed_tasks.clear()
        self.total_weight = 0.0
        self.completed_weight = 0.0