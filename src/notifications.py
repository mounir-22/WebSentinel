"""
Notification System for WebSentinel

This module handles sending notifications via Slack and email
when changes are detected during web scraping.
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime
import json

try:
    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError
    SLACK_AVAILABLE = True
except ImportError:
    SLACK_AVAILABLE = False

from .change_detector import ChangeEvent

class NotificationManager:
    """Manages sending notifications for detected changes"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize notification manager with configuration
        
        Args:
            config: Configuration dictionary containing notification settings
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Initialize Slack client
        self.slack_client = None
        if SLACK_AVAILABLE and config.get('slack_bot_token'):
            try:
                self.slack_client = WebClient(token=config['slack_bot_token'])
                self.logger.info("Slack client initialized successfully")
            except Exception as e:
                self.logger.error(f"Failed to initialize Slack client: {str(e)}")
        
        # Email configuration
        self.email_config = {
            'host': config.get('email_host'),
            'port': config.get('email_port', 587),
            'username': config.get('email_username'),
            'password': config.get('email_password'),
            'to': config.get('email_to')
        }
    
    def send_change_notifications(self, changes: List[ChangeEvent], url: str):
        """
        Send notifications for a list of detected changes
        
        Args:
            changes: List of change events to notify about
            url: URL where changes were detected
        """
        if not changes:
            return
        
        try:
            # Group changes by type for better organization
            grouped_changes = self._group_changes_by_type(changes)
            
            # Send Slack notification
            if self.slack_client and self.config.get('slack_channel'):
                self._send_slack_notification(grouped_changes, url)
            
            # Send email notification
            if self._is_email_configured():
                self._send_email_notification(grouped_changes, url)
            
            self.logger.info(f"Sent notifications for {len(changes)} changes from {url}")
            
        except Exception as e:
            self.logger.error(f"Failed to send notifications: {str(e)}")
    
    def _group_changes_by_type(self, changes: List[ChangeEvent]) -> Dict[str, List[ChangeEvent]]:
        """Group changes by their type for organized notifications"""
        grouped = {}
        for change in changes:
            change_type = change.change_type
            if change_type not in grouped:
                grouped[change_type] = []
            grouped[change_type].append(change)
        
        return grouped
    
    def _send_slack_notification(self, grouped_changes: Dict[str, List[ChangeEvent]], url: str):
        """Send notification to Slack channel"""
        try:
            channel = self.config['slack_channel']
            
            # Create main message
            message = self._create_slack_message(grouped_changes, url)
            
            # Send message
            response = self.slack_client.chat_postMessage(
                channel=channel,
                text=f"🔍 WebSentinel detected {sum(len(changes) for changes in grouped_changes.values())} changes",
                blocks=message
            )
            
            if response['ok']:
                self.logger.info(f"Slack notification sent successfully to {channel}")
            else:
                self.logger.error(f"Slack notification failed: {response.get('error', 'Unknown error')}")
                
        except SlackApiError as e:
            self.logger.error(f"Slack API error: {e.response['error']}")
        except Exception as e:
            self.logger.error(f"Failed to send Slack notification: {str(e)}")
    
    def _create_slack_message(self, grouped_changes: Dict[str, List[ChangeEvent]], url: str) -> List[Dict[str, Any]]:
        """Create Slack message blocks for the changes"""
        total_changes = sum(len(changes) for changes in grouped_changes.values())
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🔍 WebSentinel Alert: {total_changes} Changes Detected"
                }
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"*URL:* <{url}|{url}>\n*Time:* {timestamp}"
                    }
                ]
            },
            {
                "type": "divider"
            }
        ]
        
        # Add sections for each change type
        for change_type, changes in grouped_changes.items():
            emoji = self._get_change_emoji(change_type)
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{emoji} *{change_type.replace('_', ' ').title()}* ({len(changes)} items)"
                }
            })
            
            # Add details for up to 5 changes of each type
            for i, change in enumerate(changes[:5]):
                detail_text = self._format_change_detail(change)
                if detail_text:
                    blocks.append({
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": detail_text
                        }
                    })
            
            if len(changes) > 5:
                blocks.append({
                    "type": "context",
                    "elements": [
                        {
                            "type": "mrkdwn",
                            "text": f"... and {len(changes) - 5} more {change_type} items"
                        }
                    ]
                })
            
            blocks.append({"type": "divider"})
        
        return blocks
    
    def _get_change_emoji(self, change_type: str) -> str:
        """Get appropriate emoji for change type"""
        emojis = {
            'new': '🆕',
            'removed': '🗑️',
            'modified': '✏️',
            'price_change': '💰'
        }
        return emojis.get(change_type, '🔄')
    
    def _format_change_detail(self, change: ChangeEvent) -> str:
        """Format a single change for display"""
        try:
            if change.change_type == 'new':
                title = change.new_data.get('title', change.new_data.get('name', f"Item {change.item_id}"))
                link = change.new_data.get('link', change.new_data.get('url', ''))
                price = change.new_data.get('price', '')
                
                text = f"• {title}"
                if link:
                    text = f"• <{link}|{title}>"
                if price:
                    text += f" - ${price}"
                
                return text
            
            elif change.change_type == 'removed':
                title = change.old_data.get('title', change.old_data.get('name', f"Item {change.item_id}"))
                return f"• ~~{title}~~ (removed)"
            
            elif change.change_type in ['modified', 'price_change']:
                title = change.new_data.get('title', change.new_data.get('name', f"Item {change.item_id}"))
                link = change.new_data.get('link', change.new_data.get('url', ''))
                
                text = f"• {title}"
                if link:
                    text = f"• <{link}|{title}>"
                
                # Show what changed
                if 'price' in change.changed_fields:
                    old_price = change.old_data.get('price', 'N/A')
                    new_price = change.new_data.get('price', 'N/A')
                    text += f" - Price: ${old_price} → ${new_price}"
                
                if len(change.changed_fields) > 1 or 'price' not in change.changed_fields:
                    text += f" (Changed: {', '.join(change.changed_fields)})"
                
                return text
            
        except Exception as e:
            self.logger.error(f"Failed to format change detail: {str(e)}")
            return f"• Item {change.item_id} ({change.change_type})"
        
        return ""
    
    def _send_email_notification(self, grouped_changes: Dict[str, List[ChangeEvent]], url: str):
        """Send notification via email"""
        try:
            if not self._is_email_configured():
                return
            
            # Create email content
            subject = f"WebSentinel Alert: Changes Detected on {url}"
            body = self._create_email_body(grouped_changes, url)
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_config['username']
            msg['To'] = self.email_config['to']
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'html'))
            
            # Send email
            with smtplib.SMTP(self.email_config['host'], self.email_config['port']) as server:
                server.starttls()
                server.login(self.email_config['username'], self.email_config['password'])
                text = msg.as_string()
                server.sendmail(self.email_config['username'], self.email_config['to'], text)
            
            self.logger.info(f"Email notification sent successfully to {self.email_config['to']}")
            
        except Exception as e:
            self.logger.error(f"Failed to send email notification: {str(e)}")
    
    def _create_email_body(self, grouped_changes: Dict[str, List[ChangeEvent]], url: str) -> str:
        """Create HTML email body"""
        total_changes = sum(len(changes) for changes in grouped_changes.values())
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f0f0f0; padding: 15px; border-radius: 5px; }}
                .change-section {{ margin: 20px 0; }}
                .change-type {{ font-size: 18px; font-weight: bold; margin-bottom: 10px; }}
                .change-item {{ margin: 5px 0; padding: 5px; background-color: #f9f9f9; }}
                .new {{ border-left: 4px solid #28a745; }}
                .removed {{ border-left: 4px solid #dc3545; }}
                .modified {{ border-left: 4px solid #ffc107; }}
                .price_change {{ border-left: 4px solid #17a2b8; }}
                a {{ color: #007bff; text-decoration: none; }}
                a:hover {{ text-decoration: underline; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>🔍 WebSentinel Change Detection Alert</h2>
                <p><strong>URL:</strong> <a href="{url}">{url}</a></p>
                <p><strong>Time:</strong> {timestamp}</p>
                <p><strong>Total Changes:</strong> {total_changes}</p>
            </div>
        """
        
        for change_type, changes in grouped_changes.items():
            html += f"""
            <div class="change-section">
                <div class="change-type">{change_type.replace('_', ' ').title()} ({len(changes)} items)</div>
            """
            
            for change in changes[:10]:  # Limit to first 10 items
                item_html = self._format_change_html(change)
                html += f'<div class="change-item {change_type}">{item_html}</div>'
            
            if len(changes) > 10:
                html += f'<div class="change-item">... and {len(changes) - 10} more items</div>'
            
            html += '</div>'
        
        html += """
        </body>
        </html>
        """
        
        return html
    
    def _format_change_html(self, change: ChangeEvent) -> str:
        """Format a single change for HTML email"""
        try:
            if change.change_type == 'new':
                title = change.new_data.get('title', change.new_data.get('name', f"Item {change.item_id}"))
                link = change.new_data.get('link', change.new_data.get('url', ''))
                price = change.new_data.get('price', '')
                
                if link:
                    text = f'<a href="{link}">{title}</a>'
                else:
                    text = title
                
                if price:
                    text += f' - <strong>${price}</strong>'
                
                return text
            
            elif change.change_type == 'removed':
                title = change.old_data.get('title', change.old_data.get('name', f"Item {change.item_id}"))
                return f'<del>{title}</del> (removed)'
            
            elif change.change_type in ['modified', 'price_change']:
                title = change.new_data.get('title', change.new_data.get('name', f"Item {change.item_id}"))
                link = change.new_data.get('link', change.new_data.get('url', ''))
                
                if link:
                    text = f'<a href="{link}">{title}</a>'
                else:
                    text = title
                
                if 'price' in change.changed_fields:
                    old_price = change.old_data.get('price', 'N/A')
                    new_price = change.new_data.get('price', 'N/A')
                    text += f' - Price: <del>${old_price}</del> → <strong>${new_price}</strong>'
                
                return text
            
        except Exception as e:
            self.logger.error(f"Failed to format change HTML: {str(e)}")
            return f"Item {change.item_id} ({change.change_type})"
        
        return ""
    
    def _is_email_configured(self) -> bool:
        """Check if email configuration is complete"""
        required_fields = ['host', 'username', 'password', 'to']
        return all(self.email_config.get(field) for field in required_fields)
    
    def send_test_notification(self) -> Dict[str, bool]:
        """Send test notifications to verify configuration"""
        results = {'slack': False, 'email': False}
        
        # Test Slack
        if self.slack_client and self.config.get('slack_channel'):
            try:
                response = self.slack_client.chat_postMessage(
                    channel=self.config['slack_channel'],
                    text="🧪 WebSentinel Test - Notifications are working correctly!"
                )
                results['slack'] = response['ok']
                if results['slack']:
                    self.logger.info("Slack test notification sent successfully")
                else:
                    self.logger.error(f"Slack test failed: {response.get('error', 'Unknown error')}")
            except Exception as e:
                self.logger.error(f"Slack test failed: {str(e)}")
        
        # Test Email
        if self._is_email_configured():
            try:
                msg = MIMEText("WebSentinel Test - Email notifications are working correctly!")
                msg['From'] = self.email_config['username']
                msg['To'] = self.email_config['to']
                msg['Subject'] = "WebSentinel Test Notification"
                
                with smtplib.SMTP(self.email_config['host'], self.email_config['port']) as server:
                    server.starttls()
                    server.login(self.email_config['username'], self.email_config['password'])
                    text = msg.as_string()
                    server.sendmail(self.email_config['username'], self.email_config['to'], text)
                
                results['email'] = True
                self.logger.info("Email test notification sent successfully")
                
            except Exception as e:
                self.logger.error(f"Email test failed: {str(e)}")
        
        return results