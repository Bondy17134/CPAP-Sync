# CPAP-Sync Setup Guide

## Prerequisites

- Python 3.7 or higher
- pip (Python package installer)
- Git (for version control)
- Access to Lightspeed, MYOB, Klaviyo, and Supabase accounts

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/2Gen-IT/CPAP-Sync.git
cd CPAP-Sync
```

### 2. Install Dependencies

```bash
# Install all required packages
pip install -r requirements.txt
```

**What this does:** Installs all Python libraries listed in `requirements.txt`

### 3. Configure Environment Variables

Create a `.env` file in the project root:

```bash
cp .env.example .env  # If .env.example exists
# OR create manually
```

**Required variables in `.env`:**

```ini
# Klaviyo Sync (Production)
LIGHTSPEED_KLAVIYO_TOKEN=your_lightspeed_token
LIGHTSPEED_KLAVIYO_URL=https://cpapdirect.retail.lightspeed.app/api/2.0
KLAVIYO_KEY=your_klaviyo_api_key
MASTER_CUSTOMER_LIST_ID=your_list_id

# MYOB Sync (Sandbox/Test)
LIGHTSPEED_MYOB_TOKEN=your_lightspeed_sandbox_token
LIGHTSPEED_MYOB_URL=https://cpapsandbox.retail.lightspeed.app/api/2.0
MYOB_USERNAME=your_myob_username
MYOB_PASSWORD=your_myob_password
MYOB_TENANT=Test

# Supabase (Tracking Database)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_API_KEY=your_supabase_anon_key

# Homebase (Optional)
HOMEBASE_USER=your_homebase_user
HOMEBASE_PASSWORD=your_homebase_password
HOMEBASE_URL=https://sta.kndtesting.com.au/api/v1
```

### 4. Verify Installation

```bash
# Test MYOB sync
python main.py --myob

# Test Klaviyo sync
python main.py --klaviyo

# View dashboard
python main.py --dashboard
```

---

## Detailed Setup

### Python Version

Check your Python version:

```bash
python --version
# Should show 3.7 or higher
```

If you need to install Python:
- **Windows**: Download from [python.org](https://www.python.org/downloads/)
- **Mac**: `brew install python3`
- **Linux**: `sudo apt-get install python3`

### Virtual Environment (Recommended)

Use a virtual environment to isolate dependencies:

```bash
# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Database Setup (Supabase)

1. **Create Supabase Project** at [supabase.com](https://supabase.com)

2. **Create Tables**:

   **`sync_items` table:**
   ```sql
   CREATE TABLE sync_items (
     id SERIAL PRIMARY KEY,
     job_type VARCHAR(100) NOT NULL,
     source VARCHAR(50) NOT NULL,
     external_id VARCHAR(100) NOT NULL,
     status VARCHAR(20) NOT NULL,
     target_ref VARCHAR(100),
     error_message TEXT,
     last_error_code VARCHAR(50),
     retry_count INTEGER DEFAULT 0,
     created_at TIMESTAMP DEFAULT NOW(),
     updated_at TIMESTAMP DEFAULT NOW(),
     UNIQUE(job_type, source, external_id)
   );
   ```

   **`product_configs` table:**
   ```sql
   CREATE TABLE product_configs (
     id SERIAL PRIMARY KEY,
     sync_type VARCHAR(50) NOT NULL,
     category_name VARCHAR(100),
     event_name VARCHAR(100),
     skus JSONB NOT NULL,
     created_at TIMESTAMP DEFAULT NOW(),
     updated_at TIMESTAMP DEFAULT NOW()
   );
   ```

3. **Get API Credentials**:
   - Project URL: Settings → API → Project URL
   - API Key: Settings → API → anon/public key

### API Access

#### Lightspeed
1. Go to Lightspeed Dashboard
2. Settings → API → Create Token
3. Copy token to `.env` file

#### MYOB
1. Login credentials required
2. Tenant name (Test or Production)

#### Klaviyo
1. Go to Klaviyo Dashboard
2. Settings → API Keys → Create Private API Key
3. Copy to `.env` file

---

## Package Descriptions

### Core Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `requests` | 2.32.5 | HTTP requests to APIs |
| `supabase` | 2.25.1 | Database tracking |
| `python-dotenv` | 1.0.1 | Environment variable management |
| `aiohttp` | 3.9.0+ | Async HTTP requests |
| `pydantic` | 2.0.0+ | Data validation |

### Optional Dependencies

| Package | Purpose |
|---------|---------|
| `pytest` | Running tests |
| `click` | Enhanced CLI features |

---

## Troubleshooting

### Common Issues

#### Import Errors
```
ModuleNotFoundError: No module named 'requests'
```

**Solution:**
```bash
pip install -r requirements.txt
```

#### Environment Variable Issues
```
KeyError: 'SUPABASE_URL'
```

**Solution:**
- Check `.env` file exists
- Verify all required variables are set
- Restart your terminal/IDE

#### API Authentication Errors
```
401 Unauthorized
```

**Solution:**
- Verify API tokens are correct
- Check token hasn't expired
- Ensure token has proper permissions

#### Database Connection Errors
```
Connection refused / Timeout
```

**Solution:**
- Check Supabase URL is correct
- Verify API key is valid
- Check internet connection

---

## Project Structure

```
CPAP-Sync/
├── classes/              # API clients and config classes
│   ├── api_client_lightspeed.py
│   ├── api_client_myob.py
│   ├── api_client_klaviyo.py
│   └── tracking_supabase.py
├── jobs/                 # Sync orchestrators
│   ├── sync_myob.py
│   ├── sync_sales.py
│   └── domains/          # Domain logic modules
├── utils/                # Helper functions
│   ├── mappers/          # Data transformers
│   └── decorators.py
├── tests/                # Test files
├── tracking-dashboard/   # React dashboard
├── .env                  # Environment variables (DO NOT COMMIT)
├── .gitignore           # Git ignore rules
├── main.py              # Main CLI entry point
├── requirements.txt     # Python dependencies
├── DOCUMENTATION.md     # Detailed documentation
└── README.md            # Project overview
```

---

## Next Steps

After setup:

1. **Update Product Configs** - Add valid product IDs to Supabase
2. **Test MYOB Sync** - Run with sandbox data
3. **Test Klaviyo Sync** - Verify event creation
4. **Set Up Monitoring** - Check dashboard regularly
5. **Schedule Automation** - Set up daily cron jobs

---

## Getting Help

- **Documentation**: See `DOCUMENTATION.md`
- **Code Review**: See `CODE_REVIEW_SUMMARY.md`
- **Issues**: Contact Dakota or Patrick at 2Gen IT

---

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run specific test
pytest tests/database\ test/test_supabase_sync.py
```

### Adding Dependencies

```bash
# Install new package
pip install package-name

# Update requirements.txt
pip freeze > requirements.txt

# Or manually add to requirements.txt
echo "package-name==1.0.0" >> requirements.txt
```

### Code Style

- Follow PEP 8 style guide
- Use type hints where possible
- Document all functions with docstrings
- Keep functions focused and small

---

## Deployment

### Production Checklist

- [ ] Update `.env` with production credentials
- [ ] Change `MYOB_TENANT` from "Test" to production
- [ ] Update product configs in Supabase
- [ ] Test with small date range first
- [ ] Monitor logs and dashboard
- [ ] Set up error alerting

### Automation

**Windows Task Scheduler:**
```bash
# Daily at 2 AM
schtasks /create /tn "CPAP-MYOB-Sync" /tr "python C:\repos\CPAP-Sync\main.py --myob" /sc daily /st 02:00
```

**Linux/Mac Cron:**
```bash
# Edit crontab
crontab -e

# Add daily job at 2 AM
0 2 * * * cd /path/to/CPAP-Sync && python main.py --myob
```

---

**Last Updated:** January 21, 2026
**Maintained By:** 2Gen IT
