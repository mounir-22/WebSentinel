"""
Main WebSentinel Application

This is the main entry point for the WebSentinel web scraping bot.
It orchestrates scraping, change detection, and notifications.
"""

import os
import sys
import logging
import traceback
from typing import List, Dict, Any
from datetime import datetime
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.config_manager import ConfigManager
from src.scraper import WebScraper
from src.change_detector import ChangeDetector
from src.notifications import NotificationManager

class WebSentinel:
    """Main WebSentinel application class"""
    
    def __init__(self, config_dir: str = "config"):
        """
        Initialize WebSentinel with configuration
        
        Args:
            config_dir: Directory containing configuration files
        """
        # Initialize configuration
        self.config = ConfigManager(config_dir)
        
        # Set up logging
        self._setup_logging()
        
        self.logger = logging.getLogger(__name__)
        self.logger.info("WebSentinel initializing...")
        
        # Initialize components
        try:
            self.scraper = WebScraper(self.config.get_scraping_config())
            self.change_detector = ChangeDetector(self.config.get_database_config()['path'])
            self.notification_manager = NotificationManager(self.config.get_notification_config())
            
            self.logger.info("WebSentinel initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize WebSentinel: {str(e)}")
            raise
    
    def _setup_logging(self):
        """Set up logging configuration"""
        log_config = self.config.settings['logging']
        log_path = Path(log_config['file_path'])
        
        # Create logs directory
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Configure logging
        logging.basicConfig(
            level=getattr(logging, log_config['level'].upper()),
            format=log_config['format'],
            handlers=[
                logging.FileHandler(log_path, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
    
    def run_single_scrape(self) -> Dict[str, Any]:
        """
        Run a single scraping session for all configured targets
        
        Returns:
            Dictionary with scraping results and statistics
        """
        results = {
            'started_at': datetime.now().isoformat(),
            'targets_processed': 0,
            'total_items_found': 0,
            'total_changes_detected': 0,
            'target_results': [],
            'errors': []
        }
        
        self.logger.info("Starting scraping session")
        
        targets = self.config.get_targets()
        if not targets:
            self.logger.warning("No targets configured for scraping")
            return results
        
        for target in targets:
            try:
                target_result = self._scrape_target(target)
                results['target_results'].append(target_result)
                results['targets_processed'] += 1
                results['total_items_found'] += target_result['items_found']
                results['total_changes_detected'] += target_result['changes_detected']
                
            except Exception as e:
                error_msg = f"Failed to scrape target '{target['name']}': {str(e)}"
                self.logger.error(error_msg)
                results['errors'].append(error_msg)
        
        results['completed_at'] = datetime.now().isoformat()
        
        self.logger.info(
            f"Scraping session completed. "
            f"Processed {results['targets_processed']} targets, "
            f"found {results['total_items_found']} items, "
            f"detected {results['total_changes_detected']} changes"
        )
        
        return results
    
    def _scrape_target(self, target: Dict[str, Any]) -> Dict[str, Any]:
        """
        Scrape a single target and detect changes
        
        Args:
            target: Target configuration dictionary
            
        Returns:
            Dictionary with scraping results for this target
        """
        target_name = target['name']
        target_url = target['url']
        
        self.logger.info(f"Scraping target: {target_name}")
        
        # Start tracking session
        session_id = self.change_detector.start_scraping_session(target_url)
        
        try:
            # Scrape data
            if target.get('max_pages', 1) > 1:
                scraped_data = self.scraper.scrape_multiple_pages(
                    target_url, 
                    target['extraction_rules'],
                    target['max_pages']
                )
            else:
                # Single page scraping
                content = self.scraper.get_page_content(
                    target_url, 
                    target.get('use_selenium', False)
                )
                
                if content:
                    scraped_data = self.scraper.extract_data(content, target['extraction_rules'])
                else:
                    scraped_data = []
            
            # Detect changes
            changes = self.change_detector.detect_changes(
                target_url,
                scraped_data,
                target.get('item_id_field', 'id')
            )
            
            # Filter changes based on notification settings
            filtered_changes = self._filter_changes_for_notifications(changes, target)
            
            # Send notifications if there are relevant changes
            if filtered_changes:
                self.notification_manager.send_change_notifications(filtered_changes, target_url)
            
            # Complete session tracking
            self.change_detector.end_scraping_session(session_id, len(scraped_data), len(changes))
            
            result = {
                'target_name': target_name,
                'target_url': target_url,
                'items_found': len(scraped_data),
                'changes_detected': len(changes),
                'notifications_sent': len(filtered_changes),
                'success': True,
                'timestamp': datetime.now().isoformat()
            }
            
            self.logger.info(
                f"Target '{target_name}' completed: "
                f"{result['items_found']} items, "
                f"{result['changes_detected']} changes detected"
            )
            
            return result
            
        except Exception as e:
            # Mark session as failed
            self.change_detector.end_scraping_session(session_id, 0, 0)
            
            error_msg = f"Error scraping {target_name}: {str(e)}"
            self.logger.error(error_msg)
            self.logger.debug(traceback.format_exc())
            
            return {
                'target_name': target_name,
                'target_url': target_url,
                'items_found': 0,
                'changes_detected': 0,
                'notifications_sent': 0,
                'success': False,
                'error': error_msg,
                'timestamp': datetime.now().isoformat()
            }
    
    def _filter_changes_for_notifications(self, changes: List[Any], target: Dict[str, Any]) -> List[Any]:
        """Filter changes based on target notification settings"""
        if not changes:
            return []
        
        notification_settings = target.get('notification_settings', {})
        filtered_changes = []
        
        for change in changes:
            should_notify = False
            
            # Check notification rules
            if change.change_type == 'new' and notification_settings.get('notify_on_new', True):
                should_notify = True
            elif change.change_type == 'removed' and notification_settings.get('notify_on_removed', True):
                should_notify = True
            elif change.change_type == 'modified' and notification_settings.get('notify_on_modified', False):
                should_notify = True
            elif change.change_type == 'price_change':
                if notification_settings.get('notify_on_price_change', True):
                    # Check price change threshold
                    threshold = notification_settings.get('price_change_threshold', 0)
                    if threshold > 0 and change.old_data and change.new_data:
                        old_price = change.old_data.get('price', 0)
                        new_price = change.new_data.get('price', 0)
                        if isinstance(old_price, (int, float)) and isinstance(new_price, (int, float)):
                            price_change = abs(new_price - old_price)
                            should_notify = price_change >= threshold
                        else:
                            should_notify = True
                    else:
                        should_notify = True
            
            if should_notify:
                filtered_changes.append(change)
        
        return filtered_changes
    
    def test_configuration(self) -> Dict[str, Any]:
        """
        Test the configuration and connections
        
        Returns:
            Dictionary with test results
        """
        self.logger.info("Testing WebSentinel configuration")
        
        results = {
            'config_valid': True,
            'database_accessible': False,
            'notifications': {'slack': False, 'email': False},
            'targets_valid': 0,
            'errors': []
        }
        
        try:
            # Test database
            stats = self.change_detector.get_statistics()
            results['database_accessible'] = True
            self.logger.info("Database connection successful")
            
        except Exception as e:
            results['errors'].append(f"Database error: {str(e)}")
            self.logger.error(f"Database test failed: {str(e)}")
        
        try:
            # Test notifications
            notification_results = self.notification_manager.send_test_notification()
            results['notifications'] = notification_results
            
            if notification_results['slack']:
                self.logger.info("Slack notifications working")
            if notification_results['email']:
                self.logger.info("Email notifications working")
                
        except Exception as e:
            results['errors'].append(f"Notification test error: {str(e)}")
            self.logger.error(f"Notification test failed: {str(e)}")
        
        # Validate targets
        targets = self.config.get_targets()
        valid_targets = 0
        
        for target in targets:
            try:
                # Basic validation
                required_fields = ['name', 'url', 'extraction_rules']
                if all(field in target for field in required_fields):
                    valid_targets += 1
                else:
                    missing = [field for field in required_fields if field not in target]
                    results['errors'].append(f"Target '{target.get('name', 'unknown')}' missing: {missing}")
                    
            except Exception as e:
                results['errors'].append(f"Target validation error: {str(e)}")
        
        results['targets_valid'] = valid_targets
        results['total_targets'] = len(targets)
        
        if results['errors']:
            results['config_valid'] = False
        
        self.logger.info(f"Configuration test completed. Valid: {results['config_valid']}")
        return results
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics about WebSentinel activity"""
        try:
            db_stats = self.change_detector.get_statistics()
            
            stats = {
                'system': {
                    'version': '1.0.0',
                    'uptime': 'N/A',  # Could be tracked if running as service
                    'last_check': datetime.now().isoformat()
                },
                'database': db_stats,
                'targets': {
                    'total_configured': len(self.config.get_targets()),
                    'enabled': len([t for t in self.config.get_targets() if t.get('enabled', True)])
                },
                'recent_activity': self.change_detector.get_recent_changes(hours=24)
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get statistics: {str(e)}")
            return {'error': str(e)}
    
    def cleanup(self):
        """Clean up resources"""
        try:
            if hasattr(self, 'scraper'):
                self.scraper.close()
            self.logger.info("WebSentinel cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Error during cleanup: {str(e)}")

def main():
    """Main entry point for command line usage"""
    try:
        # Initialize WebSentinel
        sentinel = WebSentinel()
        
        # Parse command line arguments (simple implementation)
        if len(sys.argv) > 1:
            command = sys.argv[1].lower()
            
            if command == 'test':
                # Test configuration
                results = sentinel.test_configuration()
                print(f"\nConfiguration Test Results:")
                print(f"Config Valid: {results['config_valid']}")
                print(f"Database Accessible: {results['database_accessible']}")
                print(f"Slack Notifications: {results['notifications']['slack']}")
                print(f"Email Notifications: {results['notifications']['email']}")
                print(f"Valid Targets: {results['targets_valid']}/{results.get('total_targets', 0)}")
                
                if results['errors']:
                    print(f"\nErrors:")
                    for error in results['errors']:
                        print(f"  - {error}")
                        
            elif command == 'stats':
                # Show statistics
                stats = sentinel.get_statistics()
                print(f"\nWebSentinel Statistics:")
                print(f"Total Items Tracked: {stats['database'].get('total_items_tracked', 0)}")
                print(f"Recent Changes (24h): {stats['database'].get('recent_changes_24h', 0)}")
                print(f"Active URLs: {stats['database'].get('active_urls', 0)}")
                print(f"Configured Targets: {stats['targets']['total_configured']}")
                
            elif command == 'run':
                # Run single scraping session
                results = sentinel.run_single_scrape()
                print(f"\nScraping Session Results:")
                print(f"Targets Processed: {results['targets_processed']}")
                print(f"Total Items Found: {results['total_items_found']}")
                print(f"Total Changes Detected: {results['total_changes_detected']}")
                
                if results['errors']:
                    print(f"\nErrors:")
                    for error in results['errors']:
                        print(f"  - {error}")
                        
            else:
                print("Unknown command. Available commands: test, stats, run")
                
        else:
            # Default action: run scraping
            results = sentinel.run_single_scrape()
            print(f"Scraping completed. Changes detected: {results['total_changes_detected']}")
        
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
    except Exception as e:
        print(f"Error: {str(e)}")
        logging.error(f"Main execution error: {str(e)}")
        logging.debug(traceback.format_exc())
    finally:
        try:
            sentinel.cleanup()
        except:
            pass

if __name__ == "__main__":
    main()