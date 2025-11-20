"""
Change Detection Engine for WebSentinel

This module handles detecting changes between scraping sessions,
tracking history, and determining what notifications to send.
"""

import json
import sqlite3
import hashlib
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass, asdict
from pathlib import Path

@dataclass
class ChangeEvent:
    """Represents a detected change"""
    change_type: str  # 'new', 'removed', 'modified', 'price_change'
    item_id: str
    old_data: Optional[Dict[str, Any]]
    new_data: Optional[Dict[str, Any]]
    changed_fields: List[str]
    timestamp: datetime
    url: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data

class ChangeDetector:
    """Handles change detection and history management"""
    
    def __init__(self, database_path: str):
        """
        Initialize change detector with database
        
        Args:
            database_path: Path to SQLite database file
        """
        self.database_path = database_path
        self.logger = logging.getLogger(__name__)
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database with required tables"""
        try:
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
            
            with sqlite3.connect(self.database_path) as conn:
                cursor = conn.cursor()
                
                # Create scraped_data table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS scraped_data (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        url TEXT NOT NULL,
                        item_id TEXT NOT NULL,
                        data_hash TEXT NOT NULL,
                        raw_data TEXT NOT NULL,
                        scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(url, item_id)
                    )
                ''')
                
                # Create change_history table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS change_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        url TEXT NOT NULL,
                        change_type TEXT NOT NULL,
                        item_id TEXT NOT NULL,
                        old_data TEXT,
                        new_data TEXT,
                        changed_fields TEXT,
                        detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create scraping_sessions table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS scraping_sessions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        url TEXT NOT NULL,
                        items_found INTEGER DEFAULT 0,
                        changes_detected INTEGER DEFAULT 0,
                        started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        completed_at TIMESTAMP,
                        status TEXT DEFAULT 'running'
                    )
                ''')
                
                # Create indexes for better performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_scraped_data_url ON scraped_data(url)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_change_history_url ON change_history(url)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_url ON scraping_sessions(url)')
                
                conn.commit()
                self.logger.info("Database initialized successfully")
                
        except sqlite3.Error as e:
            self.logger.error(f"Database initialization failed: {str(e)}")
            raise
    
    def detect_changes(self, url: str, current_data: List[Dict[str, Any]], 
                      item_id_field: str = 'id') -> List[ChangeEvent]:
        """
        Compare current scraped data with stored data to detect changes
        
        Args:
            url: URL that was scraped
            current_data: Current scraped data
            item_id_field: Field name to use as unique identifier
            
        Returns:
            List of detected changes
        """
        changes = []
        
        try:
            # Get previous data from database
            previous_data = self._get_previous_data(url)
            
            # Create lookup dictionaries
            previous_lookup = {item.get(item_id_field, self._generate_item_id(item)): item 
                             for item in previous_data}
            current_lookup = {item.get(item_id_field, self._generate_item_id(item)): item 
                            for item in current_data}
            
            # Detect new items
            for item_id, item_data in current_lookup.items():
                if item_id not in previous_lookup:
                    changes.append(ChangeEvent(
                        change_type='new',
                        item_id=str(item_id),
                        old_data=None,
                        new_data=item_data,
                        changed_fields=[],
                        timestamp=datetime.now(),
                        url=url
                    ))
            
            # Detect removed items
            for item_id, item_data in previous_lookup.items():
                if item_id not in current_lookup:
                    changes.append(ChangeEvent(
                        change_type='removed',
                        item_id=str(item_id),
                        old_data=item_data,
                        new_data=None,
                        changed_fields=[],
                        timestamp=datetime.now(),
                        url=url
                    ))
            
            # Detect modified items
            for item_id in current_lookup:
                if item_id in previous_lookup:
                    old_item = previous_lookup[item_id]
                    new_item = current_lookup[item_id]
                    
                    changed_fields = self._find_changed_fields(old_item, new_item)
                    
                    if changed_fields:
                        change_type = 'price_change' if 'price' in changed_fields else 'modified'
                        
                        changes.append(ChangeEvent(
                            change_type=change_type,
                            item_id=str(item_id),
                            old_data=old_item,
                            new_data=new_item,
                            changed_fields=changed_fields,
                            timestamp=datetime.now(),
                            url=url
                        ))
            
            self.logger.info(f"Detected {len(changes)} changes for {url}")
            
            # Store current data and changes
            self._store_current_data(url, current_data)
            self._store_changes(changes)
            
            return changes
            
        except Exception as e:
            self.logger.error(f"Change detection failed for {url}: {str(e)}")
            return []
    
    def _get_previous_data(self, url: str) -> List[Dict[str, Any]]:
        """Get previous scraped data from database"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT raw_data FROM scraped_data 
                    WHERE url = ? 
                    ORDER BY scraped_at DESC
                ''', (url,))
                
                rows = cursor.fetchall()
                previous_data = []
                
                for row in rows:
                    try:
                        data = json.loads(row[0])
                        previous_data.append(data)
                    except json.JSONDecodeError:
                        continue
                
                return previous_data
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to get previous data: {str(e)}")
            return []
    
    def _store_current_data(self, url: str, data: List[Dict[str, Any]]):
        """Store current scraped data in database"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                cursor = conn.cursor()
                
                # Clear previous data for this URL
                cursor.execute('DELETE FROM scraped_data WHERE url = ?', (url,))
                
                # Store new data
                for item in data:
                    item_id = item.get('id', self._generate_item_id(item))
                    raw_data = json.dumps(item)
                    data_hash = hashlib.md5(raw_data.encode()).hexdigest()
                    
                    cursor.execute('''
                        INSERT OR REPLACE INTO scraped_data 
                        (url, item_id, data_hash, raw_data)
                        VALUES (?, ?, ?, ?)
                    ''', (url, str(item_id), data_hash, raw_data))
                
                conn.commit()
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to store current data: {str(e)}")
    
    def _store_changes(self, changes: List[ChangeEvent]):
        """Store detected changes in database"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                cursor = conn.cursor()
                
                for change in changes:
                    cursor.execute('''
                        INSERT INTO change_history 
                        (url, change_type, item_id, old_data, new_data, changed_fields)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (
                        change.url,
                        change.change_type,
                        change.item_id,
                        json.dumps(change.old_data) if change.old_data else None,
                        json.dumps(change.new_data) if change.new_data else None,
                        json.dumps(change.changed_fields)
                    ))
                
                conn.commit()
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to store changes: {str(e)}")
    
    def _find_changed_fields(self, old_item: Dict[str, Any], 
                           new_item: Dict[str, Any]) -> List[str]:
        """Find which fields have changed between two items"""
        changed_fields = []
        
        # Check all fields in both items
        all_fields = set(old_item.keys()) | set(new_item.keys())
        
        for field in all_fields:
            old_value = old_item.get(field)
            new_value = new_item.get(field)
            
            # Handle different data types
            if old_value != new_value:
                # Special handling for numeric values (prices)
                if isinstance(old_value, (int, float)) and isinstance(new_value, (int, float)):
                    if abs(old_value - new_value) > 0.01:  # Ignore tiny differences
                        changed_fields.append(field)
                else:
                    changed_fields.append(field)
        
        return changed_fields
    
    def _generate_item_id(self, item: Dict[str, Any]) -> str:
        """Generate a unique ID for an item based on its content"""
        # Use title, name, or first text field as ID
        for field in ['title', 'name', 'text', 'link']:
            if field in item and item[field]:
                # Create a hash of the field value
                return hashlib.md5(str(item[field]).encode()).hexdigest()[:16]
        
        # Fallback to hash of entire item
        return hashlib.md5(json.dumps(item, sort_keys=True).encode()).hexdigest()[:16]
    
    def get_recent_changes(self, url: str = None, hours: int = 24) -> List[Dict[str, Any]]:
        """Get recent changes from the database"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                cursor = conn.cursor()
                
                query = '''
                    SELECT url, change_type, item_id, old_data, new_data, 
                           changed_fields, detected_at
                    FROM change_history 
                    WHERE detected_at > datetime('now', '-{} hours')
                '''.format(hours)
                
                params = []
                if url:
                    query += ' AND url = ?'
                    params.append(url)
                
                query += ' ORDER BY detected_at DESC'
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                changes = []
                for row in rows:
                    changes.append({
                        'url': row[0],
                        'change_type': row[1],
                        'item_id': row[2],
                        'old_data': json.loads(row[3]) if row[3] else None,
                        'new_data': json.loads(row[4]) if row[4] else None,
                        'changed_fields': json.loads(row[5]),
                        'detected_at': row[6]
                    })
                
                return changes
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to get recent changes: {str(e)}")
            return []
    
    def start_scraping_session(self, url: str) -> int:
        """Start a new scraping session and return session ID"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO scraping_sessions (url, status)
                    VALUES (?, 'running')
                ''', (url,))
                
                session_id = cursor.lastrowid
                conn.commit()
                return session_id
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to start scraping session: {str(e)}")
            return 0
    
    def end_scraping_session(self, session_id: int, items_found: int, changes_detected: int):
        """Mark scraping session as completed"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE scraping_sessions 
                    SET completed_at = CURRENT_TIMESTAMP,
                        status = 'completed',
                        items_found = ?,
                        changes_detected = ?
                    WHERE id = ?
                ''', (items_found, changes_detected, session_id))
                
                conn.commit()
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to end scraping session: {str(e)}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about scraping activity"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                cursor = conn.cursor()
                
                # Total items tracked
                cursor.execute('SELECT COUNT(*) FROM scraped_data')
                total_items = cursor.fetchone()[0]
                
                # Total changes in last 24 hours
                cursor.execute('''
                    SELECT COUNT(*) FROM change_history 
                    WHERE detected_at > datetime('now', '-24 hours')
                ''')
                recent_changes = cursor.fetchone()[0]
                
                # Active URLs
                cursor.execute('SELECT COUNT(DISTINCT url) FROM scraped_data')
                active_urls = cursor.fetchone()[0]
                
                # Last scraping session
                cursor.execute('''
                    SELECT completed_at FROM scraping_sessions 
                    WHERE status = 'completed' 
                    ORDER BY completed_at DESC LIMIT 1
                ''')
                last_scrape = cursor.fetchone()
                last_scrape_time = last_scrape[0] if last_scrape else None
                
                return {
                    'total_items_tracked': total_items,
                    'recent_changes_24h': recent_changes,
                    'active_urls': active_urls,
                    'last_scrape_time': last_scrape_time
                }
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to get statistics: {str(e)}")
            return {}