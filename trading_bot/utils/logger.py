"""
Logging configuration for the trading bot.
"""

import logging
import logging.handlers
import os
from typing import Dict, Any


def setup_logging(config: Dict[str, Any] = None):
    """
    Setup logging configuration.

    Args:
        config: Configuration dictionary containing logging settings
    """
    # Create logs directory if it doesn't exist
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # Default logging configuration
    default_config = {
        'level': 'INFO',
        'file': 'logs/trading_bot.log',
        'max_bytes': 10485760,  # 10MB
        'backup_count': 5
    }

    # Use config if provided
    if config and 'logging' in config:
        log_config = config['logging']
    else:
        log_config = default_config

    # Create logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_config.get('level', 'INFO').upper()))

    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logger.level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        log_config.get('file', 'logs/trading_bot.log'),
        maxBytes=log_config.get('max_bytes', 10485760),
        backupCount=log_config.get('backup_count', 5)
    )
    file_handler.setLevel(logger.level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Log the setup
    logger.info("Logging system initialized")
    logger.info(f"Log level: {log_config.get('level', 'INFO')}")
    logger.info(f"Log file: {log_config.get('file', 'logs/trading_bot.log')}")