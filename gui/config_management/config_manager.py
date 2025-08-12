"""Centralized configuration management for all GUI components."""

import json
import os
from datetime import datetime
from PyQt5.QtCore import QObject, pyqtSignal


class ConfigurationManager(QObject):
    """Centralized configuration management for all GUI components."""
    
    config_changed = pyqtSignal(str, object)  # config_type, config_data
    config_validated = pyqtSignal(bool, list)  # is_valid, error_messages
    config_saved = pyqtSignal(str)  # file_path
    config_loaded = pyqtSignal(str)  # file_path
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._configs = {
            'output': {
                'path': '',
                'format': 'zip',
                'compression_level': 6,
                'include_timestamp': True
            },
            'collection_options': {
                # User Data
                'users': False,
                'login_history': False,
                'scheduled_jobs': False,
                'firefox_artifacts': False,
                'download_history': False,
                
                # Network
                'network_shares': False,
                'network_ports': False,
                'established_connections': False,
                'network_cache': False,
                
                # System Configuration
                'os_settings': False,
                'services': False,
                'installed_software': False,
                # 'hosts_file': False  # moved to network caches
            },

        }
        
        self._config_file = None
        self._auto_save = True
        self._validation_rules = self._setup_validation_rules()
    
    def _setup_validation_rules(self):
        """Setup validation rules for different configuration types."""
        return {
            'output': {
                'required_fields': ['path'],
                'validators': {
                    'path': lambda x: x and os.path.isdir(os.path.dirname(x)) if x else False,
                    'format': lambda x: x in ['zip', 'tar', 'tar.gz'],
                    'compression_level': lambda x: isinstance(x, int) and 0 <= x <= 9
                }
            },
            'collection_options': {
                'validators': {
                    'at_least_one_selected': lambda config: any(config.values())
                }
            },

        }
    
    def update_config(self, config_type, config_data, emit_signal=True):
        """Update configuration and optionally emit signal.
        
        Args:
            config_type (str): Type of configuration ('output', 'collection_options')
            config_data (dict): Configuration data
            emit_signal (bool): Whether to emit config_changed signal
        """
        if config_type not in self._configs:
            raise ValueError(f"Unknown configuration type: {config_type}")
        
        # Update configuration
        if isinstance(config_data, dict):
            self._configs[config_type].update(config_data)
        else:
            self._configs[config_type] = config_data
        
        # Emit signal if requested
        if emit_signal:
            self.config_changed.emit(config_type, self._configs[config_type].copy())
        
        # Auto-save if enabled
        if self._auto_save and self._config_file:
            self.save_config()
    
    def get_config(self, config_type=None):
        """Get configuration by type or all configurations.
        
        Args:
            config_type (str, optional): Specific configuration type to get
            
        Returns:
            dict: Configuration data
        """
        if config_type:
            return self._configs.get(config_type, {}).copy()
        return {k: v.copy() for k, v in self._configs.items()}
    
    def set_config_value(self, config_type, key, value):
        """Set a specific configuration value.
        
        Args:
            config_type (str): Configuration type
            key (str): Configuration key
            value: Configuration value
        """
        if config_type not in self._configs:
            raise ValueError(f"Unknown configuration type: {config_type}")
        
        self._configs[config_type][key] = value
        self.config_changed.emit(config_type, self._configs[config_type].copy())
        
        if self._auto_save and self._config_file:
            self.save_config()
    
    def get_config_value(self, config_type, key, default=None):
        """Get a specific configuration value.
        
        Args:
            config_type (str): Configuration type
            key (str): Configuration key
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        return self._configs.get(config_type, {}).get(key, default)
    
    def validate_config(self, config_type=None):
        """Validate configuration(s).
        
        Args:
            config_type (str, optional): Specific configuration type to validate
            
        Returns:
            tuple: (is_valid, error_messages)
        """
        errors = []
        
        configs_to_validate = [config_type] if config_type else self._configs.keys()
        
        for cfg_type in configs_to_validate:
            if cfg_type not in self._validation_rules:
                continue
            
            rules = self._validation_rules[cfg_type]
            config = self._configs[cfg_type]
            
            # Check required fields
            required_fields = rules.get('required_fields', [])
            for field in required_fields:
                if not config.get(field):
                    errors.append(f"{cfg_type}: {field} is required")
            
            # Run validators
            validators = rules.get('validators', {})
            for validator_name, validator_func in validators.items():
                if validator_name == 'at_least_one_selected':
                    if not validator_func(config):
                        errors.append(f"{cfg_type}: At least one option must be selected")
                elif validator_name in config:
                    if not validator_func(config[validator_name]):
                        errors.append(f"{cfg_type}: Invalid value for {validator_name}")
        
        is_valid = len(errors) == 0
        self.config_validated.emit(is_valid, errors)
        
        return is_valid, errors
    
    def reset_config(self, config_type=None):
        """Reset configuration to defaults.
        
        Args:
            config_type (str, optional): Specific configuration type to reset
        """
        default_configs = {
            'output': {
                'path': '',
                'format': 'zip',
                'compression_level': 6,
                'include_timestamp': True
            },
            'collection_options': {
                'users': False,
                'login_history': False,
                'scheduled_jobs': False,
                'firefox_artifacts': False,
                'download_history': False,
                'network_shares': False,
                'network_ports': False,
                'established_connections': False,
                'network_cache': False,
                'os_settings': False,
                'services': False,
                'installed_software': False,
                # 'hosts_file': False  # moved to network caches
            },

        }
        
        if config_type:
            if config_type in default_configs:
                self._configs[config_type] = default_configs[config_type].copy()
                self.config_changed.emit(config_type, self._configs[config_type].copy())
        else:
            self._configs = {k: v.copy() for k, v in default_configs.items()}
            for cfg_type in self._configs:
                self.config_changed.emit(cfg_type, self._configs[cfg_type].copy())
    
    def save_config(self, file_path=None):
        """Save configuration to file.
        
        Args:
            file_path (str, optional): File path to save to
            
        Returns:
            bool: Success status
        """
        if file_path:
            self._config_file = file_path
        elif not self._config_file:
            return False
        
        try:
            config_data = {
                'version': '1.0',
                'timestamp': datetime.now().isoformat(),
                'configurations': self._configs
            }
            
            with open(self._config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
            
            self.config_saved.emit(self._config_file)
            return True
            
        except Exception as e:
            return False
    
    def load_config(self, file_path):
        """Load configuration from file.
        
        Args:
            file_path (str): File path to load from
            
        Returns:
            bool: Success status
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            if 'configurations' in config_data:
                # Update configurations
                for config_type, config_values in config_data['configurations'].items():
                    if config_type in self._configs:
                        self._configs[config_type].update(config_values)
                        self.config_changed.emit(config_type, self._configs[config_type].copy())
            
            self._config_file = file_path
            self.config_loaded.emit(file_path)
            return True
            
        except Exception as e:
            return False
    
    def export_config(self, file_path, config_types=None):
        """Export specific configurations to file.
        
        Args:
            file_path (str): File path to export to
            config_types (list, optional): Specific configuration types to export
            
        Returns:
            bool: Success status
        """
        try:
            configs_to_export = {}
            
            if config_types:
                for config_type in config_types:
                    if config_type in self._configs:
                        configs_to_export[config_type] = self._configs[config_type]
            else:
                configs_to_export = self._configs
            
            export_data = {
                'version': '1.0',
                'export_timestamp': datetime.now().isoformat(),
                'configurations': configs_to_export
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            return False
    
    def set_auto_save(self, enabled, config_file=None):
        """Enable or disable auto-save functionality.
        
        Args:
            enabled (bool): Whether to enable auto-save
            config_file (str, optional): Config file path for auto-save
        """
        self._auto_save = enabled
        if config_file:
            self._config_file = config_file
    
    def get_config_summary(self):
        """Get a summary of current configuration.
        
        Returns:
            dict: Configuration summary
        """
        summary = {}
        
        # Output configuration summary
        output_config = self._configs['output']
        summary['output'] = {
            'has_path': bool(output_config.get('path')),
            'format': output_config.get('format', 'unknown'),
            'compression_enabled': output_config.get('compression_level', 0) > 0
        }
        
        # Collection options summary
        collection_config = self._configs['collection_options']
        enabled_options = [k for k, v in collection_config.items() if v]
        summary['collection_options'] = {
            'total_options': len(collection_config),
            'enabled_options': len(enabled_options),
            'enabled_list': enabled_options
        }
        

        
        return summary