"""
Retry decorators and delay utilities for CPAP-Sync
Provides retry decorators with backoff strategies and MYOB operation delays
"""
import time
import logging
import requests
from functools import wraps

logger = logging.getLogger(__name__)


# ============================================================================
# Legacy Decorator (for backwards compatibility with old code)
# ============================================================================

def retry_on_exception(max_retries=3, wait_time=2, exceptions=(requests.exceptions.RequestException, requests.exceptions.JSONDecodeError)):
    """
    Legacy retry decorator - kept for backwards compatibility
    Use retry_on_failure() for new code

    Args:
        max_retries: Maximum number of retry attempts
        wait_time: Fixed delay between retries (seconds)
        exceptions: Tuple of exceptions to catch
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            last_exception = None
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    logging.warning(f"Exception encountered: {e}. Retrying in {wait_time} seconds...")
                    last_exception = e
                    retries += 1
                    time.sleep(wait_time)
            raise last_exception
        return wrapper
    return decorator


# ============================================================================
# Modern Retry Decorators (Recommended)
# ============================================================================

def retry_on_failure(max_attempts=3, delay=2, exceptions=(Exception,)):
    """
    Retry decorator with exponential backoff (RECOMMENDED)

    Args:
        max_attempts: Maximum number of retry attempts (default: 3)
        delay: Base delay in seconds (default: 2)
        exceptions: Tuple of exceptions to catch and retry (default: all exceptions)

    Usage:
        @retry_on_failure(max_attempts=3, delay=2)
        def fetch_data():
            # code that might fail
            return data
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            attempt = 1
            while attempt <= max_attempts:
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_attempts:
                        logger.error(f"{func.__name__} failed after {max_attempts} attempts: {e}")
                        raise
                    else:
                        wait_time = delay * attempt  # Exponential backoff
                        logger.warning(
                            f"{func.__name__} failed (attempt {attempt}/{max_attempts}). "
                            f"Retrying in {wait_time}s... Error: {e}"
                        )
                        time.sleep(wait_time)
                        attempt += 1
        return wrapper
    return decorator


def retry_with_custom_backoff(backoff_strategy):
    """
    Retry decorator with custom backoff strategy

    Args:
        backoff_strategy: Function that takes attempt number and returns delay in seconds

    Usage:
        def exponential(attempt):
            return 2 ** attempt

        @retry_with_custom_backoff(exponential)
        def fetch_data():
            # code that might fail
            return data
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            attempt = 1
            while True:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    wait_time = backoff_strategy(attempt)
                    if wait_time is None:  # Signal to stop retrying
                        logger.error(f"{func.__name__} failed after {attempt} attempts: {e}")
                        raise
                    logger.warning(
                        f"{func.__name__} failed (attempt {attempt}). "
                        f"Retrying in {wait_time}s... Error: {e}"
                    )
                    time.sleep(wait_time)
                    attempt += 1
        return wrapper
    return decorator


# ============================================================================
# Delay Helpers
# ============================================================================

def myob_operation_delay(seconds=3):
    """
    Standard delay between MYOB operations

    Args:
        seconds: Delay duration (default: 3 seconds)
    """
    time.sleep(seconds)


def api_retry_delay(attempt=1, base_delay=2):
    """
    Delay before retrying API calls with exponential backoff

    Args:
        attempt: Current attempt number (for exponential backoff)
        base_delay: Base delay in seconds (default: 2)
    """
    delay = base_delay * attempt
    time.sleep(delay)


# ============================================================================
# Context Managers for Operations with Delays
# ============================================================================

class MyobOperationContext:
    """
    Context manager for MYOB operations that need delays

    Usage:
        with MyobOperationContext():
            myob_session.post_invoice(...)
        # Automatically delays 3 seconds after the operation
    """
    def __init__(self, delay_seconds=3):
        self.delay_seconds = delay_seconds

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        _ = exc_val  # Unused but required by context manager protocol
        _ = exc_tb   # Unused but required by context manager protocol
        if exc_type is None:  # Only delay if operation succeeded
            time.sleep(self.delay_seconds)
        return False  # Don't suppress exceptions