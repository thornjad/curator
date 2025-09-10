# Logging and error handling module

import logging
import sys
import traceback
import typing
import datetime


class CuratorLogger:
    """Centralized logging for the curator system"""

    def __init__(self, log_level="INFO", log_file=None):
        self.logger = logging.getLogger("curator")
        self.logger.setLevel(getattr(logging, log_level.upper()))

        # Clear existing handlers
        self.logger.handlers.clear()

        # Create formatter
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)

        # File handler (if specified)
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

    def debug(self, message, **kwargs):
        self.logger.debug(message, extra=kwargs)

    def info(self, message, **kwargs):
        self.logger.info(message, extra=kwargs)

    def warning(self, message, **kwargs):
        self.logger.warning(message, extra=kwargs)

    def error(self, message, exception=None, **kwargs):
        if exception:
            self.logger.error(f"{message}: {str(exception)}", extra=kwargs)
            self.logger.debug(traceback.format_exc())
        else:
            self.logger.error(message, extra=kwargs)

    def critical(self, message, exception=None, **kwargs):
        if exception:
            self.logger.critical(f"{message}: {str(exception)}", extra=kwargs)
            self.logger.debug(traceback.format_exc())
        else:
            self.logger.critical(message, extra=kwargs)


class ErrorHandler:
    """Centralized error handling for the curator system"""

    def __init__(self, logger=None):
        self.logger = logger or CuratorLogger()

    def handle_api_error(self, error, context=""):
        self.logger.error(f"API error {context}", exception=error)

    def handle_content_error(self, error, url=""):
        self.logger.error(f"Content processing error for {url}", exception=error)

    def handle_storage_error(self, error, operation=""):
        self.logger.error(f"Storage error during {operation}", exception=error)

    def handle_user_input_error(self, error, input_data=""):
        self.logger.warning(f"User input error: {input_data}", exception=error)

    def handle_config_error(self, error, config_key=""):
        self.logger.error(f"Configuration error for {config_key}", exception=error)

    def handle_network_error(self, error, url=""):
        self.logger.error(f"Network error for {url}", exception=error)

    def handle_ai_error(self, error, operation=""):
        self.logger.error(f"AI error during {operation}", exception=error)

    def handle_operation_error(self, error, operation=""):
        self.logger.error(f"Operation error during {operation}", exception=error)

    def log_system_info(self, info):
        self.logger.info(f"System info: {info}")

    def log_performance_metrics(self, metrics):
        self.logger.info(f"Performance metrics: {metrics}")


class ProgressTracker:
    """Track and log progress of operations"""

    def __init__(self, logger=None):
        self.logger = logger or CuratorLogger()
        self.start_time = None
        self.operations = {}

    def start_operation(self, operation_name):
        self.start_time = datetime.datetime.now()
        self.operations[operation_name] = {
            "start_time": self.start_time,
            "status": "running"
        }
        self.logger.info(f"Started operation: {operation_name}")

    def update_operation(self, operation_name, progress, total, message=""):
        if operation_name in self.operations:
            percentage = (progress / total) * 100
            self.operations[operation_name]["progress"] = progress
            self.operations[operation_name]["total"] = total
            self.operations[operation_name]["percentage"] = percentage

            if message:
                self.logger.info(f"{operation_name}: {progress}/{total} ({percentage:.1f}%) - {message}")
            else:
                self.logger.info(f"{operation_name}: {progress}/{total} ({percentage:.1f}%)")

    def complete_operation(self, operation_name, success=True, message=""):
        if operation_name in self.operations:
            end_time = datetime.datetime.now()
            duration = (end_time - self.operations[operation_name]["start_time"]).total_seconds()

            self.operations[operation_name]["end_time"] = end_time
            self.operations[operation_name]["duration"] = duration
            self.operations[operation_name]["status"] = "completed" if success else "failed"

            status_msg = "completed" if success else "failed"
            if message:
                self.logger.info(f"{operation_name} {status_msg}: {message} (took {duration:.2f}s)")
            else:
                self.logger.info(f"{operation_name} {status_msg} (took {duration:.2f}s)")

    def get_operation_summary(self):
        summary = {}
        for name, data in self.operations.items():
            summary[name] = {
                "status": data.get("status", "unknown"),
                "duration": data.get("duration", 0),
                "progress": data.get("progress", 0),
                "total": data.get("total", 0)
            }
        return summary


def setup_logging(log_level="INFO", log_file=None):
    return CuratorLogger(log_level=log_level, log_file=log_file)


def main():
    """Test the logging system"""
    logger = setup_logging("DEBUG")
    error_handler = ErrorHandler(logger)
    progress_tracker = ProgressTracker(logger)

    print("Testing logging system...")

    # Test basic logging
    logger.info("Testing info logging")
    logger.warning("Testing warning logging")
    logger.error("Testing error logging")

    # Test error handling
    try:
        raise ValueError("Test error")
    except Exception as e:
        error_handler.handle_api_error(e, "test context")

    # Test progress tracking
    progress_tracker.start_operation("test_operation")
    progress_tracker.update_operation("test_operation", 5, 10, "Halfway done")
    progress_tracker.update_operation("test_operation", 10, 10, "Almost done")
    progress_tracker.complete_operation("test_operation", True, "All done")

    # Test system info logging
    error_handler.log_system_info({
        "version": "1.0.0",
        "python_version": "3.11",
        "platform": "macOS"
    })

    # Test performance metrics
    error_handler.log_performance_metrics({
        "articles_processed": 10,
        "avg_processing_time": 2.5,
        "memory_usage": "50MB"
    })

    # Get operation summary
    summary = progress_tracker.get_operation_summary()
    print(f"Operation summary: {summary}")

    print("Logging system test completed")


if __name__ == "__main__":
    main()