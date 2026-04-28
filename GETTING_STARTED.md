# Constructor.io Behavioral Events Monitor - Getting Started Guide

## 📋 Table of Contents

1. [Quick Start](#quick-start)
2. [Detailed Setup](#detailed-setup)
3. [Configuration](#configuration)
4. [Usage](#usage)
5. [Troubleshooting](#troubleshooting)
6. [Advanced Features](#advanced-features)

---

## 🚀 Quick Start

### Windows
```bash
setup.bat
run.bat
```

### Linux/Mac
```bash
chmod +x setup.sh run.sh
./setup.sh
./run.sh
```

### Docker
```bash
docker build -t constructor-monitor .
docker run --rm constructor-monitor
```

---

## 📦 Detailed Setup

### Prerequisites
- Python 3.14+ (https://www.python.org/downloads/)
- 500 MB disk space (for Playwright/Chromium)
- Internet connection
- Administrator/sudo access (for some system dependencies)

### Step 1: Clone or Download Repository
```bash
git clone https://github.com/rebo2015/diegorebollo.github.io.git
cd diegorebollo.github.io
```

### Step 2: Run Setup Script

**Windows:**
```bash
setup.bat
```

This will:
1. ✅ Verify Python is installed
2. ✅ Create virtual environment (`venv/`)
3. ✅ Install Python dependencies
4. ✅ Install Playwright browsers (Chromium)
5. ✅ Create necessary directories
6. ✅ Create `.env` configuration file

**Linux/Mac:**
```bash
./setup.sh
```

**Manual Setup (if scripts don't work):**
```bash
# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate.bat
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install browsers
playwright install chromium

# Create directories
mkdir -p logs reports
```

### Step 3: Verify Installation

```bash
make validate
# or manually:
python constructor_beacon_monitor.py --version
```

---

## ⚙️ Configuration

### .env File
Located in project root. Key settings:

```ini
# Browser Configuration
HEADLESS=False              # True = no visible browser, False = visible browser
TIMEOUT=30000               # Milliseconds to wait for page loads

# Logging
LOG_LEVEL=INFO              # DEBUG, INFO, WARNING, ERROR

# Sites to Monitor
SITES=jumbo,easy,paris      # Comma-separated list
```

### Modifying Sites
Edit `.env`:
```ini
# To add a new site, add configuration in constructor_beacon_monitor.py SITES dict
# Then update SITES env var:
SITES=jumbo,easy,paris,newsite
```

### Enabling Headless Mode (No Browser Window)
```ini
HEADLESS=True
```

---

## 🎯 Usage

### Run Once
**Windows:**
```bash
run.bat
```

**Linux/Mac:**
```bash
./run.sh
```

**Using Make:**
```bash
make run
```

### Output Files
After execution, you'll get:

```
beacon_monitor_report.html    # Visual HTML report with events
logs/monitor_YYYY-MM-DD_*.log # Detailed execution log
```

### View Reports
**Automatically:** The HTML report opens automatically after execution

**Manually:**
```bash
# Windows
start beacon_monitor_report.html

# Linux/Mac
open beacon_monitor_report.html

# Using Make
make view-report
```

### View Logs
```bash
# Most recent logs
make logs

# Or manually
tail -f logs/monitor_*.log
```

---

## 🔄 Automatic Scheduling

### GitHub Actions (Recommended)
Automatically runs daily at 10:00 AM UTC.

**To enable:**
1. Push code to GitHub
2. Go to **Actions** tab
3. Select **Constructor.io Monitor - Production**
4. Watch it run automatically each day

**To view results:**
- Go to **Actions** → **Constructor.io Monitor - Production** → Latest run
- Download artifacts (reports and logs)

### Windows Task Scheduler
```batch
schtasks /create /tn "Constructor Monitor Daily" ^
  /tr "C:\full\path\to\run.bat" ^
  /sc daily /st 10:00
```

To verify:
```batch
schtasks /query /tn "Constructor Monitor Daily"
```

To delete:
```batch
schtasks /delete /tn "Constructor Monitor Daily" /f
```

### Linux Cron
```bash
# Edit crontab
crontab -e

# Add this line (runs at 10 AM daily)
0 10 * * * cd /path/to/project && ./run.sh >> /var/log/constructor-monitor.log 2>&1
```

### macOS LaunchAgent
Create `~/Library/LaunchAgents/com.constructor.monitor.plist`:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.constructor.monitor</string>
    <key>ProgramArguments</key>
    <array>
        <string>/path/to/run.sh</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>10</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
</dict>
</plist>
```

Load it:
```bash
launchctl load ~/Library/LaunchAgents/com.constructor.monitor.plist
```

---

## 🐛 Troubleshooting

### "Python not found"
**Solution:** Install Python 3.14+ from https://www.python.org and ensure it's in PATH

```bash
# Verify
python --version
```

### "Module not found: playwright"
**Solution:** Run setup script or install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### "Browser window doesn't open"
**Causes:**
1. Display server issue (Linux)
2. Wrong HEADLESS setting
3. Browser process already running

**Solutions:**
```bash
# Check HEADLESS setting in .env
HEADLESS=False

# Kill any existing browser processes
# Windows: Task Manager → End playwright processes
# Linux/Mac: pkill -f playwright

# Try again
./run.sh
```

### "Timeout waiting for page to load"
**Causes:**
1. Slow internet connection
2. Site is down
3. TIMEOUT too short

**Solutions:**
```bash
# Increase timeout in .env
TIMEOUT=60000  # 60 seconds instead of 30

# Check if sites are accessible
curl https://jumbo.cl
curl https://easy.cl
curl https://paris.cl
```

### "Connection refused" or "Net::ERR_CONNECTION_REFUSED"
**Causes:**
1. Network/firewall issues
2. Site blocking automated access
3. Local network problem

**Solutions:**
```bash
# Test connectivity
ping jumbo.cl

# Check if running behind proxy
# Add proxy settings to constructor_beacon_monitor.py:
# proxy="http://proxy-server:port"

# Try with visible browser to see what's happening
# Ensure HEADLESS=False in .env
```

### "No events captured"
**Causes:**
1. Beacons blocked by content security policy
2. Site structure changed
3. Constructor.io not integrated properly

**Solutions:**
```bash
# Enable DEBUG logging
LOG_LEVEL=DEBUG

# Check browser console for errors
# Enable headless=False to see what's happening
HEADLESS=False

# Look at logs
tail logs/monitor_*.log
```

### "Permission denied" on setup.sh
**Solution:**
```bash
chmod +x setup.sh run.sh
./setup.sh
```

---

## 🛠️ Advanced Features

### Custom Events
Edit `constructor_beacon_monitor.py`:
```python
EXPECTED_EVENTS = {
    "your_custom_event",
    "search_result_load",
    # ... existing events
}
```

### Custom Sites
Edit `constructor_beacon_monitor.py`:
```python
SITES = {
    "newsite": {
        "url": "https://newsite.com",
        "search_page": "https://newsite.com/search?q=test",
        "cookie_selector": "#your-cookie-button"
    },
    # ... existing sites
}
```

### Custom Report Format
Edit `generate_html_report()` method in `constructor_beacon_monitor.py`

### Filtering Events
```python
# In get_captured_beacons_from_page():
filtered_beacons = [b for b in beacons if "your_event" in b["url"]]
```

### Email Notifications
After monitoring completes:
```python
# Add at end of run() method
import smtplib
# Send email with beacon_monitor_report.html
```

### Database Storage
```python
# Install: pip install pymongo
# Store captured beacons in MongoDB:
from pymongo import MongoClient
client = MongoClient('mongodb://localhost:27017/')
db = client['constructor_monitor']
db.beacons.insert_many(self.captured_beacons)
```

---

## 📊 Report Interpretation

The HTML report shows:

- **Total Events:** Sum of all events across all sites
- **Events per Site:** Breakdown by jumbo.cl, easy.cl, paris.cl
- **Event Details:**
  - Event type (search_result_load, etc.)
  - Timestamp
  - URL (beacon endpoint)
  - Status (✓ Captured)

**Green indicators** = Events successfully captured
**Red indicators** = Events failed or not captured

---

## 📞 Getting Help

1. Check **logs/** directory for detailed error messages
2. Review this guide's troubleshooting section
3. Enable DEBUG logging: `LOG_LEVEL=DEBUG`
4. Check site status: Are jumbo.cl, easy.cl, paris.cl accessible?

---

## 🎓 Understanding the Technical Details

### How Beacon Interception Works

1. **JavaScript Injection:** Script injects custom `navigator.sendBeacon()` override
2. **Event Capture:** Beacons dispatched to `window.__capturedBeacons` array
3. **Playwright Extract:** Python script retrieves beacons via `page.evaluate()`
4. **Event Parsing:** URLs analyzed to identify event types
5. **Report Generation:** HTML report created with all captured events

### Network Flow

```
Browser → Site (jumbo.cl, easy.cl, paris.cl)
    ↓
JavaScript Event Triggered
    ↓
navigator.sendBeacon() called
    ↓
JavaScript Interceptor (custom)
    ↓
window.__capturedBeacons.push()
    ↓
Playwright: page.evaluate("window.__capturedBeacons")
    ↓
Python: Process and store beacons
    ↓
HTML Report Generated
```

---

## 📝 Command Reference

| Command | Description |
|---------|-------------|
| `setup.bat` / `./setup.sh` | Initial setup (run once) |
| `run.bat` / `./run.sh` | Execute monitor |
| `make help` | Show all available commands |
| `make run` | Execute using Make |
| `make logs` | View recent logs |
| `make view-report` | Open latest report |
| `make clean` | Clean temporary files |
| `make docker-build` | Build Docker image |
| `make docker-run` | Run in Docker |

---

**Last Updated:** 2026-04-28  
**Version:** 1.0  
**Author:** Diego Rebollo (@rebo2015)
