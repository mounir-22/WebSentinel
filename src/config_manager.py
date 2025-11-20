"""
Configuration Management for WebSentinel

This module handles loading and managing configuration from JSON files
and environment variables, providing a centralized config system.
"""

import json
import os
from typing import Dict, List, Any, Optional
import logging
from pathlib import Path
from dotenv import load_dotenv

class ConfigManager:
    """Manages configuration loading and validation"""
    
    def __init__(self, config_dir: str = "config"):
        """
        Initialize configuration manager
        
        Args:
            config_dir: Directory containing configuration files
        """
        self.config_dir = Path(config_dir)
        self.logger = logging.getLogger(__name__)
        
        # Load environment variables
        env_path = self.config_dir.parent / '.env'
        if env_path.exists():
            load_dotenv(env_path)
            self.logger.info(f"Loaded environment variables from {env_path}")
        
        # Initialize configuration
        self.settings = self._load_settings()
        self.targets = self._load_targets()
        
        # Validate configuration
        self._validate_config()
    
    def _load_settings(self) -> Dict[str, Any]:
        """Load general settings from settings.json"""
        settings_path = self.config_dir / 'settings.json'
        
        try:
            if settings_path.exists():
                with open(settings_path, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                self.logger.info(f"Loaded settings from {settings_path}")
            else:
                # Create default settings if file doesn't exist
                settings = self._get_default_settings()
                self._save_settings(settings)
                self.logger.info(f"Created default settings at {settings_path}")
            
            # Override with environment variables where applicable
            self._apply_env_overrides(settings)
            
            return settings
            
        except (json.JSONDecodeError, FileNotFoundError, PermissionError) as e:
            self.logger.error(f"Failed to load settings: {str(e)}")
            return self._get_default_settings()
    
    def _load_targets(self) -> List[Dict[str, Any]]:
        """Load scraping targets from targets.json"""
        targets_path = self.config_dir / 'targets.json'
        
        try:
            if targets_path.exists():
                with open(targets_path, 'r', encoding='utf-8') as f:
                    targets = json.load(f)
                self.logger.info(f"Loaded {len(targets)} targets from {targets_path}")
            else:
                # Create default targets if file doesn't exist
                targets = self._get_default_targets()
                self._save_targets(targets)
                self.logger.info(f"Created default targets at {targets_path}")
            
            # Filter enabled targets
            enabled_targets = [t for t in targets if t.get('enabled', True)]
            self.logger.info(f"Found {len(enabled_targets)} enabled targets")
            
            return enabled_targets
            
        except (json.JSONDecodeError, FileNotFoundError, PermissionError) as e:
            self.logger.error(f"Failed to load targets: {str(e)}")
            return []
    
    def _apply_env_overrides(self, settings: Dict[str, Any]):
        """Apply environment variable overrides to settings"""
        env_mappings = {
            'SLACK_BOT_TOKEN': ['notifications', 'slack', 'bot_token'],
            'SLACK_CHANNEL': ['notifications', 'slack', 'channel'],
            'EMAIL_HOST': ['notifications', 'email', 'smtp_host'],
            'EMAIL_PORT': ['notifications', 'email', 'smtp_port'],
            'EMAIL_USERNAME': ['notifications', 'email', 'username'],
            'EMAIL_PASSWORD': ['notifications', 'email', 'password'],
            'EMAIL_TO': ['notifications', 'email', 'to_email'],
            'DATABASE_PATH': ['database', 'path'],
            'LOG_LEVEL': ['logging', 'level'],
            'USER_AGENT': ['scraping', 'user_agent']
        }
        
        for env_var, config_path in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                self._set_nested_config(settings, config_path, value)
    
    def _set_nested_config(self, config: Dict[str, Any], path: List[str], value: Any):
        """Set a nested configuration value"""
        current = config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[path[-1]] = value
    
    def _validate_config(self):
        """Validate the loaded configuration"""
        errors = []
        
        # Validate required settings
        required_paths = [
            ['database', 'path'],
            ['logging', 'file_path'],
            ['scraping', 'user_agent']
        ]
        
        for path in required_paths:
            if not self._get_nested_config(self.settings, path):
                errors.append(f"Missing required setting: {'.'.join(path)}")
        
        # Validate notification settings
        slack_enabled = self._get_nested_config(self.settings, ['notifications', 'slack', 'enabled'])
        if slack_enabled:
            slack_token = os.getenv('SLACK_BOT_TOKEN')
            if not slack_token:
                errors.append("Slack notifications enabled but SLACK_BOT_TOKEN not set")
        
        email_enabled = self._get_nested_config(self.settings, ['notifications', 'email', 'enabled'])
        if email_enabled:
            required_email_vars = ['EMAIL_HOST', 'EMAIL_USERNAME', 'EMAIL_PASSWORD', 'EMAIL_TO']
            missing_vars = [var for var in required_email_vars if not os.getenv(var)]
            if missing_vars:
                errors.append(f"Email notifications enabled but missing: {', '.join(missing_vars)}")
        
        # Validate targets
        if not self.targets:
            errors.append("No scraping targets configured")
        
        # Log validation results
        if errors:
            for error in errors:
                self.logger.warning(f"Configuration validation: {error}")
        else:
            self.logger.info("Configuration validation passed")
    
    def _get_nested_config(self, config: Dict[str, Any], path: List[str]) -> Any:
        """Get a nested configuration value"""
        current = config
        for key in path:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        return current
    
    def get_scraping_config(self) -> Dict[str, Any]:
        """Get scraping-related configuration"""
        return {
            'user_agent': self.settings['scraping']['user_agent'],
            'request_timeout': self.settings['scraping']['request_timeout'],
            'max_retries': self.settings['scraping']['max_retries'],
            'delay_between_requests': self.settings['scraping']['delay_between_requests'],
            'max_concurrent_scrapes': self.settings['scraping']['max_concurrent_scrapes']
        }
    
    def get_notification_config(self) -> Dict[str, Any]:
        """Get notification configuration with environment variables resolved"""
        config = {}
        
        # Slack configuration
        if self.settings['notifications']['slack']['enabled']:
            config['slack_bot_token'] = os.getenv('SLACK_BOT_TOKEN')
            config['slack_channel'] = self.settings['notifications']['slack']['channel']
        
        # Email configuration
        if self.settings['notifications']['email']['enabled']:
            config.update({
                'email_host': os.getenv('EMAIL_HOST'),
                'email_port': int(os.getenv('EMAIL_PORT', '587')),
                'email_username': os.getenv('EMAIL_USERNAME'),
                'email_password': os.getenv('EMAIL_PASSWORD'),
                'email_to': os.getenv('EMAIL_TO')
            })
        
        return config
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration"""
        db_path = self.settings['database']['path']
        
        # Make path absolute if it's relative
        if not os.path.isabs(db_path):
            db_path = os.path.join(os.path.dirname(self.config_dir), db_path)
        
        return {
            'path': db_path,
            'backup_enabled': self.settings['database']['backup_enabled'],
            'backup_interval_hours': self.settings['database']['backup_interval_hours'],
            'cleanup_old_data_days': self.settings['database']['cleanup_old_data_days']
        }
    
    def get_targets(self) -> List[Dict[str, Any]]:
        """Get enabled scraping targets"""
        return self.targets.copy()
    
    def add_target(self, target: Dict[str, Any]) -> bool:
        """Add a new scraping target"""
        try:
            # Validate target structure
            required_fields = ['name', 'url', 'extraction_rules']
            for field in required_fields:
                if field not in target:
                    raise ValueError(f"Missing required field: {field}")
            
            # Set defaults
            target.setdefault('enabled', True)
            target.setdefault('use_selenium', False)
            target.setdefault('max_pages', 1)
            target.setdefault('item_id_field', 'id')
            
            # Add to targets list
            self.targets.append(target)
            
            # Save to file
            all_targets = self._load_all_targets()
            all_targets.append(target)
            self._save_targets(all_targets)
            
            self.logger.info(f"Added new target: {target['name']}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add target: {str(e)}")
            return False
    
    def remove_target(self, target_name: str) -> bool:
        """Remove a scraping target by name"""
        try:
            # Remove from current targets
            self.targets = [t for t in self.targets if t['name'] != target_name]
            
            # Update file
            all_targets = self._load_all_targets()
            all_targets = [t for t in all_targets if t['name'] != target_name]
            self._save_targets(all_targets)
            
            self.logger.info(f"Removed target: {target_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to remove target: {str(e)}")
            return False
    
    def update_target(self, target_name: str, updates: Dict[str, Any]) -> bool:
        """Update a scraping target"""
        try:
            # Update in current targets
            for target in self.targets:
                if target['name'] == target_name:
                    target.update(updates)
                    break
            
            # Update in file
            all_targets = self._load_all_targets()
            for target in all_targets:
                if target['name'] == target_name:
                    target.update(updates)
                    break
            
            self._save_targets(all_targets)
            self.logger.info(f"Updated target: {target_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update target: {str(e)}")
            return False
    
    def _load_all_targets(self) -> List[Dict[str, Any]]:
        """Load all targets (including disabled ones) from file"""
        targets_path = self.config_dir / 'targets.json'
        
        try:
            with open(targets_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return []
    
    def _save_settings(self, settings: Dict[str, Any]):
        """Save settings to file"""
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            settings_path = self.config_dir / 'settings.json'
            
            with open(settings_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Failed to save settings: {str(e)}")
    
    def _save_targets(self, targets: List[Dict[str, Any]]):
        """Save targets to file"""
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            targets_path = self.config_dir / 'targets.json'
            
            with open(targets_path, 'w', encoding='utf-8') as f:
                json.dump(targets, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Failed to save targets: {str(e)}")
    
    def _get_default_settings(self) -> Dict[str, Any]:
        """Get default settings"""
        return {
            "scraping": {
                "request_timeout": 10,
                "max_retries": 3,
                "delay_between_requests": 1,
                "max_concurrent_scrapes": 5,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
            "scheduling": {
                "scrape_interval_minutes": 60,
                "enable_scheduler": True
            },
            "database": {
                "path": "data/websentinel.db",
                "backup_enabled": True,
                "cleanup_old_data_days": 90
            },
            "notifications": {
                "slack": {
                    "enabled": True,
                    "channel": "#general"
                },
                "email": {
                    "enabled": False
                }
            },
            "logging": {
                "level": "INFO",
                "file_path": "logs/websentinel.log"
            }
        }
    
    def _get_default_targets(self) -> List[Dict[str, Any]]:
        """Get default targets"""
        return [
            {
                "name": "Example Target",
                "url": "https://example.com",
                "enabled": False,
                "extraction_rules": {
                    "container": ".item",
                    "fields": {
                        "title": {
                            "selector": ".title",
                            "attribute": "text",
                            "transform": "strip"
                        }
                    }
                }
            }
        ]