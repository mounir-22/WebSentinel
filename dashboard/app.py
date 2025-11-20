"""
Web Dashboard for WebSentinel

A simple Flask-based web interface to monitor scraping activity,
view results, and manage configuration.
"""

import os
import sys
from pathlib import Path
from flask import Flask, render_template, jsonify, request, redirect, url_for, flash
import json
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config_manager import ConfigManager
from src.change_detector import ChangeDetector
from main import WebSentinel

app = Flask(__name__)
app.secret_key = 'websentinel-dashboard-secret-key-change-in-production'

# Initialize WebSentinel components
try:
    config = ConfigManager("../config")
    change_detector = ChangeDetector(config.get_database_config()['path'])
    sentinel = None  # Will be initialized when needed
except Exception as e:
    print(f"Failed to initialize WebSentinel components: {e}")
    config = None
    change_detector = None
    sentinel = None

@app.route('/')
def dashboard():
    """Main dashboard page"""
    try:
        if not change_detector:
            return render_template('error.html', error="WebSentinel not properly initialized")
        
        # Get statistics
        stats = change_detector.get_statistics()
        
        # Get recent changes
        recent_changes = change_detector.get_recent_changes(hours=24)
        
        # Get targets
        targets = config.get_targets() if config else []
        
        return render_template('dashboard.html', 
                             stats=stats, 
                             recent_changes=recent_changes,
                             targets=targets)
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/api/stats')
def api_stats():
    """API endpoint for statistics"""
    try:
        if sentinel:
            stats = sentinel.get_statistics()
        else:
            stats = change_detector.get_statistics() if change_detector else {}
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/changes')
def api_changes():
    """API endpoint for recent changes"""
    try:
        hours = request.args.get('hours', 24, type=int)
        url = request.args.get('url')
        
        changes = change_detector.get_recent_changes(url=url, hours=hours)
        return jsonify(changes)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/run-scrape', methods=['POST'])
def api_run_scrape():
    """API endpoint to trigger a scraping session"""
    try:
        global sentinel
        if not sentinel:
            sentinel = WebSentinel("../config")
        
        results = sentinel.run_single_scrape()
        return jsonify(results)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/targets')
def targets():
    """Targets management page"""
    try:
        targets = config.get_targets() if config else []
        return render_template('targets.html', targets=targets)
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/targets/add', methods=['GET', 'POST'])
def add_target():
    """Add new target"""
    if request.method == 'POST':
        try:
            target_data = {
                'name': request.form['name'],
                'url': request.form['url'],
                'enabled': 'enabled' in request.form,
                'use_selenium': 'use_selenium' in request.form,
                'max_pages': int(request.form.get('max_pages', 1)),
                'item_id_field': request.form.get('item_id_field', 'id'),
                'extraction_rules': json.loads(request.form['extraction_rules']),
                'notification_settings': json.loads(request.form.get('notification_settings', '{}'))
            }
            
            if config.add_target(target_data):
                flash('Target added successfully!', 'success')
                return redirect(url_for('targets'))
            else:
                flash('Failed to add target', 'error')
                
        except json.JSONDecodeError:
            flash('Invalid JSON in extraction rules or notification settings', 'error')
        except Exception as e:
            flash(f'Error: {str(e)}', 'error')
    
    return render_template('add_target.html')

@app.route('/targets/remove/<target_name>', methods=['POST'])
def remove_target(target_name):
    """Remove target"""
    try:
        if config.remove_target(target_name):
            flash('Target removed successfully!', 'success')
        else:
            flash('Failed to remove target', 'error')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    
    return redirect(url_for('targets'))

@app.route('/logs')
def logs():
    """View recent logs"""
    try:
        log_file = Path("../logs/websentinel.log")
        logs_content = []
        
        if log_file.exists():
            with open(log_file, 'r', encoding='utf-8') as f:
                logs_content = f.readlines()[-100:]  # Last 100 lines
        
        return render_template('logs.html', logs=logs_content)
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/test')
def test_config():
    """Test configuration page"""
    try:
        global sentinel
        if not sentinel:
            sentinel = WebSentinel("../config")
        
        test_results = sentinel.test_configuration()
        return render_template('test.html', results=test_results)
    except Exception as e:
        return render_template('error.html', error=str(e))

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)