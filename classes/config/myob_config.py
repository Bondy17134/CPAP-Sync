"""
Centralized configuration and constants for CPAP-LS MYOB Sync
"""
from datetime import datetime, timedelta
import os

class MYOBConfig:
    def __init__(self, env_file=".env"):
        from dotenv import load_dotenv
        load_dotenv(env_file, override=True)
        self.lightspeed_myob_token = os.environ.get("LIGHTSPEED_MYOB_TOKEN")
        self.lightspeed_myob_url = os.environ.get("LIGHTSPEED_MYOB_URL")
        # Add klaviyo attributes as None for compatibility with LightspeedAPI
        self.lightspeed_klaviyo_token = None
        self.lightspeed_klaviyo_url = None
        self.myob_username = os.environ.get("MYOB_USERNAME")
        self.myob_password = os.environ.get("MYOB_PASSWORD")
        self.myob_tenant = os.environ.get("MYOB_TENANT")
        self.shopify_token = os.environ.get("SHOPIFY_TOKEN")
        self.shopify_url = os.environ.get("SHOPIFY_URL") 

        self.DEFAULT_DAYS_BACK = 3  
        self.DEFAULT_DAYS_OFFSET = 1 

        self.LOGS_DIR = "logs"
        self.CSV_AUDIT_FILENAME_TEMPLATE = "lightspeed_sales_audit_{timestamp}.csv"
        self.JSON_LOG_FILENAME_TEMPLATE = "lightspeed_sales_structured_{timestamp}.jsonl"
        self.DAILY_SUMMARY_FILENAME = "daily_summary.csv"
        self.DETAILED_SUMMARY_FILENAME = "detailed_summary.csv"
        self.JSON_SUMMARY_FILENAME_TEMPLATE = "summary_{timestamp}.json"
    # ============================================================================
    # Date Configuration
    # ============================================================================

    def get_default_date_from(self):
        """Get default start date (3 days ago)"""
        return (datetime.today() - timedelta(days=self.DEFAULT_DAYS_BACK)).strftime('%Y-%m-%d')

    def get_default_date_to(self):
        """Get default end date (yesterday)"""
        return (datetime.today() - timedelta(days=self.DEFAULT_DAYS_OFFSET)).strftime('%Y-%m-%d')


    # ============================================================================
    # File Paths
    # ============================================================================
    def get_logs_dir(self):
        """Ensure logs directory exists and return path"""
        os.makedirs(self.LOGS_DIR, exist_ok=True)
        return self.LOGS_DIR

    def get_csv_audit_path(self, timestamp=None):
        """Generate CSV audit file path with timestamp"""
        if timestamp is None:
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        filename = self.CSV_AUDIT_FILENAME_TEMPLATE.format(timestamp=timestamp)
        return os.path.join(self.get_logs_dir(), filename)

    def get_json_log_path(self, timestamp=None):
        """Generate JSON structured log file path with timestamp"""
        if timestamp is None:
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        filename = self.JSON_LOG_FILENAME_TEMPLATE.format(timestamp=timestamp)
        return os.path.join(self.get_logs_dir(), filename)

    def get_daily_summary_path(self):
        """Get path to daily summary CSV (appended to daily)"""
        return os.path.join(self.get_logs_dir(), self.DAILY_SUMMARY_FILENAME)

    def get_detailed_summary_path(self):
        """Get path to detailed summary CSV"""
        return os.path.join(self.get_logs_dir(), self.DETAILED_SUMMARY_FILENAME)

    def get_json_summary_path(self, timestamp=None):
        """Generate JSON summary file path with timestamp"""
        if timestamp is None:
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        filename = self.JSON_SUMMARY_FILENAME_TEMPLATE.format(timestamp=timestamp)
        return os.path.join(self.get_logs_dir(), filename)

class Status:
        """Sale processing status constants"""
        SUCCESS = "SUCCESS"
        ERROR = "ERROR"
        SKIPPED = "SKIPPED"
        WARNING = "WARNING"

        # ============================================================================
        # CSV Headers
        # ============================================================================
        CSV_AUDIT_HEADERS = ['timestamp', 'sale_id', 'receipt_number', 'status', 'message']

        # ============================================================================
        # Delay/Sleep Configuration
        # ============================================================================
        MYOB_OPERATION_DELAY = 3  # seconds between MYOB operations
        API_RETRY_DELAY = 2  # seconds between retries
        MAX_RETRIES = 3  # maximum number of retry attempts

        