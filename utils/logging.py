"""
Comprehensive logging utilities for CPAP-Sync
Provides standardized logging setup, section logging, CSV audit logging, and decorators
"""
import logging
import sys
import csv
import time
import os
from datetime import datetime
from functools import wraps


# ============================================================================
# Standard Logging Setup
# ============================================================================

def setup_logging(level=logging.INFO, format_string=None):
    """
    Setup standardized logging configuration for console output

    Args:
        level: Logging level (default: INFO)
        format_string: Custom format string (default: timestamp + level + message)
    """
    if format_string is None:
        format_string = '%(asctime)s [%(levelname)s] %(message)s'

    logging.basicConfig(
        level=level,
        format=format_string,
        handlers=[logging.StreamHandler(sys.stdout)]
    )


def setup_logger_with_file(job_name, logs_dir="logs", enable_colors=True):
    """
    Setup logger with both file and console output
    Creates timestamped log files

    Args:
        job_name: Name of the job (used for logger name and log filename)
        logs_dir: Directory for log files (default: "logs")
        enable_colors: Enable color formatting in console (default: True)

    Returns:
        Logger instance configured with file and stream handlers
    """
    # Ensure logs directory exists
    os.makedirs(logs_dir, exist_ok=True)

    # Create timestamped log filename
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_filename = f"{job_name}_{timestamp}.log"
    log_path = os.path.join(logs_dir, log_filename)

    # Add color formatting to log levels (only for console)
    if enable_colors:
        logging.addLevelName(logging.WARNING, "\033[1;31m%s\033[1;0m" % logging.getLevelName(logging.WARNING))
        logging.addLevelName(logging.ERROR, "\033[1;41m%s\033[1;0m" % logging.getLevelName(logging.ERROR))
        logging.addLevelName(logging.CRITICAL, "\033[1;41m%s\033[1;0m" % logging.getLevelName(logging.CRITICAL))

    # Get or create logger
    logger = logging.getLogger(job_name)
    logger.setLevel(logging.INFO)

    # Clear existing handlers to avoid duplicates
    logger.handlers.clear()

    # File handler for capturing INFO and above level logs
    file_handler = logging.FileHandler(log_path)
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    # Stream handler for terminal output
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_formatter = logging.Formatter('%(levelname)s - %(message)s')
    stream_handler.setFormatter(stream_formatter)
    logger.addHandler(stream_handler)

    logger.propagate = False

    return logger


def get_logger(name):
    """Get a logger instance with the given name"""
    return logging.getLogger(name)


# ============================================================================
# Section Logging (Separator Lines)
# ============================================================================

def log_separator(logger, char="=", length=80, level=logging.INFO):
    """
    Log a separator line

    Args:
        logger: Logger instance
        char: Character to use for separator (default: "=")
        length: Length of separator line (default: 80)
        level: Logging level (default: INFO)
    """
    separator = char * length
    if level == logging.INFO:
        logger.info(separator)
    elif level == logging.ERROR:
        logger.error(separator)
    elif level == logging.WARNING:
        logger.warning(separator)
    else:
        logger.debug(separator)


def log_section_start(logger, title, length=80):
    """
    Log the start of a section with title

    Args:
        logger: Logger instance
        title: Section title
        length: Length of separator line (default: 80)
    """
    log_separator(logger, "=", length)
    logger.info(title)
    log_separator(logger, "=", length)


def log_section_end(logger, title, length=80):
    """
    Log the end of a section with title

    Args:
        logger: Logger instance
        title: Section title
        length: Length of separator line (default: 80)
    """
    log_separator(logger, "=", length)
    logger.info(title)
    log_separator(logger, "=", length)


def log_subsection(logger, title, length=70):
    """
    Log a subsection divider

    Args:
        logger: Logger instance
        title: Subsection title (optional)
        length: Length of separator line (default: 70)
    """
    logger.info("-" * length)
    if title:
        logger.info(title)


# ============================================================================
# CSV Audit Logging
# ============================================================================

def create_csv_audit_file(csv_path, headers=None):
    """
    Create CSV audit file with headers

    Args:
        csv_path: Path to CSV file
        headers: List of header names (default: standard headers)
    """
    if headers is None:
        headers = ['timestamp', 'sale_id', 'receipt_number', 'status', 'message']

    with open(csv_path, 'w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=headers)
        writer.writeheader()


def log_to_csv_audit(csv_path, sale, status, message=''):
    """
    Log sale processing result to CSV audit file

    Args:
        csv_path: Path to CSV file
        sale: Sale dictionary
        status: Status constant (SUCCESS/ERROR/SKIPPED)
        message: Optional message
    """
    with open(csv_path, 'a', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            sale.get('id', 'N/A'),
            sale.get('receipt_number', 'N/A'),
            status,
            message
        ])


# ============================================================================
# Job Execution Decorator
# ============================================================================

def log_job_execution(job_name):
    """
    Decorator to log job execution with timing

    Args:
        job_name: Name of the job being executed

    Usage:
        @log_job_execution("Fetch Sales from Lightspeed")
        def run(date_from=None, date_to=None):
            # job code here
            return result
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger(func.__module__)

            log_section_start(logger, f"Starting: {job_name}")
            start_time = time.time()

            try:
                result = func(*args, **kwargs)
                elapsed = time.time() - start_time
                log_section_end(logger, f"Job '{job_name}' completed successfully in {elapsed:.2f}s")
                return result
            except Exception as e:
                elapsed = time.time() - start_time
                logger.error("=" * 80)
                logger.error(f"Job '{job_name}' failed after {elapsed:.2f}s: {e}")
                logger.error("=" * 80)
                import traceback
                logger.error(traceback.format_exc())
                raise

        return wrapper
    return decorator


# ============================================================================
# Progress Logging
# ============================================================================

def log_progress(logger, current, total, item_name="items"):
    """
    Log progress for iterative operations

    Args:
        logger: Logger instance
        current: Current item number (1-indexed)
        total: Total number of items
        item_name: Name of items being processed
    """
    percentage = (current / total * 100) if total > 0 else 0
    logger.info(f"Processing {item_name} {current}/{total} ({percentage:.1f}%)")


# ============================================================================
# Backwards Compatibility (for old code)
# ============================================================================

class LoggingSetup:
    """Legacy class for backwards compatibility"""
    @staticmethod
    def setup_logger(job_name):
        return setup_logger_with_file(job_name)
