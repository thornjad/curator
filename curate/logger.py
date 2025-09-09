"""
Logging and error handling module
Provides centralized logging and error handling for the curator system
"""

import logging
import sys
import traceback
from typing import Optional, Dict, Any
from datetime import datetime
import os


class CuratorLogger:
    """Centralized logging for the curator system"""
    
    def __init__(self, log_level: str = "INFO", log_file: Optional[str] = None):
        """
        Initialize logger
        
        Args:
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_file: Optional log file path
        """
        self.logger = logging.getLogger('curator')
        self.logger.setLevel(getattr(logging, log_level.upper()))
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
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
    
    def debug(self, message: str, **kwargs) -> None:
        """Log debug message"""
        self.logger.debug(message, extra=kwargs)
    
    def info(self, message: str, **kwargs) -> None:
        """Log info message"""
        self.logger.info(message, extra=kwargs)
    
    def warning(self, message: str, **kwargs) -> None:
        """Log warning message"""
        self.logger.warning(message, extra=kwargs)
    
    def error(self, message: str, exception: Optional[Exception] = None, **kwargs) -> None:
        """Log error message"""
        if exception:
            self.logger.error(f"{message}: {str(exception)}", extra=kwargs)
            self.logger.debug(traceback.format_exc())
        else:
            self.logger.error(message, extra=kwargs)
    
    def critical(self, message: str, exception: Optional[Exception] = None, **kwargs) -> None:
        """Log critical message"""
        if exception:
            self.logger.critical(f"{message}: {str(exception)}", extra=kwargs)
            self.logger.debug(traceback.format_exc())
        else:
            self.logger.critical(message, extra=kwargs)


class ErrorHandler:
    """Centralized error handling for the curator system"""
    
    def __init__(self, logger: Optional[CuratorLogger] = None):
        """
        Initialize error handler
        
        Args:
            logger: CuratorLogger instance
        """
        self.logger = logger or CuratorLogger()
    
    def handle_api_error(self, error: Exception, context: str = "") -> None:
        """Handle API-related errors"""
        self.logger.error(f"API error {context}", exception=error)
    
    def handle_content_error(self, error: Exception, url: str = "") -> None:
        """Handle content processing errors"""
        self.logger.error(f"Content processing error for {url}", exception=error)
    
    def handle_storage_error(self, error: Exception, operation: str = "") -> None:
        """Handle storage-related errors"""
        self.logger.error(f"Storage error during {operation}", exception=error)
    
    def handle_user_input_error(self, error: Exception, input_data: str = "") -> None:
        """Handle user input errors"""
        self.logger.warning(f"User input error: {input_data}", exception=error)
    
    def handle_config_error(self, error: Exception, config_key: str = "") -> None:
        """Handle configuration errors"""
        self.logger.error(f"Configuration error for {config_key}", exception=error)
    
    def handle_network_error(self, error: Exception, url: str = "") -> None:
        """Handle network-related errors"""
        self.logger.error(f"Network error for {url}", exception=error)
    
    def handle_ai_error(self, error: Exception, operation: str = "") -> None:
        """Handle AI/ML-related errors"""
        self.logger.error(f"AI error during {operation}", exception=error)
    
    def log_system_info(self, info: Dict[str, Any]) -> None:
        """Log system information"""
        self.logger.info(f"System info: {info}")
    
    def log_performance_metrics(self, metrics: Dict[str, Any]) -> None:
        """Log performance metrics"""
        self.logger.info(f"Performance metrics: {metrics}")


class ProgressTracker:
    """Track and log progress of operations"""
    
    def __init__(self, logger: Optional[CuratorLogger] = None):
        """
        Initialize progress tracker
        
        Args:
            logger: CuratorLogger instance
        """
        self.logger = logger or CuratorLogger()
        self.start_time = None
        self.operations = {}
    
    def start_operation(self, operation_name: str) -> None:
        """Start tracking an operation"""
        self.start_time = datetime.now()
        self.operations[operation_name] = {
            'start_time': self.start_time,
            'status': 'running'
        }
        self.logger.info(f"Started operation: {operation_name}")
    
    def update_operation(self, operation_name: str, progress: int, total: int, message: str = "") -> None:
        """Update operation progress"""
        if operation_name in self.operations:
            percentage = (progress / total) * 100
            self.operations[operation_name]['progress'] = progress
            self.operations[operation_name]['total'] = total
            self.operations[operation_name]['percentage'] = percentage
            
            if message:
                self.logger.info(f"{operation_name}: {progress}/{total} ({percentage:.1f}%) - {message}")
            else:
                self.logger.info(f"{operation_name}: {progress}/{total} ({percentage:.1f}%)")
    
    def complete_operation(self, operation_name: str, success: bool = True, message: str = "") -> None:
        """Complete an operation"""
        if operation_name in self.operations:
            end_time = datetime.now()
            duration = (end_time - self.operations[operation_name]['start_time']).total_seconds()
            
            self.operations[operation_name]['end_time'] = end_time
            self.operations[operation_name]['duration'] = duration
            self.operations[operation_name]['status'] = 'completed' if success else 'failed'
            
            status_msg = "completed" if success else "failed"
            if message:
                self.logger.info(f"{operation_name} {status_msg}: {message} (took {duration:.2f}s)")
            else:
                self.logger.info(f"{operation_name} {status_msg} (took {duration:.2f}s)")
    
    def get_operation_summary(self) -> Dict[str, Any]:
        """Get summary of all operations"""
        summary = {}
        for name, data in self.operations.items():
            summary[name] = {
                'status': data.get('status', 'unknown'),
                'duration': data.get('duration', 0),
                'progress': data.get('progress', 0),
                'total': data.get('total', 0)
            }
        return summary


def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None) -> CuratorLogger:
    """
    Setup logging for the curator system
    
    Args:
        log_level: Logging level
        log_file: Optional log file path
        
    Returns:
        CuratorLogger instance
    """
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
        'version': '1.0.0',
        'python_version': '3.11',
        'platform': 'macOS'
    })
    
    # Test performance metrics
    error_handler.log_performance_metrics({
        'articles_processed': 10,
        'avg_processing_time': 2.5,
        'memory_usage': '50MB'
    })
    
    # Get operation summary
    summary = progress_tracker.get_operation_summary()
    print(f"Operation summary: {summary}")
    
    print("Logging system test completed")


if __name__ == "__main__":
    main()
