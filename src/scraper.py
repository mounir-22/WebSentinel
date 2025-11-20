"""
WebSentinel Core Scraper Module

This module provides the main scraping functionality for the WebSentinel bot.
It handles web requests, HTML parsing, and data extraction with robust error handling.
"""

import requests
from bs4 import BeautifulSoup
import time
import random
from typing import Dict, List, Optional, Any
import logging
from urllib.parse import urljoin, urlparse
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
import json

class WebScraper:
    """Main web scraping class with support for both static and dynamic content"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the web scraper with configuration
        
        Args:
            config: Configuration dictionary containing scraping parameters
        """
        self.config = config
        self.session = requests.Session()
        self.logger = logging.getLogger(__name__)
        
        # Set up session headers
        self.session.headers.update({
            'User-Agent': config.get('user_agent', 
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        # Selenium driver (initialized when needed)
        self.driver = None
    
    def get_page_content(self, url: str, use_selenium: bool = False) -> Optional[str]:
        """
        Get page content using requests or selenium
        
        Args:
            url: URL to scrape
            use_selenium: Whether to use selenium for dynamic content
            
        Returns:
            HTML content as string or None if failed
        """
        if use_selenium:
            return self._get_content_selenium(url)
        else:
            return self._get_content_requests(url)
    
    def _get_content_requests(self, url: str) -> Optional[str]:
        """Get content using requests library with retry logic"""
        max_retries = self.config.get('max_retries', 3)
        timeout = self.config.get('request_timeout', 10)
        
        for attempt in range(max_retries):
            try:
                # Add random delay to avoid being blocked
                if attempt > 0:
                    delay = random.uniform(1, 3)
                    time.sleep(delay)
                
                response = self.session.get(url, timeout=timeout)
                response.raise_for_status()
                
                self.logger.info(f"Successfully scraped {url} (status: {response.status_code})")
                return response.text
                
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Attempt {attempt + 1} failed for {url}: {str(e)}")
                if attempt == max_retries - 1:
                    self.logger.error(f"Failed to scrape {url} after {max_retries} attempts")
                    return None
        
        return None
    
    def _get_content_selenium(self, url: str) -> Optional[str]:
        """Get content using Selenium for dynamic pages"""
        try:
            if not self.driver:
                self._init_selenium_driver()
            
            self.driver.get(url)
            
            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Additional wait for dynamic content
            time.sleep(2)
            
            content = self.driver.page_source
            self.logger.info(f"Successfully scraped {url} with Selenium")
            return content
            
        except Exception as e:
            self.logger.error(f"Selenium scraping failed for {url}: {str(e)}")
            return None
    
    def _init_selenium_driver(self):
        """Initialize Selenium Chrome driver"""
        try:
            options = Options()
            options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--disable-extensions')
            options.add_argument(f'--user-agent={self.config.get("user_agent", "")}')
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            
            self.logger.info("Selenium Chrome driver initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Selenium driver: {str(e)}")
            raise
    
    def extract_data(self, html_content: str, extraction_rules: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract structured data from HTML content using CSS selectors
        
        Args:
            html_content: HTML content to parse
            extraction_rules: Dictionary containing extraction rules
            
        Returns:
            List of extracted data dictionaries
        """
        try:
            soup = BeautifulSoup(html_content, 'lxml')
            extracted_data = []
            
            # Get the main container selector
            container_selector = extraction_rules.get('container', 'body')
            containers = soup.select(container_selector)
            
            if not containers:
                self.logger.warning(f"No containers found with selector: {container_selector}")
                return []
            
            # Extract data from each container
            for container in containers:
                item_data = {}
                
                # Extract each field based on rules
                for field_name, field_config in extraction_rules.get('fields', {}).items():
                    value = self._extract_field_value(container, field_config)
                    if value:
                        item_data[field_name] = value
                
                if item_data:  # Only add non-empty items
                    extracted_data.append(item_data)
            
            self.logger.info(f"Extracted {len(extracted_data)} items")
            return extracted_data
            
        except Exception as e:
            self.logger.error(f"Data extraction failed: {str(e)}")
            return []
    
    def _extract_field_value(self, container: BeautifulSoup, field_config: Dict[str, Any]) -> Optional[str]:
        """Extract a single field value from a container"""
        try:
            selector = field_config.get('selector')
            attribute = field_config.get('attribute', 'text')
            transform = field_config.get('transform', 'strip')
            
            if not selector:
                return None
            
            element = container.select_one(selector)
            if not element:
                return None
            
            # Extract value based on attribute
            if attribute == 'text':
                value = element.get_text()
            elif attribute == 'href':
                value = element.get('href', '')
            elif attribute == 'src':
                value = element.get('src', '')
            else:
                value = element.get(attribute, '')
            
            # Apply transformations
            if transform == 'strip':
                value = value.strip()
            elif transform == 'lower':
                value = value.lower().strip()
            elif transform == 'upper':
                value = value.upper().strip()
            elif transform == 'price':
                # Extract numeric price value
                import re
                price_match = re.search(r'[\d,]+\.?\d*', value.replace(',', ''))
                value = float(price_match.group()) if price_match else 0.0
            
            return value if value else None
            
        except Exception as e:
            self.logger.error(f"Field extraction failed: {str(e)}")
            return None
    
    def scrape_multiple_pages(self, base_url: str, extraction_rules: Dict[str, Any], max_pages: int = 5) -> List[Dict[str, Any]]:
        """
        Scrape multiple pages with pagination support
        
        Args:
            base_url: Base URL to start scraping
            extraction_rules: Extraction rules for data
            max_pages: Maximum number of pages to scrape
            
        Returns:
            List of all extracted data from all pages
        """
        all_data = []
        current_page = 1
        
        while current_page <= max_pages:
            # Construct page URL (this might need customization based on site structure)
            if current_page == 1:
                page_url = base_url
            else:
                page_url = f"{base_url}?page={current_page}"
            
            self.logger.info(f"Scraping page {current_page}: {page_url}")
            
            # Get page content
            content = self.get_page_content(page_url, extraction_rules.get('use_selenium', False))
            if not content:
                break
            
            # Extract data
            page_data = self.extract_data(content, extraction_rules)
            
            if not page_data:
                self.logger.info(f"No data found on page {current_page}, stopping pagination")
                break
            
            all_data.extend(page_data)
            current_page += 1
            
            # Add delay between requests
            delay = self.config.get('delay_between_requests', 1)
            time.sleep(delay)
        
        self.logger.info(f"Total items scraped across all pages: {len(all_data)}")
        return all_data
    
    def close(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()
        
        if self.session:
            self.session.close()