import logging
from datetime import datetime

class LoggingSetup:
    @staticmethod
    def setup_logger(job_name):
        # Create timestamped log filename
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_filename = f"{job_name}_{timestamp}.log"

        # Add color formatting to log levels
        logging.addLevelName(logging.WARNING, "\033[1;31m%s\033[1;0m" % logging.getLevelName(logging.WARNING))
        logging.addLevelName(logging.ERROR, "\033[1;41m%s\033[1;0m" % logging.getLevelName(logging.ERROR))
        logging.addLevelName(logging.CRITICAL, "\033[1;41m%s\033[1;0m" % logging.getLevelName(logging.CRITICAL))

        # Get or create logger
        logger = logging.getLogger(job_name)
        logger.setLevel(logging.INFO)

        # Clear existing handlers
        logger.handlers.clear()

        # file handler for capturing INFO and above level logs
        file_handler = logging.FileHandler(f"logs/{log_filename}")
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
        logging.getLogger().setLevel(logging.INFO)
        logger.propagate = False

        return logger