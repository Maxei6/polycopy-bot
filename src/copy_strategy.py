"""
PolyCopy - Copy Strategy Module

This module implements different copy trading strategies for calculating
order sizes based on the trader's order size and configuration.

Supported strategies:
1. PERCENTAGE - Copy a fixed percentage of trader's order
2. FIXED - Copy a fixed USD amount regardless of trader's order size
3. ADAPTIVE - Dynamically adjust percentage based on order size

Story 2.1: Copy Strategy Implementation
"""
import math
from enum import Enum
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from loguru import logger

from config.settings import settings


class CopyStrategy(Enum):
    """Available copy trading strategies."""
    PERCENTAGE = "PERCENTAGE"
    FIXED = "FIXED"
    ADAPTIVE = "ADAPTIVE"


@dataclass
class TieredMultiplier:
    """Defines a tiered multiplier based on order size thresholds."""
    min_size: float  # Minimum order size for this tier (USD)
    max_size: float  # Maximum order size for this tier (USD)
    multiplier: float  # Multiplier to apply


@dataclass
class CopyStrategyConfig:
    """Configuration for copy strategy."""
    strategy: CopyStrategy
    copy_size: float  # Base copy size (percentage or fixed amount)
    max_order_size_usd: float  # Maximum order size in USD
    min_order_size_usd: float  # Minimum order size in USD
    max_position_size_usd: Optional[float] = None  # Max position size per market
    max_daily_volume_usd: Optional[float] = None  # Max daily trading volume
    
    # Adaptive strategy parameters
    adaptive_min_percent: Optional[float] = None
    adaptive_max_percent: Optional[float] = None
    adaptive_threshold: Optional[float] = None
    
    # Tiered multipliers
    tiered_multipliers: Optional[List[TieredMultiplier]] = None


@dataclass
class OrderCalculation:
    """Result of order size calculation."""
    original_size: float  # Original trader's order size in USD
    calculated_size: float  # Calculated copy size in USD
    strategy_used: CopyStrategy  # Strategy that was applied
    multiplier_applied: float  # Multiplier that was applied
    reason: str  # Explanation of calculation
    is_valid: bool  # Whether the order passed validation
    validation_errors: List[str]  # Any validation errors


def calculate_order_size(
    trader_order_size: float,
    trader_price: float,
    config: CopyStrategyConfig,
    current_position_size: Optional[float] = None,
    current_daily_volume: Optional[float] = None,
    balance: Optional[float] = None
) -> OrderCalculation:
    """
    Calculate the copy order size based on the configured strategy.
    
    Args:
        trader_order_size: The trader's order size in USD
        trader_price: The price of the asset (0-1)
        config: Copy strategy configuration
        current_position_size: Current position size in USD (optional)
        current_daily_volume: Current daily volume in USD (optional)
        balance: Current wallet balance in USD (optional)
        
    Returns:
        OrderCalculation with result and validation info
    """
    validation_errors = []
    
    # Base calculation based on strategy
    if config.strategy == CopyStrategy.PERCENTAGE:
        calculated_size, multiplier = _calculate_percentage(
            trader_order_size, config.copy_size, config.tiered_multipliers
        )
        reason = f"PERCENTAGE strategy: {config.copy_size}% of ${trader_order_size:.2f}"
        
    elif config.strategy == CopyStrategy.FIXED:
        calculated_size = config.copy_size
        multiplier = 1.0
        reason = f"FIXED strategy: ${config.copy_size:.2f}"
        
    elif config.strategy == CopyStrategy.ADAPTIVE:
        calculated_size, multiplier = _calculate_adaptive(
            trader_order_size, config
        )
        reason = f"ADAPTIVE strategy: {multiplier:.2f}x multiplier for ${trader_order_size:.2f}"
        
    else:
        calculated_size = 0.0
        multiplier = 0.0
        reason = f"Unknown strategy: {config.strategy}"
        validation_errors.append(f"Unknown strategy: {config.strategy}")
    
    # Apply maximum order size cap
    if calculated_size > config.max_order_size_usd:
        calculated_size = config.max_order_size_usd
        reason += f" (capped to max ${config.max_order_size_usd:.2f})"
    
    # Validate minimum order size
    if calculated_size < config.min_order_size_usd:
        validation_errors.append(
            f"Order size ${calculated_size:.2f} below minimum ${config.min_order_size_usd:.2f}"
        )
    
    # Validate against maximum position size
    if config.max_position_size_usd and current_position_size is not None:
        projected_position = current_position_size + calculated_size
        if projected_position > config.max_position_size_usd:
            # Reduce order to stay within limit
            max_additional = config.max_position_size_usd - current_position_size
            if max_additional < config.min_order_size_usd:
                validation_errors.append(
                    f"Would exceed max position ${config.max_position_size_usd:.2f}"
                )
            else:
                calculated_size = max_additional
                reason += f" (capped to stay within max position)"
    
    # Validate against daily volume cap
    if config.max_daily_volume_usd and current_daily_volume is not None:
        projected_daily = current_daily_volume + calculated_size
        if projected_daily > config.max_daily_volume_usd:
            max_remaining = config.max_daily_volume_usd - current_daily_volume
            if max_remaining < config.min_order_size_usd:
                validation_errors.append(
                    f"Would exceed daily volume cap ${config.max_daily_volume_usd:.2f}"
                )
            else:
                calculated_size = max_remaining
                reason += f" (capped to stay within daily volume)"
    
    # Validate against available balance
    if balance is not None and calculated_size > balance:
        if balance < config.min_order_size_usd:
            validation_errors.append(
                f"Insufficient balance: ${balance:.2f} < ${config.min_order_size_usd:.2f}"
            )
        else:
            calculated_size = balance
            reason += f" (reduced to available balance ${balance:.2f})"
    
    # Determine if order is valid
    is_valid = len(validation_errors) == 0 and calculated_size >= config.min_order_size_usd
    
    return OrderCalculation(
        original_size=trader_order_size,
        calculated_size=calculated_size,
        strategy_used=config.strategy,
        multiplier_applied=multiplier,
        reason=reason,
        is_valid=is_valid,
        validation_errors=validation_errors
    )


def _calculate_percentage(
    order_size: float,
    percentage: float,
    tiered_multipliers: Optional[List[TieredMultiplier]] = None
) -> tuple[float, float]:
    """
    Calculate order size using PERCENTAGE strategy.
    
    Args:
        order_size: Original order size in USD
        percentage: Base percentage to copy (0-100)
        tiered_multipliers: Optional tiered multipliers to apply
        
    Returns:
        Tuple of (calculated_size, multiplier_used)
    """
    # Check for tiered multiplier
    if tiered_multipliers:
        multiplier = _get_tiered_multiplier(order_size, tiered_multipliers)
    else:
        multiplier = percentage / 100.0
    
    calculated_size = order_size * multiplier
    
    return calculated_size, multiplier


def _calculate_adaptive(
    order_size: float,
    config: CopyStrategyConfig
) -> tuple[float, float]:
    """
    Calculate order size using ADAPTIVE strategy.
    
    The adaptive strategy adjusts the copy percentage based on the trader's
    order size. Smaller orders get a higher percentage (more confidence),
    larger orders get a lower percentage (risk management).
    
    Args:
        order_size: Original order size in USD
        config: Copy strategy configuration
        
    Returns:
        Tuple of (calculated_size, multiplier_used)
    """
    min_percent = config.adaptive_min_percent or config.copy_size
    max_percent = config.adaptive_max_percent or config.copy_size
    threshold = config.adaptive_threshold or 1000.0
    
    # For orders below threshold, use linear interpolation
    if order_size <= threshold:
        # Map order_size from [0, threshold] to [max_percent, min_percent]
        # Smaller orders = higher percentage
        ratio = order_size / threshold
        percentage = max_percent - (ratio * (max_percent - min_percent))
    else:
        # For orders above threshold, use min_percent
        percentage = min_percent
    
    multiplier = percentage / 100.0
    calculated_size = order_size * multiplier
    
    return calculated_size, multiplier


def _get_tiered_multiplier(
    order_size: float,
    tiered_multipliers: List[TieredMultiplier]
) -> float:
    """
    Get the multiplier for a given order size based on tiers.
    
    Args:
        order_size: Order size in USD
        tiered_multipliers: List of tier definitions
        
    Returns:
        Multiplier for the given order size
    """
    for tier in tiered_multipliers:
        if tier.min_size <= order_size <= tier.max_size:
            return tier.multiplier
    
    # Default to last tier if order size exceeds all tiers
    if tiered_multipliers:
        return tiered_multipliers[-1].multiplier
    
    return 1.0


def calculate_order_size_tokens(
    order_size_usd: float,
    price: float
) -> float:
    """
    Convert order size from USD to tokens.
    
    Args:
        order_size_usd: Order size in USD
        price: Price per token (0-1)
        
    Returns:
        Order size in tokens
    """
    if price <= 0 or price > 1:
        logger.warning(f"Invalid price: {price}, using 0.5 as fallback")
        price = 0.5
    
    return order_size_usd / price


def calculate_sell_amount(
    position_size: float,
    sell_percentage: float,
    config: CopyStrategyConfig
) -> OrderCalculation:
    """
    Calculate the sell amount for a position.
    
    Args:
        position_size: Current position size in tokens
        sell_percentage: Percentage of position to sell (0-100)
        config: Copy strategy configuration
        
    Returns:
        OrderCalculation with sell amount
    """
    validation_errors = []
    
    # Calculate sell amount
    sell_amount = position_size * (sell_percentage / 100.0)
    
    # Apply minimum order size (in tokens)
    min_tokens = config.min_order_size_usd  # Using USD as proxy for tokens
    if sell_amount < min_tokens:
        validation_errors.append(
            f"Sell amount {sell_amount:.2f} tokens below minimum {min_tokens:.2f}"
        )
    
    is_valid = len(validation_errors) == 0 and sell_amount >= min_tokens
    
    return OrderCalculation(
        original_size=position_size,
        calculated_size=sell_amount,
        strategy_used=CopyStrategy.PERCENTAGE,
        multiplier_applied=sell_percentage / 100.0,
        reason=f"Selling {sell_percentage}% of {position_size:.2f} token position",
        is_valid=is_valid,
        validation_errors=validation_errors
    )


def get_recommended_config(balance: float) -> Dict[str, Any]:
    """
    Get recommended configuration based on account balance.
    
    Args:
        balance: Account balance in USD
        
    Returns:
        Dictionary with recommended configuration values
    """
    if balance < 100:
        return {
            "strategy": "FIXED",
            "copy_size": 5.0,
            "max_order_size_usd": 10.0,
            "min_order_size_usd": 1.0,
            "risk_level": "very_conservative",
            "description": "Very small account - use fixed amounts to preserve capital"
        }
    elif balance < 500:
        return {
            "strategy": "PERCENTAGE",
            "copy_size": 5.0,
            "max_order_size_usd": 25.0,
            "min_order_size_usd": 1.0,
            "risk_level": "conservative",
            "description": "Small account - low percentage with tight limits"
        }
    elif balance < 2000:
        return {
            "strategy": "PERCENTAGE",
            "copy_size": 10.0,
            "max_order_size_usd": 50.0,
            "min_order_size_usd": 1.0,
            "risk_level": "moderate",
            "description": "Medium account - standard percentage strategy"
        }
    elif balance < 10000:
        return {
            "strategy": "ADAPTIVE",
            "copy_size": 10.0,
            "adaptive_min_percent": 5.0,
            "adaptive_max_percent": 15.0,
            "adaptive_threshold": 500.0,
            "max_order_size_usd": 200.0,
            "min_order_size_usd": 1.0,
            "risk_level": "balanced",
            "description": "Large account - adaptive strategy for risk management"
        }
    else:
        return {
            "strategy": "ADAPTIVE",
            "copy_size": 10.0,
            "adaptive_min_percent": 3.0,
            "adaptive_max_percent": 12.0,
            "adaptive_threshold": 1000.0,
            "max_order_size_usd": 500.0,
            "min_order_size_usd": 1.0,
            "risk_level": "aggressive",
            "description": "Large account - aggressive with high caps"
        }


# Convenience function using settings from config
def calculate_order_from_settings(
    trader_order_size: float,
    trader_price: float,
    current_position_size: Optional[float] = None,
    balance: Optional[float] = None
) -> OrderCalculation:
    """
    Calculate order size using global settings.
    
    This is a convenience function that builds the config from settings.
    """
    config = CopyStrategyConfig(
        strategy=CopyStrategy(settings.COPY_STRATEGY_CONFIG.strategy.value),
        copy_size=settings.COPY_STRATEGY_CONFIG.copy_size,
        max_order_size_usd=settings.COPY_STRATEGY_CONFIG.max_order_size_usd,
        min_order_size_usd=settings.COPY_STRATEGY_CONFIG.min_order_size_usd,
        max_position_size_usd=settings.COPY_STRATEGY_CONFIG.max_position_size_usd,
        max_daily_volume_usd=settings.COPY_STRATEGY_CONFIG.max_daily_volume_usd,
        adaptive_min_percent=settings.COPY_STRATEGY_CONFIG.adaptive_min_percent,
        adaptive_max_percent=settings.COPY_STRATEGY_CONFIG.adaptive_max_percent,
        adaptive_threshold=settings.COPY_STRATEGY_CONFIG.adaptive_threshold,
    )
    
    return calculate_order_size(
        trader_order_size=trader_order_size,
        trader_price=trader_price,
        config=config,
        current_position_size=current_position_size,
        balance=balance
    )


if __name__ == "__main__":
    # Test the copy strategy calculations
    print("Testing Copy Strategy Calculations")
    print("="*50)
    
    # Test PERCENTAGE strategy
    config_pct = CopyStrategyConfig(
        strategy=CopyStrategy.PERCENTAGE,
        copy_size=10.0,
        max_order_size_usd=100.0,
        min_order_size_usd=1.0
    )
    
    result = calculate_order_size(500.0, 0.65, config_pct)
    print(f"\nPERCENTAGE Strategy (10% of trader's order):")
    print(f"  Trader order: ${result.original_size:.2f}")
    print(f"  Copied order: ${result.calculated_size:.2f}")
    print(f"  Multiplier: {result.multiplier_applied:.2f}")
    print(f"  Valid: {result.is_valid}")
    print(f"  Reason: {result.reason}")
    
    # Test FIXED strategy
    config_fixed = CopyStrategyConfig(
        strategy=CopyStrategy.FIXED,
        copy_size=50.0,
        max_order_size_usd=100.0,
        min_order_size_usd=1.0
    )
    
    result = calculate_order_size(500.0, 0.65, config_fixed)
    print(f"\nFIXED Strategy ($50 per trade):")
    print(f"  Trader order: ${result.original_size:.2f}")
    print(f"  Copied order: ${result.calculated_size:.2f}")
    print(f"  Valid: {result.is_valid}")
    print(f"  Reason: {result.reason}")
    
    # Test ADAPTIVE strategy
    config_adaptive = CopyStrategyConfig(
        strategy=CopyStrategy.ADAPTIVE,
        copy_size=10.0,
        max_order_size_usd=100.0,
        min_order_size_usd=1.0,
        adaptive_min_percent=5.0,
        adaptive_max_percent=15.0,
        adaptive_threshold=500.0
    )
    
    print(f"\nADAPTIVE Strategy (5-15% based on order size):")
    
    for order_size in [100.0, 250.0, 500.0, 1000.0, 2000.0]:
        result = calculate_order_size(order_size, 0.65, config_adaptive)
        print(f"  Trader ${order_size:.0f} → Copied ${result.calculated_size:.2f} ({result.multiplier_applied*100:.1f}%)")
    
    # Test maximum order cap
    print(f"\nMax Order Cap Test (max $100):")
    result = calculate_order_size(2000.0, 0.65, config_pct)
    print(f"  Trader order: ${result.original_size:.2f}")
    print(f"  Copied order: ${result.calculated_size:.2f} (capped)")
    print(f"  Reason: {result.reason}")
    
    # Test balance limit
    print(f"\nBalance Limit Test (balance $30):")
    result = calculate_order_size(500.0, 0.65, config_pct, balance=30.0)
    print(f"  Trader order: ${result.original_size:.2f}")
    print(f"  Copied order: ${result.calculated_size:.2f}")
    print(f"  Valid: {result.is_valid}")
    print(f"  Reason: {result.reason}")
    
    print("\n" + "="*50)
    print("✅ All tests completed")
