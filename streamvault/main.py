#!/usr/bin/env python3
"""
Main entry point for TabCast application.
"""

import sys
import signal
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from loguru import logger

from .gui.main_window import MainWindow
from .config.settings import load_settings


def setup_logging():
    """Setup logging configuration."""
    logger.add(
        "logs/streamvault.log",
        rotation="10 MB",
        retention="7 days",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}"
    )


def signal_handler(signum, frame):
    """Handle system signals for graceful shutdown."""
    logger.info(f"Received signal {signum}, shutting down...")
    QApplication.quit()


def main():
    """Main application entry point."""
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Setup logging
    setup_logging()
    logger.info("Starting TabCast application...")
    
    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("TabCast")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("TabCast")
    
    # Load settings
    settings = load_settings()
    logger.info("Settings loaded successfully")
    
    # Create main window
    main_window = MainWindow(settings)
    main_window.show()
    
    # Setup timer to handle Ctrl+C properly in Qt
    timer = QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)
    
    logger.info("Application started successfully")
    
    # Run application
    try:
        exit_code = app.exec_()
        logger.info(f"Application exited with code {exit_code}")
        return exit_code
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        return 0
    except Exception as e:
        logger.error(f"Application crashed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
