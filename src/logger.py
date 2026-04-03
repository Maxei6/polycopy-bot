"""
PolyCopy - Logging System

This module provides structured logging with multiple levels,
file rotation, and special log methods for trading operations.

Story 1.3: Logging System
"""
import sys
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from loguru import logger
from config.settings import settings


class BotLogger:
    """Enhanced logging system for PolyCopy bot."""
    
    def __init__(self):
        """Initialize the logging system."""
        self._configured = False
    
    def configure(
        self,
        log_level: Optional[str] = None,
        log_file: Optional[str] = None,
        log_max_size: Optional[int] = None,
        log_backup_count: Optional[int] = None
    ) -> None:
        """
        Configure the logging system.
        
        Args:
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
            log_file: Path to log file
            log_max_size: Maximum log file size in bytes
            log_backup_count: Number of backup log files to keep
        """
        if self._configured:
            logger.warning("Logger already configured, skipping")
            return
        
        # Get settings from config if not provided
        level = log_level or settings.LOG_LEVEL
        file_path = log_file or settings.LOG_FILE
        max_size = log_max_size or settings.LOG_MAX_SIZE
        backup_count = log_backup_count or settings.LOG_BACKUP_COUNT
        
        # Remove default handler
        logger.remove()
        
        # Add console handler with colors
        logger.add(
            sys.stderr,
            level=level,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                   "<level>{level: <8}</level> | "
                   "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                   "<level>{message}</level>",
            colorize=True
        )
        
        # Ensure log directory exists
        log_dir = Path(file_path).parent
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Add file handler with rotation
        logger.add(
            file_path,
            level=level,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
            rotation=max_size,  # Rotate when file reaches max_size
            retention=backup_count,  # Keep backup_count files
            compression="gz",  # Compress rotated files
            encoding="utf-8"
        )
        
        self._configured = True
        logger.info(f"Logging configured: level={level}, file={file_path}")
    
    def get_logger(self):
        """Get the configured logger instance."""
        if not self._configured:
            self.configure()
        return logger
    
    # Special log methods for trading operations
    
    def order_result(
        self,
        success: bool,
        message: str,
        order_id: Optional[str] = None,
        **kwargs
    ) -> None:
        """
        Log order execution result.
        
        Args:
            success: Whether the order was successful
            message: Log message
            order_id: Optional order ID for reference
            **kwargs: Additional context to log
        """
        context = f" | OrderID: {order_id}" if order_id else ""
        extra = f" | {kwargs}" if kwargs else ""
        
        if success:
            logger.success(f"✅ ORDER SUCCESS: {message}{context}{extra}")
        else:
            logger.error(f"❌ ORDER FAILED: {message}{context}{extra}")
    
    def trade_signal(
        self,
        trader_address: str,
        side: str,
        size: float,
        price: float,
        asset: str,
        **kwargs
    ) -> None:
        """
        Log incoming trade signal from tracked wallet.
        
        Args:
            trader_address: Wallet address of the trader
            side: BUY or SELL
            size: Order size
            price: Order price
            asset: Asset/contract ID
            **kwargs: Additional context
        """
        usdc_value = size * price
        logger.info(
            f"📊 TRADE SIGNAL: {side} {size:.2f} @ ${price:.4f} "
            f"(${usdc_value:.2f}) from {trader_address[:8]}...{trader_address[-6:]}"
        )
        if kwargs:
            logger.debug(f"  Additional context: {kwargs}")
    
    def risk_alert(
        self,
        alert_type: str,
        message: str,
        severity: str = "WARNING",
        **kwargs
    ) -> None:
        """
        Log risk management alert.
        
        Args:
            alert_type: Type of risk alert
            message: Alert message
            severity: Alert severity (INFO, WARNING, CRITICAL)
            **kwargs: Additional context
        """
        severity_icons = {
            "INFO": "ℹ️",
            "WARNING": "⚠️",
            "CRITICAL": "🚨"
        }
        icon = severity_icons.get(severity, "❓")
        
        log_method = {
            "INFO": logger.info,
            "WARNING": logger.warning,
            "CRITICAL": logger.critical
        }.get(severity, logger.warning)
        
        log_method(f"{icon} RISK ALERT [{alert_type}]: {message}")
        if kwargs:
            logger.debug(f"  Alert details: {kwargs}")
    
    def copy_result(
        self,
        success: bool,
        trader_address: str,
        strategy: str,
        original_size: float,
        copied_size: float,
        reason: Optional[str] = None
    ) -> None:
        """
        Log copy trade result.
        
        Args:
            success: Whether copy was successful
            trader_address: Address of trader being copied
            strategy: Copy strategy used
            original_size: Original trade size
            copied_size: Calculated copy size
            reason: Optional reason if not successful
        """
        trader_short = f"{trader_address[:8]}...{trader_address[-6:]}"
        
        if success:
            logger.success(
                f"🔄 COPY SUCCESS: {strategy} strategy | "
                f"Trader: {trader_short} | "
                f"Original: ${original_size:.2f} → Copied: ${copied_size:.2f}"
            )
        else:
            reason_str = f" | Reason: {reason}" if reason else ""
            logger.warning(
                f"🔄 COPY SKIPPED: {strategy} strategy | "
                f"Trader: {trader_short} | "
                f"Original: ${original_size:.2f} → Copied: ${copied_size:.2f}"
                f"{reason_str}"
            )
    
    def demo_mode_active(self) -> None:
        """Log demo mode activation warning."""
        logger.warning("="*60)
        logger.warning("🎭 DEMO MODE ACTIVE - NO REAL TRADES WILL BE EXECUTED")
        logger.warning("="*60)
    
    def startup_banner(
        self,
        version: str = "1.0.0",
        demo_mode: bool = False,
        strategy: str = "UNKNOWN",
        wallets: list = None
    ) -> None:
        """
        Log startup banner with bot configuration.
        
        Args:
            version: Bot version
            demo_mode: Whether demo mode is enabled
            strategy: Copy strategy being used
            wallets: List of wallet addresses being tracked
        """
        logger.info("="*60)
        logger.info("🚀 PolyCopy - Polymarket Copy Trading Bot")
        logger.info(f"   Version: {version}")
        logger.info(f"   Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*60)
        logger.info(f"   Mode: {'🎭 DEMO' if demo_mode else '💰 LIVE'}")
        logger.info(f"   Strategy: {strategy}")
        
        if wallets:
            logger.info(f"   Tracking {len(wallets)} wallet(s):")
            for wallet in wallets:
                logger.info(f"     • {wallet[:8]}...{wallet[-6:]}")
        
        logger.info("="*60)
    
    def shutdown_banner(self, reason: str = "Normal shutdown") -> None:
        """
        Log shutdown banner.
        
        Args:
            reason: Reason for shutdown
        """
        logger.info("="*60)
        logger.info("🛑 PolyCopy shutting down")
        logger.info(f"   Reason: {reason}")
        logger.info(f"   Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*60)


# Global logger instance
bot_logger = BotLogger()


def get_logger():
    """Get the configured bot logger."""
    if not bot_logger._configured:
        bot_logger.configure()
    return bot_logger


def setup_logging():
    """Set up logging with default configuration."""
    bot_logger.configure()
    return bot_logger


# Export logger for direct use
__all__ = ["bot_logger", "get_logger", "setup_logging", "logger"]


if __name__ == "__main__":
    # Test logging
    setup_logging()
    
    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    logger.success("This is a success message")
    
    bot_logger.order_result(True, "BUY order executed", "order_123")
    bot_logger.trade_signal("0x1234567890abcdef", "BUY", 100.0, 0.65, "asset_123")
    bot_logger.risk_alert("ORDER_SIZE", "Order exceeds 50% of daily cap", "WARNING")
    bot_logger.copy_result(True, "0x1234567890abcdef", "PERCENTAGE", 1000.0, 100.0)
    bot_logger.demo_mode_active()
