---
title: PolyCopy - Technical Architecture
date: 2026-04-03
author: BMAD Architect (Winston)
version: 1.0.0
status: draft
prd: prd-polycopy.md
---

# Technical Architecture Document
## PolyCopy - Polymarket Copy Trading Bot

---

## 1. Architecture Overview

### 1.1 System Context Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                          PolyCopy System                             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐           │
│  │  Trade       │───▶│  Strategy    │───▶│  Trade       │           │
│  │  Monitor     │    │  Engine      │    │  Executor    │           │
│  └──────────────┘    └──────────────┘    └──────────────┘           │
│         │                    │                   │                   │
│         ▼                    ▼                   ▼                   │
│  ┌──────────────────────────────────────────────────────┐          │
│  │               MongoDB Database                        │          │
│  │  • trades    • positions    • demo_trades             │          │
│  └──────────────────────────────────────────────────────┘          │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
         │                        │                       │
         ▼                        ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Polymarket      │    │ Polymarket      │    │ User's Wallet   │
│ CLOB WebSocket  │    │ CLOB REST API   │    │ (Polygon)       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### 1.2 Architecture Principles

| Principle | Description |
|-----------|-------------|
| **Event-Driven** | React to trader activities in real-time via WebSocket |
| **Strategy Pattern** | Pluggable copy strategies for flexibility |
| **Fail-Safe** | Multiple safety mechanisms prevent catastrophic failures |
| **Observable** | Comprehensive logging and metrics at every layer |
| **Demo-First** | Test everything safely before risking real funds |

---

## 2. Component Architecture

### 2.1 Core Components

#### 2.1.1 Trade Monitor (`src/monitor.py`)

**Responsibility**: Track specified wallets for new trading activity

```
┌─────────────────────────────────────────┐
│            Trade Monitor                 │
├─────────────────────────────────────────┤
│ - wallet_addresses: List[str]            │
│ - ws_connection: WebSocket               │ - last_block: int                        │
├─────────────────────────────────────────┤
│ + start_monitoring()                     │
│ + stop_monitoring()                      │
│ + reconnect()                            │
│ - handle_trade_event(event)              │
│ - fetch_historical_trades(wallet)        │
└─────────────────────────────────────────┘
```

**Key Behaviors**:
- Maintains persistent WebSocket connection to Polymarket CLOB
- Automatically reconnects with exponential backoff on disconnect
- Stores trade events in MongoDB for processing
- Distinguishes between initial sync and new trades

#### 2.1.2 Strategy Engine (`src/strategy.py`)

**Responsibility**: Calculate order sizes based on selected copy strategy

```
┌─────────────────────────────────────────┐
│           Strategy Engine                │
├─────────────────────────────────────────┤
│ - strategy_type: CopyStrategy            │
│ - config: StrategyConfig                 │
├─────────────────────────────────────────┤
│ + calculate_order_size(trade) -> float   │
│ + validate_order_size(size) -> bool      │
│ - percentage_strategy(trade) -> float    │
│ - fixed_strategy() -> float              │
│ - adaptive_strategy(trade) -> float      │
└─────────────────────────────────────────┘
```

**Strategy Types**:

| Strategy | Formula | Use Case |
|----------|---------|----------|
| PERCENTAGE | `size × (pct/100)` | Proportional copying |
| FIXED | `constant` | Fixed amount per trade |
| ADAPTIVE | `size × f(size)` | Dynamic based on trader confidence |

#### 2.1.3 Trade Executor (`src/executor.py`)

**Responsibility**: Execute orders with safety mechanisms

```
┌─────────────────────────────────────────┐
│           Trade Executor                 │
├─────────────────────────────────────────┤
│ - client: PolymarketClient               │
│ - risk_manager: RiskManager              │
│ - position_tracker: PositionTracker      │
├─────────────────────────────────────────┤
│ + execute_copy_trade(trade) -> Result    │
│ + execute_buy(asset, size, price)        │
│ + execute_sell(asset, size, price)       │
│ + execute_merge(asset)                   │
│ - retry_with_backoff(func, retries)      │
└─────────────────────────────────────────┘
```

**Order Flow**:
```
1. Receive trade signal from monitor
2. Validate against risk limits (RiskManager)
3. Calculate order size (StrategyEngine)
4. Check position and balance
5. Place order via CLOB API
6. Retry if failed (exponential backoff)
7. Update position tracking
8. Log result
```

#### 2.1.4 Risk Manager (`src/risk.py`)

**Responsibility**: Enforce safety limits and prevent catastrophic losses

```
┌─────────────────────────────────────────┐
│           Risk Manager                   │
├─────────────────────────────────────────┤
│ - max_order_size: float                  │
│ - max_position_size: float               │
│ - daily_volume_cap: float                │
│ - slippage_tolerance: float              │
│ - consecutive_failures: int              │
├─────────────────────────────────────────┤
│ + validate_order(trade) -> (bool, str)   │
│ + record_trade(trade)                    │
│ + get_daily_volume() -> float            │
│ + should_pause() -> bool                 │
│ + emergency_stop()                       │
└─────────────────────────────────────────┘
```

**Safety Checks**:
1. Order size ≤ MAX_ORDER_SIZE_USD
2. Position size ≤ MAX_POSITION_SIZE_USD
3. Daily volume ≤ DAILY_VOLUME_CAP_USD
4. Slippage ≤ SLIPPAGE_TOLERANCE%
5. Consecutive failures ≤ threshold

#### 2.1.5 Position Tracker (`src/positions.py`)

**Responsibility**: Track user positions across markets

```
┌─────────────────────────────────────────┐
│          Position Tracker                │
├─────────────────────────────────────────┤
│ - positions: Dict[str, Position]         │
│ - db: Database                           │
├─────────────────────────────────────────┤
│ + get_position(asset) -> Position        │
│ + update_position(asset, delta)          │
│ + calculate_unrealized_pnl() -> float    │
│ + reconcile_with_chain()                 │
└─────────────────────────────────────────┘
```

### 2.2 Supporting Components

#### 2.2.1 Polymarket Client (`src/client.py`)

**Responsibility**: Wrapper around py-clob-client library

- Initialize CLOB client with credentials
- Handle authentication and signing
- Provide clean API for order placement
- Support demo mode (no real orders)

#### 2.2.2 Database Layer (`src/database.py`)

**Responsibility**: MongoDB operations for persistence

```python
Collections:
├── trades          # Historical trade records
├── positions       # Current position state
├── demo_trades     # Demo mode simulation results
├── wallet_stats    # Tracked wallet statistics
└── bot_state       # Bot configuration and state
```

#### 2.2.3 Strategy Analyzer (`src/analyzer.py`)

**Responsibility**: Research and analyze trader strategies

- Fetch wallet trade history
- Calculate performance metrics
- Identify trading patterns
- Generate strategy recommendations

---

## 3. Data Architecture

### 3.1 Database Schema

#### trades Collection
```json
{
  "_id": "ObjectId",
  "wallet_address": "0x...",
  "asset": "asset_id_123",
  "condition_id": "condition_456",
  "side": "BUY",
  "size": 100.0,
  "price": 0.65,
  "usdc_size": 65.0,
  "tx_hash": "0x...",
  "timestamp": "2026-04-03T12:00:00Z",
  "processed": true,
  "copied": true,
  "copy_order_id": "order_789"
}
```

#### positions Collection
```json
{
  "_id": "ObjectId",
  "asset": "asset_id_123",
  "condition_id": "condition_456",
  "side": "YES",
  "size": 250.0,
  "avg_price": 0.55,
  "total_cost": 137.50,
  "last_updated": "2026-04-03T12:00:00Z"
}
```

#### demo_trades Collection
```json
{
  "_id": "ObjectId",
  "timestamp": "2026-04-03T12:00:00Z",
  "side": "BUY",
  "asset": "asset_id_123",
  "size": 100.0,
  "price": 0.65,
  "simulated": true
}
```

### 3.2 Configuration Schema

```
.env Configuration:
├── # Wallet Configuration
│   ├── PRIVATE_KEY
│   ├── PROXY_WALLET
│   └── USER_ADDRESSES (comma-separated)
├── # Database
│   └── MONGO_URI
├── # Copy Strategy
│   ├── COPY_STRATEGY (PERCENTAGE|FIXED|ADAPTIVE)
│   ├── COPY_SIZE
│   ├── COPY_PERCENTAGE
│   └── ADAPTIVE_* parameters
├── # Safety Limits
│   ├── MAX_ORDER_SIZE_USD
│   ├── MAX_POSITION_SIZE_USD
│   ├── DAILY_VOLUME_CAP_USD
│   ├── SLIPPAGE_TOLERANCE
│   └── RETRY_LIMIT
├── # Features
│   ├── DEMO_MODE
│   ├── TRADE_AGGREGATION_ENABLED
│   └── STRATEGY_ANALYSIS_ENABLED
└── # Logging
    ├── LOG_LEVEL
    └── LOG_FILE
```

---

## 4. Runtime Architecture

### 4.1 Application Lifecycle

```
┌─────────────────────────────────────────────────────────────────┐
│                        STARTUP SEQUENCE                          │
├─────────────────────────────────────────────────────────────────┤
│  1. Load configuration from .env                                │
│  2. Initialize logging                                          │
│  3. Connect to MongoDB                                          │
│  4. Initialize Polymarket client                                │
│  5. Run health checks (API, DB, Wallet)                         │
│  6. Initialize components (Monitor, Strategy, Executor)         │
│  7. Start WebSocket connection                                  │
│  8. Begin processing loop                                       │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                        MAIN LOOP                                │
├─────────────────────────────────────────────────────────────────┤
│  while running:                                                 │
│    1. Receive trade event from WebSocket                        │
│    2. Store in MongoDB                                          │
│    3. Validate with RiskManager                                 │
│    4. Calculate size with StrategyEngine                        │
│    5. Execute with TradeExecutor                                │
│    6. Update PositionTracker                                    │
│    7. Log results                                               │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      SHUTDOWN SEQUENCE                          │
├─────────────────────────────────────────────────────────────────┤
│  1. Close WebSocket connection                                  │
│  2. Flush pending operations                                    │
│  3. Save final state to MongoDB                                 │
│  4. Close database connection                                   │
│  5. Write shutdown log                                          │
└─────────────────────────────────────────────────────────────────┘
```

### 4.2 Concurrency Model

```
Main Thread (Event Loop)
├── WebSocket Listener (async)
│   └── Receives trade events
│       └── Queues for processing
├── Trade Processor (async)
│   └── Dequeues and processes trades
│       ├── StrategyEngine.calculate_order_size()
│       ├── RiskManager.validate_order()
│       └── TradeExecutor.execute_copy_trade()
├── Health Monitor (thread)
│   └── Periodic health checks
│       ├── API connectivity
│       ├── Database connectivity
│       └── Wallet balance
└── Signal Handler (thread)
    └── Graceful shutdown on SIGTERM/SIGINT
```

---

## 5. Integration Architecture

### 5.1 External Dependencies

| Component | Purpose | Library |
|-----------|---------|--------|
| Polymarket CLOB | Order placement | py-clob-client |
| Polygon Network | Wallet operations | web3.py |
| MongoDB | Data persistence | pymongo |
| WebSocket | Real-time updates | websocket-client |

### 5.2 API Interaction Patterns

```
┌─────────────┐         ┌─────────────┐         ┌─────────────┐
│   PolyCopy  │────────▶│    CLOB     │────────▶│  Polymarket │
│             │  HTTPS  │   API       │         │   Backend   │
└─────────────┘         └─────────────┘         └─────────────┘
       │
       │ WSS
       ▼
┌─────────────┐
│  WebSocket  │
│  Listener   │
└─────────────┘
```

**Rate Limiting**:
- Max 10 orders/second
- Max 100 requests/minute for reads
- Implement request queuing with delays

---

## 6. Security Architecture

### 6.1 Security Boundaries

```
┌─────────────────────────────────────────────────────────────────┐
│                    SECURITY LAYERS                               │
├─────────────────────────────────────────────────────────────────┤
│  Layer 1: Environment Variables                                 │
│  • Private keys stored in .env only                             │
│  • .env never committed to git                                  │
│  • Credentials rotated periodically                             │
├─────────────────────────────────────────────────────────────────┤
│  Layer 2: Input Validation                                      │
│  • All inputs sanitized                                         │
│  • Order sizes validated against limits                         │
│  • Wallet addresses checksummed                                 │
├─────────────────────────────────────────────────────────────────┤
│  Layer 3: Audit Trail                                           │
│  • All trades logged with timestamps                            │
│  • Failed attempts recorded                                     │
│  • Configuration changes logged                                 │
├─────────────────────────────────────────────────────────────────┤
│  Layer 4: Emergency Controls                                    │
│  • Kill switch for immediate stop                               │
│  • Position limits prevent overexposure                         │
│  • Demo mode for safe testing                                   │
└─────────────────────────────────────────────────────────────────┘
```

### 6.2 Credential Management

| Credential | Storage | Rotation |
|------------|---------|----------|
| Private Key | .env file | Manual |
| Proxy Wallet | .env file | N/A |
| MongoDB URI | .env file | Manual |
| API Keys | .env file | Manual |

---

## 7. Deployment Architecture

### 7.1 Development Setup

```bash
# 1. Clone repository
git clone <repo> && cd bot

# 2. Create virtual environment
python -m venv venv && source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure
 cp .env.example .env
 # Edit .env with your credentials

# 5. Run in demo mode
DEMO_MODE=true python -m src.main
```

### 7.2 Production Deployment

```
┌─────────────────────────────────────────┐
│         Production Environment          │
├─────────────────────────────────────────┤
│  Server: VPS/Cloud Instance             │
│  OS: Ubuntu 22.04 LTS                   │
│  Python: 3.11+                          │
│  Process Manager: systemd               │
│  Database: MongoDB Atlas (or local)     │
│  Monitoring: Cloudflare Tunnel + Access │
└─────────────────────────────────────────┘
```

**systemd Service**:
```ini
[Unit]
Description=PolyCopy Trading Bot
After=network.target

[Service]
Type=simple
User=polybot
WorkingDirectory=/opt/polycopy/bot
ExecStart=/opt/polycopy/bot/venv/bin/python -m src.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

---

## 8. Testing Architecture

### 8.1 Test Pyramid

```
         ┌───────────┐
         │    E2E    │  Full integration tests
        ┌┴───────────┴┐
        │ Integration │  API + DB tests
       ┌┴─────────────┴┐
       │    Unit       │  Component tests
       └───────────────┘
```

### 8.2 Test Categories

| Category | Tools | Coverage Target |
|----------|-------|-----------------|
| Unit Tests | pytest | 80%+ |
| Integration Tests | pytest + mongomock | Critical paths |
| E2E Tests | Demo mode | Full workflows |

---

## 9. Monitoring & Observability

### 9.1 Logging Strategy

```python
# Log Levels
DEBUG   # Detailed debugging info
INFO    # Normal operations
WARNING # Potential issues
ERROR   # Failures requiring attention
CRITICAL # System-threatening issues

# Log Format
[2026-04-03 12:00:00] [INFO] [trade_executor] Order placed: BUY 100 @ 0.65 for asset_123
```

### 9.2 Health Checks

| Check | Frequency | Alert Threshold |
|-------|-----------|-----------------|
| API Connectivity | 60s | 3 consecutive failures |
| Database | 60s | Any failure |
| WebSocket | 30s | Not connected |
| Wallet Balance | 300s | Below $10 |

---

## 10. Future Considerations

### 10.1 Scalability Path

1. **Phase 1**: Single wallet, single user (current)
2. **Phase 2**: Multiple wallets, strategy optimization
3. **Phase 3**: Multi-user, web dashboard
4. **Phase 4**: Social features, strategy marketplace

### 10.2 Technical Debt

- Consider asyncio for better concurrency
- Evaluate Redis for real-time caching
- Assess TimescaleDB for time-series data

---

*Architecture prepared for BMAD Phase 2: Planning*
*Next: Create Epics & Stories → Sprint Planning → Implementation*