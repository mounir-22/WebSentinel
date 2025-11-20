"""
Windows Task Scheduler Integration for WebSentinel

This script creates Windows scheduled tasks for automated scraping.
Run with administrator privileges for system-wide tasks.
"""

import subprocess
import sys
from pathlib import Path
import os

def create_windows_task(task_name: str, script_path: str, interval_minutes: int = 60):
    """
    Create a Windows scheduled task for WebSentinel
    
    Args:
        task_name: Name for the scheduled task
        script_path: Full path to the Python script to run
        interval_minutes: How often to run (in minutes)
    """
    try:
        # Get Python executable path
        python_exe = sys.executable
        
        # Build the schtasks command
        cmd = [
            'schtasks', '/create',
            '/tn', task_name,
            '/tr', f'"{python_exe}" "{script_path}"',
            '/sc', 'minute',
            '/mo', str(interval_minutes),
            '/ru', 'SYSTEM',  # Run as system account
            '/f'  # Force overwrite if exists
        ]
        
        # Run the command
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✅ Successfully created task '{task_name}'")
            print(f"   Script: {script_path}")
            print(f"   Interval: Every {interval_minutes} minutes")
            return True
        else:
            print(f"❌ Failed to create task '{task_name}'")
            print(f"   Error: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Error creating Windows task: {str(e)}")
        return False

def delete_windows_task(task_name: str):
    """Delete a Windows scheduled task"""
    try:
        cmd = ['schtasks', '/delete', '/tn', task_name, '/f']
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✅ Successfully deleted task '{task_name}'")
            return True
        else:
            print(f"❌ Failed to delete task '{task_name}': {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Error deleting Windows task: {str(e)}")
        return False

def list_websentinel_tasks():
    """List all WebSentinel-related scheduled tasks"""
    try:
        cmd = ['schtasks', '/query', '/fo', 'csv']
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            tasks = []
            lines = result.stdout.strip().split('\n')
            for line in lines[1:]:  # Skip header
                if 'WebSentinel' in line:
                    parts = line.split(',')
                    if len(parts) > 0:
                        task_name = parts[0].strip('"')
                        tasks.append(task_name)
            
            return tasks
        else:
            print(f"❌ Failed to list tasks: {result.stderr}")
            return []
            
    except Exception as e:
        print(f"❌ Error listing tasks: {str(e)}")
        return []

def main():
    """Main function for task management"""
    if len(sys.argv) < 2:
        print("WebSentinel Windows Task Scheduler")
        print("Usage:")
        print("  python windows_scheduler.py create [interval_minutes]")
        print("  python windows_scheduler.py delete")
        print("  python windows_scheduler.py list")
        print("  python windows_scheduler.py status")
        return
    
    command = sys.argv[1].lower()
    
    # Get the main script path
    script_dir = Path(__file__).parent.parent
    main_script = script_dir / 'main.py'
    
    if not main_script.exists():
        print(f"❌ Main script not found: {main_script}")
        return
    
    task_name = "WebSentinel_Scraper"
    
    if command == 'create':
        # Get interval from command line or use default
        interval = 60  # Default to 60 minutes
        if len(sys.argv) > 2:
            try:
                interval = int(sys.argv[2])
            except ValueError:
                print("❌ Invalid interval. Using default (60 minutes)")
        
        print(f"Creating Windows scheduled task...")
        print(f"Task will run every {interval} minutes")
        print("Note: This requires administrator privileges")
        
        success = create_windows_task(task_name, str(main_script), interval)
        
        if success:
            print(f"\n✅ Task created successfully!")
            print(f"To manage the task, use Windows Task Scheduler or run:")
            print(f"  schtasks /query /tn {task_name}")
            print(f"  schtasks /run /tn {task_name}")
            print(f"  schtasks /end /tn {task_name}")
        
    elif command == 'delete':
        print(f"Deleting WebSentinel scheduled task...")
        delete_windows_task(task_name)
        
    elif command == 'list':
        print("WebSentinel scheduled tasks:")
        tasks = list_websentinel_tasks()
        if tasks:
            for task in tasks:
                print(f"  - {task}")
        else:
            print("  No WebSentinel tasks found")
    
    elif command == 'status':
        # Check if task exists and get its status
        try:
            cmd = ['schtasks', '/query', '/tn', task_name, '/fo', 'list']
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"✅ Task '{task_name}' exists")
                print("Task details:")
                # Parse and display relevant information
                lines = result.stdout.split('\n')
                for line in lines:
                    if any(keyword in line for keyword in ['Status:', 'Next Run Time:', 'Last Run Time:', 'Schedule:']):
                        print(f"  {line.strip()}")
            else:
                print(f"❌ Task '{task_name}' not found")
                
        except Exception as e:
            print(f"❌ Error checking task status: {str(e)}")
    
    else:
        print(f"❌ Unknown command: {command}")
        print("Available commands: create, delete, list, status")

if __name__ == "__main__":
    main()