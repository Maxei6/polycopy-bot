"""
PolyCopy - Main Entry Point

This module provides the main entry point for the copy trading bot
with graceful startup, shutdown, and signal handling.

Story 1.5: Main Entry Point with Graceful Startup/Shutdown
"""
import sys
import os
import asyncio
import signal
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

from loguru import logger

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from config.settings import settings
from src.logger import setup_logging, bot_logger
from src.database import get_database, close_database

# Bot version
VERSION = "1.0.0"


class PolycopyBot:
    """Main copy trading bot class."""
    
    def __init__(self):
        """Initialize the bot."""
        self._running = False
        self._tasks: list[asyncio.Task] = []
        self._shutdown_event = asyncio.Event()
        
    async def initialize(self) -> bool:
        """
        Initialize all bot components.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            # Setup logging first
            setup_logging()
            
            # Display startup banner
            bot_logger.startup_banner(
                version=VERSION,
                demo_mode=settings.DEMO_MODE,
                strategy=settings.COPY_STRATEGY_CONFIG.strategy.value,
                wallets=settings.USER_ADDRESSES
            )
            
            if settings.DEMO_MODE:
                bot_logger.demo_mode_active()
            
            # Validate configuration
            logger.info("Validating configuration...")
            if not settings.PRIVATE_KEY:
                logger.error("❌ PRIVATE_KEY not configured")
                return False
            
            if not settings.PROXY_WALLET:
                logger.error("❌ PROXY_WALLET not configured")
                return False
            
            if not settings.USER_ADDRESSES:
                logger.warning("⚠️ No USER_ADDRESSES configured - nothing to copy")
                logger.info("Add wallet addresses to .env file to start copying")
            
            # Connect to database
            logger.info("Connecting to database...")
            db = await get_database()
            health = await db.health_check()
            
            if health["status"] != "healthy":
                logger.error(f"❌ Database health check failed: {health}")
                return False
            
            logger.success(f"✅ Database connected: latency={health['latency_ms']}ms")
            
            # Initialize Polymarket client
            logger.info("Initializing Polymarket client...")
            # Will be implemented in Sprint 2
            
            logger.success("✅ Bot initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Initialization failed: {e}")
            return False
    
    async def start(self) -> None:
        """Start the bot and all monitoring tasks."""
        if self._running:
            logger.warning("Bot already running")
            return
        
        self._running = True
        
        try:
            # Start main monitoring loop
            main_task = asyncio.create_task(self._monitor_loop())
            self._tasks.append(main_task)
            
            # Start health check loop
            health_task = asyncio.create_task(self._health_check_loop())
            self._tasks.append(health_task)
            
            logger.success("🚀 Bot started successfully")
            
            # Wait for shutdown signal
            await self._shutdown_event.wait()
            
        except asyncio.CancelledError:
            logger.info("Tasks cancelled")
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
        finally:
            await self.shutdown()
    
    async def _monitor_loop(self) -> None:
        """Main monitoring loop for tracking trader activity."""
        logger.info("📡 Starting trader monitoring loop...")
        
        while self._running and not self._shutdown_event.is_set():
            try:
                # Check for new trades from monitored wallets
                for wallet in settings.USER_ADDRESSES:
                    logger.debug(f"Checking trades for wallet: {wallet[:8]}...{wallet[-6:]}")
                    # Trade monitoring will be implemented in Sprint 2
                
                # Wait for next poll interval
                await asyncio.sleep(settings.FETCH_INTERVAL)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}")
                await asyncio.sleep(5)  # Brief pause on error
    
    async def _health_check_loop(self) -> None:
        """Periodic health check loop."""
        logger.info("💓 Starting health check loop...")
        
        while self._running and not self._shutdown_event.is_set():
            try:
                # Check database health
                db = await get_database()
                health = await db.health_check()
                
                if health["status"] != "healthy":
                    logger.warning(f"Database health issue: {health}")
                
                # Wait for next health check
                await asyncio.sleep(60)  # Check every minute
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in health check: {e}")
                await asyncio.sleep(30)
    
    async def shutdown(self, reason: str = "Normal shutdown") -> None:
        """
        Gracefully shutdown the bot.
        
        Args:
            reason: Reason for shutdown
        """
        if not self._running:
            return
        
        logger.info(f"Initiating shutdown: {reason}")
        self._running = False
        self._shutdown_event.set()
        
        # Cancel all tasks
        for task in self._tasks:
            if not task.done():
                task.cancel()
        
        # Wait for tasks to complete
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        
        # Close database connection
        await close_database()
        
        # Display shutdown banner
        bot_logger.shutdown_banner(reason)
    
    def request_shutdown(self, reason: str = "User interrupt") -> None:
        """Request graceful shutdown from signal handler."""
        logger.info(f"Shutdown requested: {reason}")
        asyncio.get_event_loop().call_soon_threadsafe(
            self._shutdown_event.set
        )


# Global bot instance
bot: Optional[PolycopyBot] = None


def get_bot() -> PolycopyBot:
    """Get or create the global bot instance."""
    global bot
    if bot is None:
        bot = PolycopyBot()
    return bot


def handle_signal(signum: int, frame) -> None:
    """
    Handle OS signals for graceful shutdown.
    
    Args:
        signum: Signal number
        frame: Current stack frame
    """
    signal_names = {
        signal.SIGINT: "SIGINT",
        signal.SIGTERM: "SIGTERM",
    }
    signal_name = signal_names.get(signum, f"Signal {signum}")
    
    logger.warning(f"Received {signal_name}")
    bot = get_bot()
    bot.request_shutdown(f"Received {signal_name}")


async def run_bot() -> int:
    """
    Main async entry point.
    
    Returns:
        Exit code (0 = success, 1 = failure)
    """
    bot = get_bot()
    
    # Register signal handlers
    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)
    
    # Initialize bot
    if not await bot.initialize():
        logger.error("❌ Bot initialization failed")
        return 1
    
    # Run bot
    try:
        await bot.start()
        return 0
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
        return 0
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        return 1
    finally:
        await bot.shutdown("Process ending")


def main() -> int:
    """
    Synchronous entry point.
    
    Returns:
        Exit code
    """
    try:
        return asyncio.run(run_bot())
    except KeyboardInterrupt:
        logger.info("Process interrupted")
        return 0
    except Exception as e:
        logger.error(f"Fatal error in main: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
