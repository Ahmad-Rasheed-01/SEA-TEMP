import os
import datetime
import socket
import json
import time
import locale
import platform
from PyQt5.QtCore import QThread, pyqtSignal
from infrastructure.compression.directory_output_manager import DirectoryOutputManager

# Import version from parent package
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from __init__ import VERSION

# Import collectors from core module
from core.collectors.user_data import (
    collect_users,
    collect_logins,
    collect_jobs,
    collect_data_accessed,
    collect_firefox_artifacts
)
from core.collectors.network import (
    collect_network_shares,
    collect_network_ports,
    collect_established_connections,
    collect_network_caches
)
from core.collectors.system import (
    collect_os_settings,
    collect_services,
    collect_installed_software,
    collect_system_info,
    collect_applied_patches
)
# Filesystem imports moved to method level to avoid circular imports
# MemoryCollector import moved to method level to avoid circular imports


def _get_processor_info():
    """Get processor information with fallback for Linux systems.
    
    Returns:
        str: Processor information string
    """
    # First try platform.processor()
    processor = platform.processor()
    
    # If empty (common on Linux), try to extract from /proc/cpuinfo
    if not processor and os.path.exists('/proc/cpuinfo'):
        try:
            with open('/proc/cpuinfo', 'r') as f:
                for line in f:
                    if line.startswith('model name'):
                        processor = line.split(':', 1)[1].strip()
                        break
                    elif line.startswith('cpu model'):
                        processor = line.split(':', 1)[1].strip()
                        break
                    elif line.startswith('processor') and not processor:
                        # Fallback to processor number if no model name found
                        processor_num = line.split(':', 1)[1].strip()
                        processor = f"Processor {processor_num}"
        except Exception:
            pass
    
    # Final fallback
    if not processor:
        processor = "Unknown"
    
    return processor




class CollectionThread(QThread):
    """
    Thread for collecting system evidence data in the background.
    
    Signals:
        update_signal: Emitted when a collection step is updated.
        complete_signal: Emitted when collection is complete.
        error_signal: Emitted when an error occurs during collection.
    """
    update_signal = pyqtSignal(str, int)
    complete_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)
    
    def __init__(self, output_path, collection_options, parent=None):
        """
        Initialize the collection thread.
        
        Args:
            output_path (str): Path to save the output file.
            collection_options (dict): Dictionary of collection options.
            parent: Parent object.
        """
        super().__init__(parent)
        self.output_path = output_path
        self.collection_options = collection_options
        self.running = True
        
        # Import logging here to avoid circular imports
        from infrastructure.logging import get_logger
        self.logger = get_logger()
    
    def run(self):
        """
        Run the collection thread.
        
        Collects data based on the selected options and saves it to a compressed JSON file.
        Uses real-time streaming to append data as it's collected.
        Emits signals to update the UI with progress and status.
        """
        # Import logging here to avoid circular imports
        from infrastructure.logging.logger import initialize_logging, log_collection_start, log_collection_step, log_collection_complete, log_error
        
        output_manager = None
        try:
            # Log collection start (using existing consolidated logging)
            log_collection_start(self.collection_options)
            
            # Create a timestamp for the output file
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            hostname = socket.gethostname()
            
            # Initialize output manager
            output_manager = DirectoryOutputManager(self.output_path)
            
            # Get timezone and locale information
            try:
                # Get timezone information
                timezone_name = time.tzname[0] if time.daylight == 0 else time.tzname[1]
                timezone_offset = time.timezone if time.daylight == 0 else time.altzone
                timezone_offset_hours = -timezone_offset // 3600
                timezone_offset_minutes = (-timezone_offset % 3600) // 60
                timezone_offset_str = f"{timezone_offset_hours:+03d}:{timezone_offset_minutes:02d}"
                
                # Get locale information
                try:
                    system_locale = locale.getdefaultlocale()
                    locale_language = system_locale[0] if system_locale[0] else "Unknown"
                    locale_encoding = system_locale[1] if system_locale[1] else "Unknown"
                except:
                    locale_language = "Unknown"
                    locale_encoding = "Unknown"
                
                # Get platform information
                platform_info = {
                    "system": platform.system(),
                    "release": platform.release(),
                    "version": platform.version(),
                    "machine": platform.machine(),
                    "processor": _get_processor_info()
                }
                
            except Exception as e:
                # Fallback values if timezone/locale detection fails
                timezone_name = "Unknown"
                timezone_offset_str = "+00:00"
                locale_language = "Unknown"
                locale_encoding = "Unknown"
                platform_info = {
                    "system": "Unknown",
                    "release": "Unknown",
                    "version": "Unknown",
                    "machine": "Unknown",
                    "processor": "Unknown"
                }
            
            # Initialize metadata with enhanced system information
            metadata = {
                "timestamp": timestamp,
                "hostname": hostname,
                "version": VERSION,
                "collection_directory": f"sea_collection_{hostname}_{timestamp}",
                "output_format": "directory_structure",
                "versionSEA": VERSION,
                "timezone": {
                    "name": timezone_name,
                    "offset": timezone_offset_str,
                    "unix_timestamp": int(time.time())
                },
                "locale": {
                    "language": locale_language,
                    "encoding": locale_encoding
                },
                "platform": platform_info
            }
            
            # Initialize the collection directory FIRST to create the directory structure immediately
            collection_directory = output_manager.initialize(metadata)
            

            log_collection_step("collection_metadata", "completed")
            
            # Calculate total steps for progress bar
            total_steps = sum(1 for option in self.collection_options.values() if option)
            
            current_step = 0
            
            # Collect user data
            if self.collection_options["users"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Users Related Info... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("users", "started")
                users_data = collect_users()
                output_manager.add_data_section("users", users_data)
                log_collection_step("users", "completed")
                self.update_signal.emit("✅ Users Related Info collected successfully", progress)
            
            if self.collection_options["logins"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Login History... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("logins", "started")
                logins_data = collect_logins()
                output_manager.add_data_section("logins", logins_data)
                log_collection_step("logins", "completed")
                self.update_signal.emit("✅ Login History collected successfully", progress)
            
            if self.collection_options["jobs"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Jobs... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("jobs", "started")
                jobs_data = collect_jobs()
                output_manager.add_data_section("jobs", jobs_data)
                log_collection_step("jobs", "completed")
                self.update_signal.emit("✅ Jobs collected successfully", progress)
            
            if self.collection_options["firefox_artifacts"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Browser Artifacts... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("firefox_artifacts", "started")
                firefox_artifacts_data = collect_firefox_artifacts()
                
                # Process Firefox artifacts individually
                required_artifacts = {
                    "extensions": firefox_artifacts_data.get("addons", {}).get("extensions", []),
                    "browsingHistory": firefox_artifacts_data.get("browsingHistory", {}).get("entries", []),
                    "downloads": firefox_artifacts_data.get("downloads", {}).get("entries", []),
                    "searchHistory": firefox_artifacts_data.get("searchHistory", {}).get("searchTerms", [])
                }
                
                for artifact_name, artifact_data in required_artifacts.items():
                    if artifact_data:  # Only create file if data exists
                        output_manager.add_data_section(artifact_name, artifact_data)
                
                log_collection_step("firefox_artifacts", "completed")
                self.update_signal.emit("✅ Browser Artifacts collected successfully", progress)
            
            if self.collection_options["data_accessed"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Interesting Files Metadata... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("data_accessed", "started")
                data_accessed_data = collect_data_accessed()
                output_manager.add_data_section("data_accessed", data_accessed_data)
                log_collection_step("data_accessed", "completed")
                self.update_signal.emit("✅ Interesting Files Metadata collected successfully", progress)
            
            # Collect network data
            if self.collection_options["network_shares"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Network Shares... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("network_shares", "started")
                network_shares_data = collect_network_shares()
                output_manager.add_data_section("network_shares", network_shares_data)
                log_collection_step("network_shares", "completed")
                self.update_signal.emit("✅ Network Shares collected successfully", progress)
            
            if self.collection_options["network_ports"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Network Ports... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("network_ports", "started")
                network_ports_data = collect_network_ports()
                output_manager.add_data_section("network_ports", network_ports_data)
                log_collection_step("network_ports", "completed")
                self.update_signal.emit("✅ Network Ports collected successfully", progress)
            
            if self.collection_options["established_connections"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Network Connections... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("established_connections", "started")
                established_connections_data = collect_established_connections()
                output_manager.append_data_section("established_connections", established_connections_data)
                log_collection_step("established_connections", "completed")
                self.update_signal.emit("✅ Network Connections collected successfully", progress)
            
            if self.collection_options["network_caches"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Network Caches... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("network_caches", "started")
                network_caches_data = collect_network_caches()
                output_manager.append_data_section("network_caches", network_caches_data)
                log_collection_step("network_caches", "completed")
                self.update_signal.emit("✅ Network Caches collected successfully", progress)
            
            # Collect system configuration data
            if self.collection_options["os_settings"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting OS Settings... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("os_settings", "started")
                os_settings_data = collect_os_settings()
                output_manager.append_data_section("os_settings", os_settings_data)
                log_collection_step("os_settings", "completed")
                self.update_signal.emit("✅ OS Settings collected successfully", progress)
            
            if self.collection_options["services"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Services... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("services", "started")
                services_data = collect_services()
                output_manager.append_data_section("services", services_data)
                log_collection_step("services", "completed")
                self.update_signal.emit("✅ Services collected successfully", progress)
            
            if self.collection_options["installed_software"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Installed Software... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("installed_software", "started")
                installed_software_data = collect_installed_software()
                output_manager.append_data_section("installed_software", installed_software_data)
                log_collection_step("installed_software", "completed")
                self.update_signal.emit("✅ Installed Software collected successfully", progress)
            
            # hosts_file and resolv_conf collection moved to network caches module
            
            if self.collection_options.get("os_release") and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting System Information... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("system_info", "started")
                system_info_data = collect_system_info()
                output_manager.append_data_section("system_info", system_info_data)
                log_collection_step("system_info", "completed")
                self.update_signal.emit("✅ System Information collected successfully", progress)
            
            # Collect process and filesystem data
            if self.collection_options["triggered_tasks"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Triggered Tasks... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("triggered_tasks", "started")
                from core.collectors.filesystem import collect_triggered_tasks
                triggered_tasks_data = collect_triggered_tasks()
                output_manager.append_data_section("triggered_tasks", triggered_tasks_data)
                log_collection_step("triggered_tasks", "completed")
                self.update_signal.emit("✅ Triggered Tasks collected successfully", progress)
            
            if self.collection_options["processes"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Processes... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("processes", "started")
                from core.collectors.filesystem import collect_processes
                processes_data = collect_processes()
                output_manager.append_data_section("processes", processes_data)
                log_collection_step("processes", "completed")
                self.update_signal.emit("✅ Processes collected successfully", progress)
            
            if self.collection_options["process_hunting"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Process Hunting... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("process_hunting", "started")
                from core.collectors.filesystem import collect_process_hunting
                process_hunting_data = collect_process_hunting()
                output_manager.append_data_section("process_hunting", process_hunting_data)
                log_collection_step("process_hunting", "completed")
                self.update_signal.emit("✅ Process Hunting collected successfully", progress)
            
            if self.collection_options["file_system"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting File System... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("file_system", "started")
                from core.collectors.filesystem import collect_file_system
                file_system_data = collect_file_system()
                output_manager.append_data_section("file_system", file_system_data)
                log_collection_step("file_system", "completed")
                self.update_signal.emit("✅ File System collected successfully", progress)
            

            
            if self.collection_options["applied_patches"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Applied Patches... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("applied_patches", "started")
                applied_patches_data = collect_applied_patches()
                output_manager.append_data_section("applied_patches", applied_patches_data)
                log_collection_step("applied_patches", "completed")
                self.update_signal.emit("✅ Applied Patches collected successfully", progress)
            
                       
            if self.collection_options["audit_logs"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Audit Logs... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("audit_logs", "started")
                from core.collectors.filesystem import collect_audit_logs
                audit_logs_data = collect_audit_logs()
                output_manager.append_data_section("audit_logs", audit_logs_data)
                log_collection_step("audit_logs", "completed")
                self.update_signal.emit("✅ Audit Logs collected successfully", progress)
            
            if self.collection_options["login_logs"] and self.running:
                current_step += 1
                progress = int((current_step / total_steps) * 100)
                self.update_signal.emit("🔍 Collecting Login Logs... [{0}/{1}]".format(current_step, total_steps), progress - int(100/total_steps) if current_step > 1 else 0)
                log_collection_step("login_logs", "started")
                from core.collectors.filesystem import collect_all_login_logs
                login_logs_data = collect_all_login_logs()
                output_manager.append_data_section("login_logs", login_logs_data)
                log_collection_step("login_logs", "completed")
                self.update_signal.emit("✅ Login Logs collected successfully", progress)
            

            # Finalize collection directory if collection wasn't cancelled
            if self.running and output_manager:
                final_collection_directory = output_manager.finalize()
                
                # Log collection completion
                log_collection_complete(final_collection_directory)
                
                self.update_signal.emit("💾 Data saved to {0}".format(final_collection_directory), 100)
                self.complete_signal.emit(final_collection_directory)
        
        except Exception as e:
            # Clean up output manager on error
            if output_manager:
                output_manager.cleanup()
            
            # Log error
            log_error(f"Collection failed: {str(e)}", e)
            self.error_signal.emit(str(e))
    
    def stop(self):
        """
        Stop the collection thread.
        """
        self.running = False

        self.logger.info("Collection thread stopped")