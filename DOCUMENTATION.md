# CPAP-Sync Project Documentation

**Version:** 1.0
**Last Updated:** January 2026
**Project:** CPAP-Sync - Automated sync system for Lightspeed POS to Klaviyo and MYOB

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [System Architecture](#system-architecture)
3. [Core Components](#core-components)
4. [Configuration](#configuration)
5. [API Clients](#api-clients)
6. [Domain Classes](#domain-classes)
7. [Utilities](#utilities)
8. [Tracking System](#tracking-system)
9. [Workflows](#workflows)
10. [Testing](#testing)
11. [Deployment](#deployment)
12. [Troubleshooting](#troubleshooting)

---

## Project Overview

### Purpose

CPAP-Sync is an automated data synchronization system that:

1. **Lightspeed → Klaviyo**: Syncs sales data to Klaviyo for marketing automation
2. **Lightspeed → MYOB**: Syncs sales as invoices to MYOB Advanced ERP for accounting
3. **Homebase → Klaviyo**: Syncs patient data to Klaviyo for referral tracking

All syncs are tracked in **Supabase** with full idempotency to prevent duplicates.

### Tech Stack

- **Language:** Python 3.12
- **APIs:** Lightspeed Retail, MYOB Advanced, Klaviyo, Homebase
- **Database:** Supabase (PostgreSQL)
- **Frontend:** React 19.2
- **CLI:** argparse
- **Testing:** pytest

### Key Features

- ✅ Idempotent syncing (prevents duplicates)
- ✅ Real-time status tracking in Supabase
- ✅ Retry logic with exponential backoff
- ✅ Comprehensive error handling and logging
- ✅ Web dashboard for monitoring
- ✅ CLI for automation and scripting
- ✅ Date range support for historical syncs

---

## System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         DATA SOURCES                            │
├──────────────────┬──────────────────┬──────────────────────────┤
│  Lightspeed POS  │  Homebase STA    │  Customer Data           │
│  (Sales)         │  (Patients)      │  (Customers)             │
└────────┬─────────┴────────┬─────────┴──────────────────────────┘
         │                  │
         ▼                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                      CPAP-SYNC APPLICATION                      │
│                                                                 │
│  ┌────────────────┐  ┌────────────────┐  ┌─────────────────┐ │
│  │ Klaviyo Sync   │  │   MYOB Sync    │  │  Homebase Sync  │ │
│  │  Workflow      │  │   Workflow     │  │   Workflow      │ │
│  └────────┬───────┘  └────────┬───────┘  └────────┬────────┘ │
│           │                   │                    │          │
│           └──────────┬────────┴────────────────────┘          │
│                      │                                         │
│           ┌──────────▼──────────────────┐                     │
│           │  Supabase Tracking System   │                     │
│           │  (sync_items table)         │                     │
│           └─────────────────────────────┘                     │
└─────────────────────────────────────────────────────────────────┘
         │                   │                    │
         ▼                   ▼                    ▼
┌──────────────────┐  ┌──────────────┐  ┌──────────────────┐
│    Klaviyo       │  │ MYOB Advanced│  │  React Dashboard │
│  (Marketing)     │  │ (Accounting) │  │  (Monitoring)    │
└──────────────────┘  └──────────────┘  └──────────────────┘
```

### Data Flow

#### Klaviyo Workflow
```
Lightspeed → SalesRetriever → SalesFilter → CustomerManager → EventBuilder → Klaviyo API
                                                  ↓
                                         SupabaseTrackingDB
```

#### MYOB Workflow
```
Lightspeed → SyncMyob → InvoicePoster → MYOB API
                             ↓
                      MYOBSyncTracker → SupabaseTrackingDB
```

---

## Core Components

### Directory Structure

```
CPAP-Sync/
├── classes/                    # Core API clients and configuration
│   ├── config/                # Configuration classes
│   │   ├── __init__.py
│   │   ├── klaviyo_config.py # Klaviyo settings
│   │   └── myob_config.py    # MYOB settings
│   ├── api_client_klaviyo.py # Klaviyo API wrapper
│   ├── api_client_lightspeed.py # Lightspeed API wrapper
│   ├── api_client_myob.py    # MYOB API wrapper
│   ├── tracking_supabase.py  # Base Supabase tracking
│   └── tracking_myob.py      # MYOB-specific tracking wrapper
│
├── jobs/                      # Sync workflows
│   ├── domains/              # Domain-driven design modules
│   │   ├── customer_manager.py    # Klaviyo profile management
│   │   ├── event_builder.py       # Klaviyo event creation
│   │   ├── invoice_poster.py      # MYOB invoice posting
│   │   ├── list_manager.py        # Klaviyo list management
│   │   ├── sales_filter.py        # Sales filtering by SKU
│   │   └── sales_retriever.py     # Fetch sales from sources
│   ├── get_lightspeed_sales_to_klaviyo.py # Legacy sales fetcher
│   ├── sync_homebase.py      # Homebase sync orchestrator
│   ├── sync_myob.py          # MYOB sync orchestrator
│   └── sync_sales.py         # Klaviyo sync orchestrator
│
├── utils/                     # Utility modules
│   ├── mappers/              # Data transformation utilities
│   │   ├── branch_mapper.py      # Branch → Warehouse mapping
│   │   ├── payment_mapper.py     # Payment consolidation
│   │   └── sale_mapper.py        # Lightspeed → MYOB transformation
│   ├── constants.py          # Global constants
│   ├── decorator.py          # Retry decorators
│   └── logging.py            # Logging utilities
│
├── tests/                     # Test suites
│   └── test_myob_connection.py
│
├── tracking-dashboard/        # React frontend
│   ├── src/
│   │   ├── App.js            # Main dashboard component
│   │   └── supabaseClient.js # Supabase connection
│   └── package.json
│
├── main.py                    # Main CLI entry point
├── dashboard_sync.py         # Python dashboard script
├── get_sync_summary.py       # Quick stats script
└── .env                       # Environment variables (not in git)
```

---

## Configuration

### Environment Variables

All sensitive credentials are stored in `.env` file (not committed to git):

```env
# Lightspeed POS API
LIGHTSPEED_ACCOUNT_ID=your_account_id
LIGHTSPEED_API_KEY=your_api_key
LIGHTSPEED_API_SECRET=your_api_secret

# MYOB Advanced API
MYOB_USERNAME=your_myob_username
MYOB_PASSWORD=your_myob_password
MYOB_TENANT=your_tenant_name
MYOB_BASE_URL=https://your-instance.myobadvanced.com

# Klaviyo API
KLAVIYO_API_KEY=your_klaviyo_api_key
KLAVIYO_PRIVATE_KEY=your_private_key

# Homebase/STA API
HOMEBASE_API_KEY=your_homebase_key

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_API_KEY=your_supabase_key
```

### Configuration Classes

#### KlaviyoConfig (`classes/config/klaviyo_config.py`)

**Purpose:** Centralized configuration for Klaviyo sync workflow

**Key Methods:**
```python
class KlaviyoConfig:
    def __init__(self, env_file=".env")
    def get_default_date_from(self)  # Returns 3 days ago
    def get_default_date_to(self)    # Returns yesterday
    def get_logs_dir(self)            # Creates and returns log directory
```

**Usage:**
```python
from classes.config.klaviyo_config import KlaviyoConfig

config = KlaviyoConfig()
date_from = config.get_default_date_from()
logs_dir = config.get_logs_dir()
```

#### MYOBConfig (`classes/config/myob_config.py`)

**Purpose:** Centralized configuration for MYOB sync workflow

**Key Attributes:**
- `myob_username`, `myob_password`, `myob_tenant`
- `DEFAULT_DAYS_BACK = 3`
- `LOGS_DIR = "logs"`

**Key Methods:**
```python
class MYOBConfig:
    def __init__(self, env_file=".env")
    def get_default_date_from(self)
    def get_default_date_to(self)
    def get_logs_dir(self)
```

---

## API Clients

### LightspeedAPI (`classes/api_client_lightspeed.py`)

**Purpose:** Wrapper for Lightspeed Retail API

**Key Methods:**

| Method | Description | Returns |
|--------|-------------|---------|
| `get_sales(date_from, date_to)` | Fetch sales within date range | List of sales dicts |
| `get_customer_by_id(customer_id)` | Get customer details | Customer dict |
| `get_customers_from_sales(sales)` | Get all customers from sales | Dict {customer_id: customer} |
| `get_products()` | Fetch all products | Dict {product_id: product} |
| `get_registers()` | Fetch all POS registers | List of registers |
| `get_customer_groups()` | Fetch customer groups | List of groups |
| `get_branch(sale, registers, customer)` | Determine branch for sale | Branch code string |

**Usage Example:**
```python
from classes.api_client_lightspeed import LightspeedAPI
from classes.config.klaviyo_config import KlaviyoConfig

ls = LightspeedAPI(KlaviyoConfig())
sales = ls.get_sales("2025-11-01", "2025-11-30")
customer = ls.get_customer_by_id(sales[0]['customer_id'])
```

### MYOBAPI (`classes/api_client_myob.py`)

**Purpose:** Comprehensive MYOB Advanced API wrapper with cookie-based authentication

**Authentication:**
```python
myob = MYOBAPI(MYOBConfig())
myob.login()    # Creates session with cookies
# ... perform operations ...
myob.logout()   # Clean up session
```

**Key Methods:**

| Method | Description | Returns |
|--------|-------------|---------|
| `login()` | Authenticate and get session cookies | None |
| `logout()` | End MYOB session | None |
| `get_customer_id(customer)` | Find customer in MYOB | (customer_id, guid) |
| `create_customer(customer, groups)` | Create new customer | (customer_id, guid) |
| `get_invoice_by_id(sale_id)` | Check if invoice exists | (invoice_id, total, guid) |
| `post_invoice(payload, sale)` | Create invoice | (sale_order_id, guid) |
| `release_invoice(guid)` | Finalize invoice | Response |
| `post_payment(...)` | Create payment | payment_guid |
| `release_payment(guid)` | Finalize payment | Response |
| `get_inventory(sku)` | Validate product SKU | Inventory dict or None |
| `create_patient_note(...)` | Create activity | Response |

**Product Caching:**
The MYOB client maintains an in-memory cache of product SKU mappings to reduce API calls:

```python
def add_product_cache(self, lightspeed_product, myob_sku):
    """Cache product mapping for future lookups"""
    self.product_cache[lightspeed_product['sku']] = myob_sku
```

**Usage Example:**
```python
from classes.api_client_myob import MYOBAPI
from classes.config.myob_config import MYOBConfig

config = MYOBConfig()
myob = MYOBAPI(config)

try:
    myob.login()

    # Check if customer exists
    customer_id, guid = myob.get_customer_id(customer_data)

    # Create invoice
    invoice_id, guid = myob.post_invoice(invoice_payload, sale)

    # Release invoice
    myob.release_invoice(guid)

finally:
    myob.logout()
```

### KlaviyoAPI (`classes/api_client_klaviyo.py`)

**Purpose:** Wrapper for Klaviyo marketing API

**Key Methods:**

| Method | Description | Returns |
|--------|-------------|---------|
| `get_profile_by_email(email)` | Find profile by email | List of profiles or None |
| `create_profile(...)` | Create new profile | Profile dict |
| `create_event(event_data)` | Post event to profile | Response |
| `add_profile_to_list(profile_id, list_id)` | Add to list | Response |
| `remove_profile_from_list(profile_id, list_id)` | Remove from list | Response |

**Usage Example:**
```python
from classes.api_client_klaviyo import KlaviyoAPI
from classes.config.klaviyo_config import KlaviyoConfig

klaviyo = KlaviyoAPI(KlaviyoConfig())

# Find or create profile
profiles = klaviyo.get_profile_by_email("customer@example.com")
if not profiles:
    profile = klaviyo.create_profile(email, first_name, last_name, ...)

# Create event
event = {
    "data": {
        "type": "event",
        "attributes": {
            "profile": {"id": profile_id},
            "metric": {"name": "CPAP Machine Purchase"},
            ...
        }
    }
}
klaviyo.create_event(event)
```

---

## Domain Classes

Domain classes implement business logic using Domain-Driven Design principles.

### InvoicePoster (`jobs/domains/invoice_poster.py`)

**Purpose:** Handles posting Lightspeed sales as invoices to MYOB with full idempotency

**Responsibilities:**
- Check if invoice already synced (Supabase + MYOB double-check)
- Validate customer exists in MYOB (create if needed)
- Validate all product SKUs exist in MYOB
- Transform Lightspeed sale to MYOB invoice format
- Post invoice and payments to MYOB
- Track all statuses in Supabase

**Key Methods:**

```python
class InvoicePoster:
    def __init__(self, myob_api, lightspeed_api, supabase_tracker):
        self.myob = myob_api
        self.ls = lightspeed_api
        self.tracker = supabase_tracker
        self.sale_mapper = SaleMapper()

    def post_invoice_with_tracking(self, sale, customer, products,
                                   registers, customer_groups):
        """
        Post a single invoice with full tracking

        Returns: (success: bool, message: str, myob_invoice_id: str)
        """
        # 1. Check Supabase tracking (idempotency)
        # 2. Double-check MYOB directly
        # 3. Mark as PENDING
        # 4. Validate customer
        # 5. Validate products
        # 6. Map sale to MYOB format
        # 7. Post invoice
        # 8. Release invoice
        # 9. Post payments
        # 10. Mark SUCCESS or FAIL

    def post_invoices_batch(self, sales, customers, products,
                           registers, customer_groups):
        """
        Post multiple invoices with summary

        Returns: dict with success/error/skip counts
        """
```

**Invoice Posting Flow:**

```
┌─────────────────────────────────────────────────────────┐
│  1. Check Supabase: is_already_synced(sale_id)?        │
│     YES → Skip (return already_synced)                  │
│     NO  → Continue                                      │
├─────────────────────────────────────────────────────────┤
│  2. Check MYOB: get_invoice_by_id(sale_id)?            │
│     YES → Update Supabase, Skip                         │
│     NO  → Continue                                      │
├─────────────────────────────────────────────────────────┤
│  3. mark_invoice_pending(sale_id)                       │
│     [Supabase: status = PENDING]                        │
├─────────────────────────────────────────────────────────┤
│  4. Validate customer in MYOB                           │
│     get_customer_id() → exists? YES                     │
│                      → exists? NO → create_customer()   │
├─────────────────────────────────────────────────────────┤
│  5. Validate all product SKUs                           │
│     For each line item:                                 │
│       get_inventory(sku) → exists? YES                  │
│                          → exists? NO → FAIL            │
├─────────────────────────────────────────────────────────┤
│  6. Map sale to MYOB format                             │
│     SaleMapper.map_lightspeed_sale_to_myob()           │
├─────────────────────────────────────────────────────────┤
│  7. Post invoice to MYOB                                │
│     post_invoice() → sale_order_id                      │
├─────────────────────────────────────────────────────────┤
│  8. Release invoice                                     │
│     release_invoice(guid)                               │
├─────────────────────────────────────────────────────────┤
│  9. Post payments                                       │
│     For each payment:                                   │
│       post_payment() → payment_guid                     │
│       release_payment(payment_guid)                     │
├─────────────────────────────────────────────────────────┤
│  10. Mark success in Supabase                           │
│      mark_invoice_success(sale_id, invoice_id)          │
│      [Supabase: status = SUCCESS]                       │
└─────────────────────────────────────────────────────────┘
```

**Usage:**
```python
from jobs.domains.invoice_poster import InvoicePoster

poster = InvoicePoster(myob_api, lightspeed_api, tracker)

# Post single invoice
success, message, invoice_id = poster.post_invoice_with_tracking(
    sale, customer, products, registers, customer_groups
)

# Post batch
results = poster.post_invoices_batch(
    sales, customers, products, registers, customer_groups
)
# Returns: {'success_count': 10, 'error_count': 0, 'skip_count': 2, ...}
```

### CustomerManager (`jobs/domains/customer_manager.py`)

**Purpose:** Manages Klaviyo profile creation and lookup from multiple sources

**Supports:**
- Lightspeed customers
- Homebase patients

**Key Methods:**

```python
class CustomerManager:
    def __init__(self):
        self.klaviyo = KlaviyoAPI(Config())
        self.lightspeed = LightspeedAPI(Config())
        self.customer_groups = self.lightspeed.get_customer_groups()

    def get_or_create_profile(self, customer_data, source='lightspeed'):
        """
        Find existing profile or create new one

        Args:
            customer_data: Customer/patient data
            source: 'lightspeed' or 'homebase'

        Returns:
            Klaviyo profile dict
        """

    def create_profile_from_lightspeed(self, customer):
        """Create Klaviyo profile from Lightspeed customer"""

    def get_create_profile_from_homebase(self, employee):
        """Create Klaviyo profile from Homebase patient"""
```

### EventBuilder (`jobs/domains/event_builder.py`)

**Purpose:** Builds Klaviyo event payloads for different sync types

**Key Methods:**

```python
class EventBuilder:
    def build_sale_event(self, sale, profile_id, event_name,
                        sku_list, outlet_name):
        """
        Build Klaviyo event for a sale

        Returns:
            Event payload dict ready for Klaviyo API
        """
```

### SalesFilter (`jobs/domains/sales_filter.py`)

**Purpose:** Filters sales by product SKU categories

**Configuration Sources:**
- Hardcoded SKU lists (legacy)
- Supabase `product_configs` table (modern)

**Key Methods:**

```python
class SalesFilter:
    def __init__(self, config_source='supabase', supabase_client=None):
        self.configs = self._load_configs()

    def get_filter_config(self, sync_type):
        """Get SKU list and event name for sync type"""

    def filter_by_skus(self, sales, sku_list):
        """Filter sales containing any SKU from list"""
```

**Supported Sync Types:**
- `cpap_machines` - CPAP device purchases
- `cpap_trials` - Trial equipment
- `post_study_consults` - Post-sleep-study consultations
- `sleep_studies` - Sleep study bookings

---

## Utilities

### Mappers (`utils/mappers/`)

#### SaleMapper (`sale_mapper.py`)

**Purpose:** Transforms Lightspeed sales to MYOB invoice format

**Key Method:**

```python
class SaleMapper:
    @staticmethod
    def map_lightspeed_sale_to_myob(sale, myob_customer_id, branch,
                                    products, registers, lightspeed_api,
                                    myob_session):
        """
        Transform Lightspeed sale to MYOB Advanced invoice payload

        Returns:
            MYOB invoice payload dict
        """
```

**Transformation:**
```
Lightspeed Sale              MYOB Invoice
├─ id                    →  ExternalRef
├─ receipt_number        →  OrderNo
├─ sale_date            →  Date
├─ customer_id          →  Customer.value (mapped to MYOB customer)
├─ register_id          →  Branch.value (mapped to warehouse)
├─ line_items[]         →  Details[]
│  ├─ product_id        →    InventoryID (mapped via SKU)
│  ├─ quantity          →    Qty
│  ├─ unit_price        →    UnitPrice
│  └─ discount          →    DiscountPercent
├─ payments[]           →  (Separate payment posting)
└─ total_price          →  (Calculated from Details)
```

#### PaymentMapper (`payment_mapper.py`)

**Purpose:** Consolidates multiple payment methods into MYOB format

**Why Needed:** Lightspeed can have multiple payments of same type (e.g., 3 separate "Cash" payments), but MYOB prefers consolidated payments.

**Key Method:**

```python
class PaymentMapper:
    @staticmethod
    def consolidate_payments(sale, shopify_api=None):
        """
        Consolidate payments by method

        Example:
            Input:  [Cash $10, Cash $5, EFTPOS $20]
            Output: [Cash $15, EFTPOS $20]

        Returns:
            List of consolidated payment dicts
        """
```

**Payment Method Mapping:**
```
Lightspeed → MYOB
├─ Cash → Cash
├─ EFTPOS → EFTPOS
├─ Credit Card → Credit Card
├─ PayPal → PayPal
├─ Afterpay → Afterpay
├─ ZipPay → ZipPay
├─ On Account → On Account
└─ Other → Cash (default)
```

#### BranchMapper (`branch_mapper.py`)

**Purpose:** Maps Lightspeed register/branch codes to MYOB warehouse IDs

**Key Method:**

```python
class BranchMapper:
    @staticmethod
    def map_branch_to_warehouse(branch):
        """
        Map branch code to MYOB warehouse

        Example:
            "QGOL" → "GOLDCSTORE"
            "ONLI" → "DC BUNDALL"

        Returns:
            Warehouse ID string
        """
```

**Branch Mappings:** (30+ locations)
```
QGOL → GOLDCSTORE
ONLI → DC BUNDALL
QBUN → BUNDALLSTORE
NSYD → NORTHSYDSTORE
... (see code for full list)
```

### Decorators (`utils/decorator.py`)

**Purpose:** Retry logic and rate limiting for API calls

**Key Decorators:**

```python
@retry_on_failure(max_attempts=3, delay=2)
def api_call():
    """Retries with exponential backoff"""
    pass

@myob_operation_delay()
def myob_api_call():
    """Adds delay to prevent MYOB rate limiting"""
    pass
```

### Logging (`utils/logging.py`)

**Purpose:** Comprehensive logging utilities

**Key Functions:**

```python
def setup_logger_with_file(job_name, logs_dir="logs", enable_colors=True):
    """
    Create logger with both file and console output

    File: logs/{job_name}_{timestamp}.log
    Console: Colored output (if supported)
    """

def log_section_start(logger, section_name):
    """Log formatted section header"""

def log_section_end(logger, section_name):
    """Log formatted section footer"""
```

---

## Tracking System

### Supabase Database Schema

#### Table: `sync_items`

**Purpose:** Unified tracking for all sync workflows (Klaviyo + MYOB + Homebase)

**Columns:**

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `id` | INT8 | Auto-increment PK | 1, 2, 3... |
| `job_type` | TEXT | Workflow identifier | `MYOB_SYNC`, `lightspeed_cpap_machines_to_klaviyo` |
| `source` | TEXT | Data source | `LIGHTSPEED`, `HOMEBASE` |
| `external_id` | TEXT | Sale/Receipt/Patient ID | `72ca9a65-1d74-99c5-11f0-c5bf5dee6da7` |
| `status` | TEXT | Current status | `PENDING`, `SUCCESS`, `FAIL` |
| `target_ref` | TEXT | Destination reference | MYOB: `RIN00756794`, Klaviyo: `01AB2C3D...` |
| `created_at` | TIMESTAMP | First sync attempt | `2025-12-10T10:30:00Z` |
| `updated_at` | TIMESTAMP | Last update | `2025-12-10T10:35:00Z` |
| `error_message` | TEXT | Error details (if failed) | `Product SKU XYZ not found in MYOB` |
| `retry_count` | INT8 | Number of retry attempts | 0, 1, 2... |
| `last_error_code` | TEXT | Error code (if failed) | `404`, `500` |

**Constraints:**
- Primary Key: `id`
- Unique: `(job_type, source, external_id)`
- Indexes: `updated_at DESC`, `status`

**Job Types:**

| job_type | Description | Target |
|----------|-------------|--------|
| `MYOB_SYNC` | MYOB invoice sync | MYOB Advanced |
| `lightspeed_cpap_machines_to_klaviyo` | CPAP purchase events | Klaviyo |
| `lightspeed_cpap_trials_to_klaviyo` | Trial events | Klaviyo |
| `lightspeed_post_study_consults_to_klaviyo` | Consult events | Klaviyo |
| `lightspeed_sleep_studies_to_klaviyo` | Sleep study events | Klaviyo |
| `homebase_patients_to_klaviyo` | Patient referrals | Klaviyo |

#### Table: `product_configs`

**Purpose:** Configuration for Klaviyo sync SKU filtering

**Columns:**

| Column | Type | Description |
|--------|------|-------------|
| `id` | INT | Primary key |
| `sync_type` | TEXT | Sync type identifier |
| `category_name` | TEXT | Product category name |
| `event_name` | TEXT | Klaviyo event name |
| `skus` | JSON | Array of product IDs |
| `list_id` | TEXT | Klaviyo list ID (optional) |

**Not Used By:** MYOB sync (posts all sales, no filtering)

### SupabaseTrackingDB (`classes/tracking_supabase.py`)

**Purpose:** Low-level Supabase tracking operations

**Key Methods:**

```python
class SupabaseTrackingDB:
    def __init__(self, url, api_key, table="sync_items"):
        self.supabase = create_client(url, api_key)
        self.table = table

    def upsert_pending(self, job_type, source, external_id):
        """Mark item as PENDING (create if doesn't exist)"""

    def mark_success(self, job_type, source, external_id, target_ref=None):
        """Mark item as SUCCESS (upsert)"""

    def mark_failure(self, job_type, source, external_id,
                    error_message, error_code=None, increment_retry=True):
        """Mark item as FAIL (upsert, increment retry count)"""

    def get_item(self, job_type, source, external_id):
        """Get sync status for specific item"""

    def list_items(self, job_type=None, status=None, limit=100):
        """Query sync items with filters"""

    def get_pending_items(self, job_type, limit=100):
        """Get all pending items for retry"""
```

**Status Enum:**
```python
class SyncStatus(str, Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAIL = "FAIL"
```

**Important:** Uses `upsert()` with `on_conflict="job_type,source,external_id"` to handle both creates and updates.

### MYOBSyncTracker (`classes/tracking_myob.py`)

**Purpose:** MYOB-specific wrapper around `SupabaseTrackingDB`

**Pre-configured:**
- `job_type = "MYOB_SYNC"`
- `source = "LIGHTSPEED"`

**Key Methods:**

```python
class MYOBSyncTracker:
    def __init__(self, supabase_url, supabase_key):
        self.db = SupabaseTrackingDB(supabase_url, supabase_key)
        self.job_type = "MYOB_SYNC"
        self.source = "LIGHTSPEED"

    def mark_invoice_pending(self, sale_id):
        """Mark sale as PENDING"""

    def mark_invoice_success(self, sale_id, myob_invoice_ref):
        """Mark sale as SUCCESS with MYOB invoice ID"""

    def mark_invoice_failed(self, sale_id, error_message, error_code=None):
        """Mark sale as FAILED with error details"""

    def is_already_synced(self, sale_id):
        """Check if sale already successfully synced (idempotency)"""

    def get_sync_status(self, sale_id):
        """Get full sync status record"""

    def get_failed_sales(self, max_retries=3):
        """Get sales that failed sync (for retry jobs)"""

    def get_sync_summary(self):
        """Get counts: {pending, success, failed, total}"""
```

**Usage:**
```python
from classes.tracking_myob import MYOBSyncTracker

tracker = MYOBSyncTracker(SUPABASE_URL, SUPABASE_API_KEY)

# Before processing
if tracker.is_already_synced(sale_id):
    skip()

# Start processing
tracker.mark_invoice_pending(sale_id)

# After success
tracker.mark_invoice_success(sale_id, "RIN00756794")

# After failure
tracker.mark_invoice_failed(sale_id, "Product not found")

# Get summary
summary = tracker.get_sync_summary()
# {'pending': 5, 'success': 100, 'failed': 2, 'total': 107}
```

---

## Workflows

### MYOB Sync Workflow (`jobs/sync_myob.py`)

**Purpose:** Complete Lightspeed → MYOB invoice sync orchestrator

**Flow:**

```python
class SyncMyob:
    def __init__(self, date_from=None, date_to=None):
        # 1. Initialize configuration
        self.config = MYOBConfig()

        # 2. Set date range (defaults: 3 days ago to yesterday)
        self.date_from = date_from or ...
        self.date_to = date_to or ...

        # 3. Initialize API clients
        self.lightspeed = LightspeedAPI(self.config)
        self.myob = MYOBAPI(self.config)
        self.tracker = MYOBSyncTracker(...)

        # 4. Initialize domain modules
        self.invoice_poster = InvoicePoster(...)

        # 5. Fetch reference data
        self.products = self._fetch_products()
        self.registers = self._fetch_registers()
        self.customer_groups = self._fetch_customer_groups()

    def run(self):
        """Execute complete MYOB sync workflow"""
        # 1. Fetch sales from Lightspeed
        sales = self._fetch_sales()

        # 2. Fetch customers
        customers = self._fetch_customers(sales)

        # 3. Login to MYOB
        self.myob.login()

        try:
            # 4. Post invoices (InvoicePoster handles tracking)
            results = self.invoice_poster.post_invoices_batch(
                sales, customers, products, registers, customer_groups
            )

            # 5. Return summary
            return results

        finally:
            # 6. Always logout
            self.myob.logout()
```

**Execution:**
```bash
# Via main.py
python main.py --myob --date_from 2025-11-01 --date_to 2025-11-30

# Direct execution
python jobs/sync_myob.py --date_from 2025-11-01 --date_to 2025-11-30
```

**Results:**
```python
{
    'success_count': 10,
    'error_count': 1,
    'skip_count': 3,
    'success': [{...}],      # List of successful syncs
    'errors': [{...}],       # List of errors
    'skipped': [{...}]       # List of skipped (already synced)
}
```

### Klaviyo Sync Workflow (`jobs/sync_sales.py`)

**Purpose:** Lightspeed → Klaviyo event sync with SKU filtering

**Flow:**

```python
class SyncSales:
    def __init__(self, start_date=None, end_date=None, use_supabase_configs=True):
        # 1. Set date range
        self.start_date = start_date or (3 days ago)
        self.end_date = end_date or (yesterday)

        # 2. Initialize tracking
        self.tracking_db = SupabaseTrackingDB(...)

        # 3. Initialize domain modules
        self.sales_retriever = SalesRetriever()
        self.sales_filter = SalesFilter(config_source='supabase', ...)
        self.customer_manager = CustomerManager()
        self.event_builder = EventBuilder()
        self.list_manager = ListManager()

        # 4. Fetch sales
        self.sales = self.sales_retriever.get_sales('lightspeed', ...)

    def process_sync(self, sync_type):
        """Generic sync processor for any product category"""
        # 1. Get filter config (SKUs, event name)
        config = self.sales_filter.get_filter_config(sync_type)

        # 2. Filter sales by SKUs
        filtered_sales = self.sales_filter.filter_by_skus(self.sales, config['skus'])

        # 3. Process each sale
        for sale in filtered_sales:
            external_id = sale['receipt_number']

            # Idempotency check
            if self.tracking_db.get_item(...).status == 'SUCCESS':
                skip()

            # Mark pending
            self.tracking_db.upsert_pending(...)

            # Get customer
            customer = self.lightspeed.get_customer_by_id(sale['customer_id'])

            # Find or create Klaviyo profile
            profile = self.customer_manager.get_or_create_profile(customer)

            # Build and post event
            event = self.event_builder.build_sale_event(sale, profile_id, ...)
            self.klaviyo.create_event(event)

            # Add to list
            self.list_manager.add_to_list(profile_id, list_id)

            # Mark success
            self.tracking_db.mark_success(..., target_ref=profile_id)

    # Convenience methods
    def filter_cpap_machines(self):
        return self.process_sync('cpap_machines')

    def filter_cpap_trials(self):
        return self.process_sync('cpap_trials')

    def filter_post_study_consults(self):
        return self.process_sync('post_study_consults')

    def filter_sleep_studies(self):
        return self.process_sync('sleep_studies')
```

**Execution:**
```bash
python main.py --klaviyo --date_from 2025-11-01 --date_to 2025-11-30
```

**Note:** In `main.py`, sync jobs are commented out. Uncomment desired jobs:
```python
# Uncomment the jobs you want to run:
results = filter_sales_instance.filter_cpap_machines()
results = filter_sales_instance.filter_cpap_trials()
```

---

## Testing

### Test Files

#### `tests/test_myob_connection.py`

**Purpose:** Test MYOB infrastructure components

**Tests:**

1. **Config Helpers Test**
   ```python
   def test_config_helpers():
       config = MYOBConfig()
       assert config.get_default_date_from()  # 3 days ago
       assert config.get_logs_dir()           # logs/ exists
   ```

2. **Branch Mapper Test**
   ```python
   def test_branch_mapper():
       warehouse = BranchMapper.map_branch_to_warehouse("QGOL")
       assert warehouse == "GOLDCSTORE"
   ```

3. **MYOB Connection Test**
   ```python
   def test_myob_connection():
       myob = MYOBAPI(MYOBConfig())
       myob.login()   # Should succeed
       myob.logout()  # Should succeed
   ```

**Run Tests:**
```bash
pytest tests/test_myob_connection.py -v
```

**Expected Output:**
```
tests/test_myob_connection.py::test_config_helpers PASSED       [33%]
tests/test_myob_connection.py::test_branch_mapper PASSED        [66%]
tests/test_myob_connection.py::test_myob_connection PASSED     [100%]

======= 3 passed in 5.23s =======
```

---

## Deployment

### Running the CLI

**Main Entry Point:** `main.py`

```bash
# View help
python main.py --help

# View sync dashboard
python main.py --dashboard

# Run MYOB sync (default: last 3 days)
python main.py --myob

# Run MYOB sync with specific dates
python main.py --myob --date_from 2025-11-01 --date_to 2025-11-30

# Run Klaviyo sync (default: last 3 days)
python main.py --klaviyo

# Run Klaviyo sync with specific dates
python main.py --klaviyo --date_from 2025-11-01 --date_to 2025-11-30
```

### Python Dashboard

**Quick Stats Script:** `dashboard_sync.py`

```bash
python dashboard_sync.py
```

**Features:**
- Overall statistics (total, success, pending, failed)
- Workflow health status
- Sync activity by date (last 7 days)
- Top 5 error messages

**Summary Script:** `get_sync_summary.py`

```bash
# Show summary
python get_sync_summary.py

# Show summary + failed items
python get_sync_summary.py --failed --limit 10
```

### React Dashboard

**Location:** `tracking-dashboard/`

**Start Development Server:**
```bash
cd tracking-dashboard
npm install  # First time only
npm start
```

**Access:** http://localhost:3000

**Features:**
- Real-time sync item table
- Search by ID, job type, source
- Filter by status (All, Success, Failed, Pending)
- Statistics cards
- Refresh button for live updates
- Color-coded status badges

**Production Build:**
```bash
cd tracking-dashboard
npm run build
```

Serves from `build/` folder.

### Scheduling Automated Syncs

**Example Cron Jobs (Linux/Mac):**

```bash
# Daily MYOB sync at 6 AM
0 6 * * * cd /path/to/CPAP-Sync && python main.py --myob

# Daily Klaviyo sync at 7 AM
0 7 * * * cd /path/to/CPAP-Sync && python main.py --klaviyo
```

**Windows Task Scheduler:**

1. Open Task Scheduler
2. Create Basic Task
3. Trigger: Daily at desired time
4. Action: Start a program
   - Program: `python`
   - Arguments: `main.py --myob`
   - Start in: `C:\repos\CPAP-Sync`

---

## Troubleshooting

### Common Issues

#### Issue: "No module named 'classes'"

**Cause:** Not running from project root directory

**Solution:**
```bash
cd c:\repos\CPAP-Sync
python main.py --myob
```

#### Issue: "MYOB login failed"

**Cause:** Invalid credentials or network issue

**Solution:**
1. Check `.env` file has correct credentials
2. Test MYOB credentials manually
3. Check firewall/network access to MYOB URL

#### Issue: "Supabase connection failed"

**Cause:** Invalid Supabase credentials or network

**Solution:**
1. Verify `SUPABASE_URL` and `SUPABASE_API_KEY` in `.env`
2. Test Supabase access from browser
3. Check if table `sync_items` exists

#### Issue: "Product SKU not found in MYOB"

**Cause:** Product doesn't exist in MYOB inventory

**Solution:**
1. Add product to MYOB inventory with matching SKU
2. Or exclude sale from sync
3. Check `error_message` in Supabase for specific SKU

#### Issue: "Duplicate invoice in MYOB"

**Cause:** Shouldn't happen with idempotency checks

**Solution:**
1. Check Supabase `sync_items` for sale_id
2. Verify `is_already_synced()` is called
3. Check MYOB for invoice with `ExternalRef = sale_id`

### Logging

**Log Location:** `logs/` directory

**Log Files:**
- `MYOB_Sync_YYYY-MM-DD_HH-MM-SS.log`
- `SyncSales_YYYY-MM-DD_HH-MM-SS.log`
- `SyncMyob_YYYY-MM-DD_HH-MM-SS.log`

**View Recent Logs:**
```bash
# Windows
type logs\MYOB_Sync_*.log | more

# Linux/Mac
tail -f logs/MYOB_Sync_*.log
```

### Database Queries

**Check Sync Status:**
```sql
-- Supabase SQL Editor
SELECT job_type, status, COUNT(*)
FROM sync_items
GROUP BY job_type, status
ORDER BY job_type;
```

**Find Failed Items:**
```sql
SELECT * FROM sync_items
WHERE status = 'FAIL'
ORDER BY updated_at DESC
LIMIT 10;
```

**Find Specific Sale:**
```sql
SELECT * FROM sync_items
WHERE external_id = '72ca9a65-1d74-99c5-11f0-c5bf5dee6da7';
```

---

## Appendix

### Git Commit History

Key commits:
- `69621a6` - feat: Add MYOB sync infrastructure with Supabase tracking
- `dc8c942` - idemoptency check logic add in sync_sales.py and homebase_sync.py
- `b8fdfeb` - sync Supabase - Frontend using React
- `0d3a317` - centralized logging file - simple SQLite Database
- `2316089` - moved + tested 2 jobs from old repos

### Contributors

- Development Team
- Claude Sonnet 4.5 (AI Assistant)

### License

Proprietary - CPAP Direct / 2Gen IT

---

**Last Updated:** January 14, 2026
**Version:** 1.0
**Maintained By:** Development Team
