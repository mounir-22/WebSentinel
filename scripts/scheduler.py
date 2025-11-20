"""
Scheduler for WebSentinel

This script handles automated scheduling of scraping sessions
using the schedule library for simple time-based scheduling.
"""

import schedule
import time
import logging
import sys
from pathlib import Path
from datetime import datetime
import json

# Add parent directory for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import WebSentinel

class WebSentinelScheduler:
    """Handles automated scheduling of WebSentinel scraping"""
    
    def __init__(self, config_dir: str = "config"):
        """Initialize the scheduler with configuration"""
        self.logger = logging.getLogger(__name__)
        self.sentinel = None
        self.config_dir = config_dir
        self.running = False
        
        # Initialize WebSentinel
        try:
            self.sentinel = WebSentinel(config_dir)
            self.logger.info("WebSentinel scheduler initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize WebSentinel: {str(e)}")
            raise
    
    def setup_schedule(self):
        """Set up the scraping schedule based on configuration"""
        try:
            # Get scheduling configuration
            settings = self.sentinel.config.settings.get('scheduling', {})
            
            interval_minutes = settings.get('scrape_interval_minutes', 60)
            enable_scheduler = settings.get('enable_scheduler', True)
            start_time = settings.get('scheduler_start_time', '08:00')
            end_time = settings.get('scheduler_end_time', '22:00')
            
            if not enable_scheduler:
                self.logger.info("Scheduler is disabled in configuration")
                return
            
            # Schedule regular scraping
            schedule.every(interval_minutes).minutes.do(self.run_scheduled_scrape)
            
            # You can also add specific time-based schedules
            # schedule.every().hour.at(":00").do(self.run_scheduled_scrape)
            # schedule.every().day.at("09:00").do(self.run_scheduled_scrape)
            
            self.logger.info(f"Scheduled scraping every {interval_minutes} minutes")
            
        except Exception as e:
            self.logger.error(f"Failed to setup schedule: {str(e)}")
            raise
    
    def run_scheduled_scrape(self):
        """Run a scheduled scraping session"""
        try:
            self.logger.info("Starting scheduled scraping session")
            start_time = datetime.now()
            
            # Run the scraping
            results = self.sentinel.run_single_scrape()
            
            # Log results
            duration = (datetime.now() - start_time).total_seconds()
            self.logger.info(
                f"Scheduled scrape completed in {duration:.1f}s. "
                f"Targets: {results['targets_processed']}, "
                f"Items: {results['total_items_found']}, "
                f"Changes: {results['total_changes_detected']}"
            )
            
            # Log any errors
            if results['errors']:
                for error in results['errors']:
                    self.logger.error(f"Scraping error: {error}")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Scheduled scrape failed: {str(e)}")
            return None
    
    def start(self):
        """Start the scheduler"""
        self.logger.info("Starting WebSentinel scheduler")
        self.running = True
        
        # Setup the schedule
        self.setup_schedule()
        
        try:
            while self.running:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
        except KeyboardInterrupt:
            self.logger.info("Scheduler stopped by user")
        except Exception as e:
            self.logger.error(f"Scheduler error: {str(e)}")
        finally:
            self.stop()
    
    def stop(self):
        """Stop the scheduler"""
        self.logger.info("Stopping WebSentinel scheduler")
        self.running = False
        
        if self.sentinel:
            self.sentinel.cleanup()

def main():
    """Main entry point for the scheduler"""
    try:
        # Set up logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/scheduler.log'),
                logging.StreamHandler()
            ]
        )
        
        logger = logging.getLogger(__name__)
        logger.info("WebSentinel Scheduler starting...")
        
        # Create and start scheduler
        scheduler = WebSentinelScheduler()
        scheduler.start()
        
    except Exception as e:
        print(f"Scheduler failed: {str(e)}")
        logging.error(f"Scheduler failed: {str(e)}")

if __name__ == "__main__":
    main()