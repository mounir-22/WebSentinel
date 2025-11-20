# 🔍 WebSentinel - Automated Web Scraping & Change Detection Bot

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code Style: Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

WebSentinel is a fully automated, production-ready web scraping bot designed to monitor websites in real-time and extract valuable structured information with zero manual effort. Built with Python, it features intelligent change detection, multi-channel notifications, and a clean web dashboard for monitoring.

## 🌟 Key Features

### 🚀 **Multi-Page Data Extraction**
- Automatically crawls multiple pages with pagination support
- Handles both static (requests/BeautifulSoup) and dynamic content (Selenium)
- Configurable CSS selectors for precise data extraction
- Smart data cleaning and transformation

### 🔍 **Intelligent Change Detection Engine**
- Compares new data with historical records using SQLite
- Detects new items, removed items, price changes, and modifications
- Prevents duplicate notifications with intelligent deduplication
- Tracks change history with detailed timestamps

### 📱 **Multi-Channel Notifications**
- **Slack Integration**: Rich formatted messages with change summaries
- **Email Notifications**: HTML-formatted alerts with detailed information
- Configurable notification rules per target
- Test mode for configuration validation

### ⚙️ **Smart Configuration Management**
- JSON-based configuration for scraping targets and settings
- Environment variable support for sensitive data
- Hot-reload configuration changes without restart
- Target-specific extraction rules and notification preferences

### 🌐 **Web Dashboard**
- Real-time monitoring of scraping activity
- Visual statistics and change history
- Target management interface
- Live log viewing and system diagnostics

### 🛡️ **Production-Ready Features**
- Robust error handling with automatic retries
- Comprehensive logging with rotation
- Request rate limiting and user-agent rotation
- SQLite database with automatic backups
- Windows Task Scheduler integration

## 📋 Quick Start

### Prerequisites

- Python 3.8 or higher
- Chrome browser (for Selenium features)
- Windows OS (for task scheduling features)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/WebSentinel.git
   cd WebSentinel
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   ```bash
   copy .env.example .env
   # Edit .env with your configuration
   ```

4. **Test configuration**
   ```bash
   python main.py test
   ```

5. **Run your first scrape**
   ```bash
   python main.py run
   ```

## 🔧 Configuration

### Environment Variables (.env)

Create a `.env` file based on `.env.example`:

```env
# Slack Configuration
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token
SLACK_CHANNEL=#general

# Email Configuration (optional)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USERNAME=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
EMAIL_TO=alerts@yourcompany.com

# Database Configuration
DATABASE_PATH=data/websentinel.db

# Scraping Configuration
REQUEST_TIMEOUT=10
MAX_RETRIES=3
USER_AGENT=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36
```

### Target Configuration

Edit `config/targets.json` to define what to scrape:

```json
[
  {
    "name": "Product Price Monitor",
    "url": "https://example-shop.com/products",
    "enabled": true,
    "use_selenium": false,
    "max_pages": 3,
    "item_id_field": "title",
    "extraction_rules": {
      "container": ".product-item",
      "fields": {
        "title": {
          "selector": ".product-title",
          "attribute": "text",
          "transform": "strip"
        },
        "price": {
          "selector": ".price",
          "attribute": "text",
          "transform": "price"
        },
        "link": {
          "selector": "a",
          "attribute": "href",
          "transform": "strip"
        }
      }
    },
    "notification_settings": {
      "notify_on_new": true,
      "notify_on_price_change": true,
      "price_change_threshold": 5.0
    }
  }
]
```

## 📊 Usage Examples

### Command Line Interface

```bash
# Run a single scraping session
python main.py run

# Test configuration and connections
python main.py test

# View statistics
python main.py stats
```

### Web Dashboard

Start the web interface for monitoring:

```bash
cd dashboard
python app.py
```

Open `http://localhost:5000` in your browser.

### Automated Scheduling

Set up automated scraping with Windows Task Scheduler:

```bash
# Create a task that runs every hour
python scripts/windows_scheduler.py create 60

# Check task status
python scripts/windows_scheduler.py status

# Delete the task
python scripts/windows_scheduler.py delete
```

## 🎯 Real-World Use Cases

### E-commerce Price Monitoring

Monitor competitor prices and get alerts when they change:

```json
{
  "name": "Competitor Price Tracker",
  "url": "https://competitor.com/category/electronics",
  "extraction_rules": {
    "container": ".product-card",
    "fields": {
      "title": {"selector": ".product-name", "attribute": "text"},
      "price": {"selector": ".price", "attribute": "text", "transform": "price"},
      "availability": {"selector": ".stock-status", "attribute": "text"}
    }
  },
  "notification_settings": {
    "notify_on_price_change": true,
    "price_change_threshold": 10.0
  }
}
```

### Job Listings Monitor

Track new job postings in your field:

```json
{
  "name": "Tech Jobs Monitor",
  "url": "https://jobsite.com/search?q=python+developer",
  "use_selenium": true,
  "extraction_rules": {
    "container": ".job-card",
    "fields": {
      "title": {"selector": ".job-title", "attribute": "text"},
      "company": {"selector": ".company-name", "attribute": "text"},
      "salary": {"selector": ".salary-range", "attribute": "text"},
      "location": {"selector": ".job-location", "attribute": "text"}
    }
  },
  "notification_settings": {
    "notify_on_new": true,
    "notify_on_removed": false
  }
}
```

### Real Estate Monitoring

Watch for new property listings:

```json
{
  "name": "Real Estate Tracker",
  "url": "https://realestate.com/search?location=downtown",
  "extraction_rules": {
    "container": ".property-card",
    "fields": {
      "address": {"selector": ".address", "attribute": "text"},
      "price": {"selector": ".price", "attribute": "text", "transform": "price"},
      "bedrooms": {"selector": ".bed-count", "attribute": "text"},
      "sqft": {"selector": ".square-feet", "attribute": "text"}
    }
  }
}
```

## 🏗️ Architecture

```
WebSentinel/
├── src/
│   ├── scraper.py          # Core web scraping engine
│   ├── change_detector.py  # Change detection and database
│   ├── notifications.py    # Slack and email notifications  
│   └── config_manager.py   # Configuration management
├── dashboard/
│   ├── app.py             # Flask web interface
│   └── templates/         # HTML templates
├── scripts/
│   ├── scheduler.py       # Python-based scheduler
│   └── windows_scheduler.py # Windows Task Scheduler
├── config/
│   ├── settings.json      # General settings
│   └── targets.json       # Scraping targets
├── data/                  # SQLite database
├── logs/                  # Application logs
└── main.py               # Main application entry point
```

## 🔧 Advanced Configuration

### Custom Extraction Rules

Create sophisticated extraction rules for complex sites:

```json
{
  "extraction_rules": {
    "container": "article.product",
    "fields": {
      "title": {
        "selector": "h2.title",
        "attribute": "text",
        "transform": "strip"
      },
      "price": {
        "selector": ".price-current",
        "attribute": "text",
        "transform": "price"
      },
      "original_price": {
        "selector": ".price-original",
        "attribute": "text", 
        "transform": "price"
      },
      "discount": {
        "selector": ".discount-percent",
        "attribute": "text",
        "transform": "strip"
      },
      "rating": {
        "selector": ".rating-stars",
        "attribute": "data-rating",
        "transform": "strip"
      },
      "image_url": {
        "selector": ".product-image img",
        "attribute": "src",
        "transform": "strip"
      }
    }
  }
}
```

### Notification Filtering

Fine-tune which changes trigger notifications:

```json
{
  "notification_settings": {
    "notify_on_new": true,
    "notify_on_removed": false,
    "notify_on_modified": false,
    "notify_on_price_change": true,
    "price_change_threshold": 25.0,
    "notify_on_price_increase_only": false,
    "max_notifications_per_session": 10
  }
}
```

### Performance Tuning

Optimize for high-volume scraping:

```json
{
  "scraping": {
    "request_timeout": 15,
    "max_retries": 3,
    "delay_between_requests": 2,
    "max_concurrent_scrapes": 3,
    "use_session_persistence": true,
    "enable_caching": true,
    "cache_ttl_seconds": 1800
  }
}
```

## 📈 Monitoring & Analytics

### Built-in Metrics

WebSentinel automatically tracks:

- Total items monitored across all targets
- Change detection rates and patterns
- Scraping success/failure rates
- Response times and performance metrics
- Notification delivery status

### Database Schema

The SQLite database stores:

- **scraped_data**: Current state of all monitored items
- **change_history**: Complete audit log of all detected changes  
- **scraping_sessions**: Session logs with performance data

### Log Analysis

Comprehensive logging includes:

```
2023-11-20 14:30:15 - WebSentinel - INFO - Starting scraping session
2023-11-20 14:30:16 - scraper - INFO - Successfully scraped https://example.com (status: 200)
2023-11-20 14:30:17 - change_detector - INFO - Detected 3 changes for https://example.com
2023-11-20 14:30:18 - notifications - INFO - Slack notification sent successfully to #alerts
```

## 🛠️ Development

### Setting Up Development Environment

1. **Clone and install in development mode**
   ```bash
   git clone https://github.com/yourusername/WebSentinel.git
   cd WebSentinel
   pip install -e .
   pip install -r requirements-dev.txt
   ```

2. **Run tests**
   ```bash
   pytest tests/
   ```

3. **Code formatting**
   ```bash
   black src/
   flake8 src/
   ```

### Adding New Extractors

Extend the scraper with custom extraction logic:

```python
# src/extractors/custom_extractor.py
class CustomExtractor:
    def extract(self, html_content: str) -> List[Dict[str, Any]]:
        # Your custom extraction logic
        pass
```

### Custom Notification Channels

Add new notification providers:

```python  
# src/notifications/custom_notifier.py
class CustomNotifier:
    def send_notification(self, changes: List[ChangeEvent]) -> bool:
        # Your custom notification logic
        pass
```

## 🔒 Security Considerations

### Best Practices

1. **Environment Variables**: Store all sensitive data (API keys, passwords) in environment variables
2. **Request Headers**: Use realistic user-agent strings and vary them
3. **Rate Limiting**: Respect website rate limits to avoid being blocked
4. **Legal Compliance**: Ensure scraping activities comply with website terms of service
5. **Data Protection**: Secure stored data and respect privacy requirements

### Recommended Headers

```python
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate',
    'Connection': 'keep-alive'
}
```

## 🐛 Troubleshooting

### Common Issues

**1. Selenium WebDriver Not Found**
```bash
# Install Chrome WebDriver automatically
pip install webdriver-manager
```

**2. Slack Notifications Not Working**
- Verify `SLACK_BOT_TOKEN` is correctly set
- Ensure bot has permission to post in the channel
- Check bot scope includes `chat:write`

**3. Database Locked Errors**
- Ensure only one WebSentinel instance is running
- Check database file permissions
- Consider increasing `database_timeout` in settings

**4. Extraction Returns No Data**
- Verify CSS selectors using browser developer tools
- Check if website requires Selenium (JavaScript rendering)
- Enable debug logging to see raw HTML

### Debug Mode

Enable detailed debugging:

```python
# Set environment variable
export LOG_LEVEL=DEBUG

# Or modify settings.json
{
  "logging": {
    "level": "DEBUG"
  }
}
```

### Support

- 📧 **Email**: support@websentinel.dev
- 💬 **Discord**: [WebSentinel Community](https://discord.gg/websentinel)
- 🐛 **Issues**: [GitHub Issues](https://github.com/yourusername/WebSentinel/issues)
- 📖 **Documentation**: [Full Documentation](https://websentinel.readthedocs.io)

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **BeautifulSoup** for HTML parsing
- **Selenium** for JavaScript-heavy sites  
- **Flask** for the web dashboard
- **SQLite** for reliable data storage
- **Slack SDK** for notifications

## 🚀 Roadmap

### Upcoming Features

- [ ] **Multi-language Support**: Support for non-English websites
- [ ] **Advanced Analytics**: Trend analysis and pattern detection
- [ ] **API Integration**: RESTful API for external integrations
- [ ] **Docker Support**: Containerized deployment
- [ ] **Cloud Deployment**: AWS/Azure deployment guides
- [ ] **Machine Learning**: Intelligent change classification
- [ ] **Mobile Notifications**: Push notifications via mobile apps
- [ ] **Data Export**: Export to CSV, Excel, and data warehouses

---

**WebSentinel** - *Keeping Watch on the Web* 🔍

Made with ❤️ for developers who need reliable web monitoring.