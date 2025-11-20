# WebSentinel Setup Guide

This guide will help you set up WebSentinel from scratch on a Windows system.

## Prerequisites

1. **Python 3.8+** installed on your system
2. **Google Chrome** browser (for Selenium features)
3. **Git** (to clone the repository)
4. **Administrator access** (for task scheduling)

## Step 1: Download and Setup

1. **Clone or download the project**
   ```bash
   git clone https://github.com/yourusername/WebSentinel.git
   cd WebSentinel
   ```
   
   Or download the ZIP file and extract it.

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv websentinel-env
   websentinel-env\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Step 2: Configuration

1. **Copy environment file**
   ```bash
   copy .env.example .env
   ```

2. **Edit .env file with your settings**
   
   Open `.env` in a text editor and configure:
   
   ```env
   # Required: Slack Bot Token (get from slack.com/api)
   SLACK_BOT_TOKEN=xoxb-your-actual-token-here
   SLACK_CHANNEL=#general
   
   # Optional: Email settings
   EMAIL_HOST=smtp.gmail.com
   EMAIL_PORT=587
   EMAIL_USERNAME=your_email@gmail.com
   EMAIL_PASSWORD=your_app_password
   EMAIL_TO=alerts@example.com
   ```

3. **Configure scraping targets**
   
   Edit `config/targets.json` to define what websites to monitor.

## Step 3: Slack Integration Setup

1. **Create a Slack App**
   - Go to https://api.slack.com/apps
   - Click "Create New App" → "From scratch"
   - Name it "WebSentinel" and select your workspace

2. **Configure Bot Permissions**
   - Go to "OAuth & Permissions"
   - Add these Bot Token Scopes:
     - `chat:write`
     - `chat:write.public`
   - Install the app to your workspace
   - Copy the "Bot User OAuth Token" to your .env file

3. **Add Bot to Channel**
   - In Slack, go to your target channel
   - Type `/invite @WebSentinel`

## Step 4: Test Installation

1. **Test basic functionality**
   ```bash
   python main.py test
   ```
   
   This will verify:
   - Database connectivity
   - Slack notifications
   - Email notifications (if configured)
   - Target configurations

2. **Run your first scrape**
   ```bash
   python main.py run
   ```

## Step 5: Set Up Web Dashboard

1. **Start the dashboard**
   ```bash
   cd dashboard
   python app.py
   ```

2. **Open in browser**
   
   Navigate to `http://localhost:5000`

## Step 6: Automate with Windows Task Scheduler

1. **Create scheduled task**
   ```bash
   python scripts/windows_scheduler.py create 60
   ```
   
   This creates a task that runs every 60 minutes.

2. **Verify task creation**
   ```bash
   python scripts/windows_scheduler.py status
   ```

## Troubleshooting

### Common Issues

**"Module not found" errors**
- Make sure you activated the virtual environment
- Verify all dependencies are installed: `pip install -r requirements.txt`

**Slack notifications not working**
- Double-check your bot token in .env
- Ensure the bot is added to the target channel
- Verify bot permissions include `chat:write`

**Chrome driver errors**
- Chrome will be downloaded automatically
- If issues persist, manually install ChromeDriver

**Database permissions**
- Ensure the `data/` directory is writable
- Run as administrator if needed

### Getting Help

1. Check the main README.md for detailed documentation
2. Enable debug logging by setting `LOG_LEVEL=DEBUG` in .env
3. Check logs in the `logs/` directory
4. Test individual components using the test command

## Example Target Configuration

Here's a simple example to get you started:

```json
[
  {
    "name": "Test Website Monitor",
    "url": "https://httpbin.org/json",
    "enabled": true,
    "use_selenium": false,
    "max_pages": 1,
    "extraction_rules": {
      "container": "body",
      "fields": {
        "content": {
          "selector": "pre",
          "attribute": "text",
          "transform": "strip"
        }
      }
    },
    "notification_settings": {
      "notify_on_new": true,
      "notify_on_modified": true
    }
  }
]
```

This will monitor a simple JSON endpoint and alert you to any changes.

## Next Steps

1. **Customize targets**: Edit `config/targets.json` with your actual monitoring targets
2. **Adjust schedules**: Modify the scraping interval based on your needs
3. **Monitor dashboard**: Use the web interface to track activity
4. **Review logs**: Check logs regularly for any issues

Your WebSentinel is now ready to monitor the web! 🔍