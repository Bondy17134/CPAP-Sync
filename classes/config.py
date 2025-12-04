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

class Config:
    def __init__(self, env_file=".env"):
        load_dotenv(env_file, override=True)
        self.lightspeed_token = os.environ.get("LIGHTSPEED_TOKEN")
        self.lightspeed_url = os.environ.get("LIGHTSPEED_URL")
        self.klaviyo_token = os.environ.get("KLAVIYO_KEY")
        self.homebase_user = os.environ.get("HOMEBASE_USER")
        self.homebase_password = os.environ.get("HOMEBASE_PASSWORD")
        self.homebase_url = os.environ.get("HOMEBASE_URL")