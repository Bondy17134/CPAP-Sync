import os
from dotenv import load_dotenv

"""
Purpose: Central configuration manager - loads all API credentials and URLs from environment variables

  What it does:
  - Loads .env file using dotenv library
  - Stores all API credentials and endpoints:
    - Lightspeed API token & URL
    - Klaviyo API token
    - Homebase username, password & URL
"""

class KlaviyoConfig:
    def __init__(self, env_file=".env"):
        load_dotenv(env_file, override=True)
        # For Klaviyo Sync
        self.lightspeed_klaviyo_token = os.environ.get("LIGHTSPEED_KLAVIYO_TOKEN")
        self.lightspeed_klaviyo_url = os.environ.get("LIGHTSPEED_KLAVIYO_URL")
        self.klaviyo_token = os.environ.get("KLAVIYO_KEY")
        self.homebase_user = os.environ.get("HOMEBASE_USER")
        self.homebase_password = os.environ.get("HOMEBASE_PASSWORD")
        self.homebase_url = os.environ.get("HOMEBASE_URL")
        # For MYOB Sync
        self.lightspeed_myob_token = os.environ.get("LIGHTSPEED_MYOB_TOKEN")
        self.lightspeed_myob_url = os.environ.get("LIGHTSPEED_MYOB_URL")
        self.myob_username = os.environ.get("MYOB_USERNAME")
        self.myob_password = os.environ.get("MYOB_PASSWORD")
        self.myob_tenant = os.environ.get("MYOB_TENANT")
        self.shopify_token = os.environ.get("SHOPIFY_TOKEN")
        self.shopify_url = os.environ.get("SHOPIFY_URL")