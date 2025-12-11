"""
Configuration module for CPAP-Sync
Provides credentials and application settings
"""

# Credentials
from .klaviyo_config import KlaviyoConfig

# MYOB Config Class
from .myob_config import MYOBConfig

# Backwards compatibility alias
Config = KlaviyoConfig

__all__ = [
    # Credentials
    'KlaviyoConfig',
    'Config',  # Legacy alias for KlaviyoConfig

    # MYOB Config
    'MYOBConfig',
]
