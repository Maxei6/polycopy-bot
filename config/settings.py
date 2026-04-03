"""
Polymarket Copytrading Bot - Configuration

This module loads and validates all configuration from environment variables.
"""
import os
from typing import Optional, List
from pydantic import BaseSettings, Field, validator
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Bot configuration settings with validation."""
    
    # Polymarket API Configuration
    CLOB_HTTP_URL: str = Field(
        default="https://clob.polymarket.com",
        description="Polymarket CLOB HTTP API URL"
    )
    CLOB_WS_URL: str = Field(
        default="wss://ws-subscriptions-clob.polymarket.com/ws",
        description="Polymarket CLOB WebSocket URL"
    )
    GAMMA_API_URL: str = Field(
        default="https://gamma-api.polymarket.com",
        description="Polymarket Gamma API URL"
    )
    
    # Wallet Configuration
    PRIVATE_KEY: Optional[str] = Field(
        default=None,
        description="Private key for signing transactions (without 0x prefix)"
    )
    PROXY_WALLET: Optional[str] = Field(
        default=None,
        description="Your Polygon wallet address (must match private key)"
    )
    USDC_CONTRACT_ADDRESS: str = Field(
        default="0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174",
        description="USDC contract address on Polygon"
    )
    
    # Traders to Copy
    USER_ADDRESSES: List[str] = Field(
        default_factory=list,
        description="List of trader addresses to copy"
    )
    
    # Bot Settings
    FETCH_INTERVAL: int = Field(
        default=1,
        ge=1,
        description="How often to check for new trades (seconds)"
    )
    TOO_OLD_TIMESTAMP: int = Field(
        default=24,
        ge=1,
        description="Ignore trades older than X hours"
    )
    RETRY_LIMIT: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum retry attempts for failed orders"
    )
    
    # Safety Features
    DEMO_MODE: bool = Field(
        default=True,
        description="Run in simulation mode (no real trades)"
    )
    SLIPPAGE_TOLERANCE: float = Field(
        default=5.0,
        ge=0.1,
        le=50.0,
        description="Maximum acceptable price deviation (percentage)"
    )
    
    # Copy Strategy
    COPY_STRATEGY: str = Field(
        default="PERCENTAGE",
        description="Strategy: PERCENTAGE, FIXED, or ADAPTIVE"
    )
    COPY_SIZE: float = Field(
        default=10.0,
        ge=0.1,
        description="Main parameter for copy strategy"
    )
    
    # Safety Limits
    MAX_ORDER_SIZE_USD: float = Field(
        default=100.0,
        ge=1.0,
        description="Maximum size for a single order in USD"
    )
    MIN_ORDER_SIZE_USD: float = Field(
        default=1.0,
        ge=0.1,
        description="Minimum size for a single order in USD"
    )
    MAX_POSITION_SIZE_USD: Optional[float] = Field(
        default=None,
        ge=1.0,
        description="Maximum total size for a position in USD (optional)"
    )
    MAX_DAILY_VOLUME_USD: Optional[float] = Field(
        default=None,
        ge=1.0,
        description="Maximum total volume per day in USD (optional)"
    )
    
    # Adaptive Strategy Parameters
    ADAPTIVE_MIN_PERCENT: Optional[float] = Field(
        default=None,
        ge=0.1,
        description="Minimum percentage for adaptive strategy"
    )
    ADAPTIVE_MAX_PERCENT: Optional[float] = Field(
        default=None,
        ge=0.1,
        description="Maximum percentage for adaptive strategy"
    )
    ADAPTIVE_THRESHOLD_USD: Optional[float] = Field(
        default=500.0,
        ge=1.0,
        description="Threshold for adaptive strategy"
    )
    
    # Database (optional)
    MONGO_URI: Optional[str] = Field(
        default=None,
        description="MongoDB connection string (optional)"
    )
    
    # Network Settings
    REQUEST_TIMEOUT_MS: int = Field(
        default=10000,
        ge=1000,
        description="Network request timeout in milliseconds"
    )
    NETWORK_RETRY_LIMIT: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum retry attempts for network errors"
    )
    
    # Trade Aggregation (optional)
    TRADE_AGGREGATION_ENABLED: bool = Field(
        default=False,
        description="Enable trade aggregation"
    )
    TRADE_AGGREGATION_WINDOW_SECONDS: int = Field(
        default=300,
        ge=30,
        description="Window for trade aggregation (seconds)"
    )
    
    @validator('USER_ADDRESSES', pre=True)
    def parse_user_addresses(cls, v):
        """Parse USER_ADDRESSES from string or list."""
        if isinstance(v, str):
            # Handle JSON array format
            if v.startswith('[') and v.endswith(']'):
                try:
                    import json
                    return json.loads(v)
                except json.JSONDecodeError:
                    pass
            # Handle comma-separated format
            return [addr.strip().lower() for addr in v.split(',') if addr.strip()]
        return v
    
    @validator('PRIVATE_KEY')
    def validate_private_key(cls, v):
        """Validate private key format."""
        if v and v.startswith('0x'):
            raise ValueError('Private key should not include 0x prefix')
        return v
    
    @validator('PROXY_WALLET')
    def validate_proxy_wallet(cls, v):
        """Validate Ethereum address format."""
        if v and not (v.startswith('0x') and len(v) == 42):
            raise ValueError('Invalid Ethereum address format')
        return v
    
    class Config:
        env_file = '.env'
        env_file_encoding = 'utf-8'
        case_sensitive = True


# Global settings instance
settings = Settings()


def validate_settings() -> None:
    """Validate required settings are present."""
    required = [
        'PRIVATE_KEY',
        'PROXY_WALLET',
        'USER_ADDRESSES',
    ]
    
    missing = []
    for field in required:
        if not getattr(settings, field):
            missing.append(field)
    
    if missing:
        raise ValueError(f"Missing required configuration: {', '.join(missing)}")


if __name__ == "__main__":
    # Test configuration loading
    try:
        validate_settings()
        print("✅ Configuration loaded successfully")
        print(f"Demo mode: {settings.DEMO_MODE}")
        print(f"Traders to copy: {len(settings.USER_ADDRESSES)}")
        print(f"Copy strategy: {settings.COPY_STRATEGY}")
    except Exception as e:
        print(f"❌ Configuration error: {e}")