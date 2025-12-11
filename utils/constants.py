from typing import Final 
import os

# ============================================================================
# For Klaviyo Sync
# ============================================================================
DS_CUSTOMER_MASTER_LIST_ID: Final[str] = os.getenv('DS_CUSTOMER_MASTER_LIST_ID', 'V3s9Uu')
MASTER_CUSTOMER_LIST_ID: Final[str] = os.getenv('MASTER_CUSTOMER_LIST_ID', 'Yd9Dcu')
LEADS_LIST_ID: Final[str] = os.getenv('LEADS_LIST_ID', 'RqYzKR')

# ============================================================================
# For MYOB Sync
# ============================================================================

# For Supabase
SUPABASE_URL: Final[str] = os.getenv('SUPABASE_URL', 'https://eddkursiymvbdzmtxyuf.supabase.co')
SUPABASE_API_KEY: Final[str] = os.getenv('SUPABASE_API_KEY', 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImVkZGt1cnNpeW12YmR6bXR4eXVmIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjUzMTE5NjIsImV4cCI6MjA4MDg4Nzk2Mn0._5nKg8Q65Lxc7v5QbCZ4hTzo2EdqBVmYnCO4JKXf-zo')

