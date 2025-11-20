"""
WebSentinel Package Initialization

This module initializes the WebSentinel package and provides
easy access to main components.
"""

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"
__description__ = "Automated Web Scraping & Change Detection Bot"

# Import main components for easy access
from .scraper import WebScraper
from .change_detector import ChangeDetector, ChangeEvent
from .notifications import NotificationManager
from .config_manager import ConfigManager

__all__ = [
    'WebScraper',
    'ChangeDetector', 
    'ChangeEvent',
    'NotificationManager',
    'ConfigManager'
]