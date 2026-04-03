---
title: PolyCopy - Polymarket Copy Trading Bot PRD
date: 2026-04-03
author: BMAD Analyst (Mary)
version: 1.0.0
status: draft
product_brief: product-brief-polycopy-2026-04-03.md
---

# Product Requirements Document (PRD)
## PolyCopy - Polymarket Copy Trading Bot

---

## 1. Executive Summary

PolyCopy is a Python-based automated copy trading bot for Polymarket prediction markets. The bot monitors specified trader wallets and replicates their trades according to configurable strategies, enabling users to benefit from proven traders' expertise.

### Key Objectives
- Automate trade copying from profitable Polymarket wallets
- Provide flexible copy strategies (percentage, fixed, adaptive)
- Ensure safety with comprehensive risk controls
- Enable strategy research and reverse engineering

---

## 2. Functional Requirements

### FR-001: Wallet Monitoring System

| Attribute | Value |
|-----------|-------|
| **ID** | FR-001 |
| **Priority** | P0 (Critical) |
| **Description** | Monitor specified trader wallets for new trades |

**Requirements:**
- FR-001.1: System shall accept 1-10 wallet addresses to monitor
- FR-001.2: System shall detect new trades within 5 seconds of execution
- FR-001.3: System shall fetch and store trade details (asset, side, size, price, timestamp)
- FR-001.4: System shall maintain WebSocket connection with automatic reconnection
- FR-001.5: System shall handle connection failures gracefully with exponential backoff

**Acceptance Criteria:**
- [ ] WebSocket connects successfully and receives trade events
- [ ] Trade detection latency < 5 seconds
- [ ] Automatic reconnection after connection loss
- [ ] No missed trades during reconnection

---

### FR-002: Copy Strategy Engine

| Attribute | Value |
|-----------|-------|
| **ID** | FR-002 |
| **Priority** | P0 (Critical) |
| **Description** | Calculate order sizes based on selected copy strategy |

**Requirements:**
- FR-002.1: System shall support PERCENTAGE strategy (copy X% of trader's order)
- FR-002.2: System shall support FIXED strategy (copy fixed USD amount)
- FR-002.3: System shall support ADAPTIVE strategy (dynamic percentage based on order size)
- FR-002.4: System shall validate calculated order size against minimum thresholds
- FR-002.5: System shall cap order size at maximum configured limit
- FR-002.6: System shall check available balance before order placement

**Strategy Specifications:**

#### PERCENTAGE Strategy
```
order_size = trader_order_size × (COPY_PERCENTAGE / 100)
order_size = min(order_size, MAX_ORDER_SIZE_USD)
order_size = max(order_size, MIN_ORDER_SIZE_USD)
```

#### FIXED Strategy
```
order_size = COPY_SIZE (constant)
order_size = min(order_size, available_balance)
```

#### ADAPTIVE Strategy
```
if trader_size < threshold_small:
    percentage = ADAPTIVE_MIN_PERCENT
elif trader_size > threshold_large:
    percentage = ADAPTIVE_MAX_PERCENT
else:
    # Linear interpolation
    percentage = interpolate(ADAPTIVE_MIN_PERCENT, ADAPTIVE_MAX_PERCENT)

order_size = trader_order_size × (percentage / 100)
```

**Acceptance Criteria:**
- [ ] Each strategy calculates correct order sizes
- [ ] Minimum order size enforced ($1.00 USD)
- [ ] Maximum order size enforced (configurable)
- [ ] Balance check prevents overdraft
- [ ] Strategy can be changed without restart

---

### FR-003: Trade Execution Engine

| Attribute | Value |
|-----------|-------|
| **ID** | FR-003 |
| **Priority** | P0 (Critical) |
| **Description** | Execute orders on Polymarket via CLOB API |

**Requirements:**
- FR-003.1: System shall place market orders via CLOB API
- FR-003.2: System shall place limit orders with specified price
- FR-003.3: System shall retry failed orders up to RETRY_LIMIT times
- FR-003.4: System shall use exponential backoff between retries
- FR-003.5: System shall log all order attempts and results
- FR-003.6: System shall handle insufficient balance errors gracefully
- FR-003.7: System shall respect rate limits (max 10 orders/second)

**Order Types:**
- BUY: Purchase outcome tokens (bet on YES/NO)
- SELL: Sell existing position
- MERGE: Combine YES and NO tokens into USDC

**Acceptance Criteria:**
- [ ] Orders placed successfully via CLOB API
- [ ] Retry logic works with exponential backoff
- [ ] Failed orders logged with error details
- [ ] Rate limiting enforced
- [ ] No duplicate orders from retries

---

### FR-004: Position Management

| Attribute | Value |
|-----------|-------|
| **ID** | FR-004 |
| **Priority** | P1 (High) |
| **Description** | Track and manage user positions |

**Requirements:**
- FR-004.1: System shall track current positions across all markets
- FR-004.2: System shall calculate position size from historical BUY trades
- FR-004.3: System shall update position after SELL trades
- FR-004.4: System shall handle market resolution and payout
- FR-004.5: System shall support auto-redeem after market resolution

**Acceptance Criteria:**
- [ ] Position sizes accurate after trades
- [ ] Historical trades stored in database
- [ ] Position updates atomic (no race conditions)
- [ ] Market resolution detected and handled

---

### FR-005: Demo Mode

| Attribute | Value |
|-----------|-------|
| **ID** | FR-005 |
| **Priority** | P1 (High) |
| **Description** | Simulate trading without real orders |

**Requirements:**
- FR-005.1: System shall run in demo mode when DEMO_MODE=true
- FR-005.2: Demo mode shall simulate all trading operations
- FR-005.3: Demo mode shall log simulated trades to demo_trades table
- FR-005.4: Demo mode shall calculate expected P&L
- FR-005.5: Demo mode shall support configurable duration

**Acceptance Criteria:**
- [ ] No real orders placed in demo mode
- [ ] Trade simulation realistic
- [ ] Demo results saved for analysis
- [ ] Demo mode toggleable via environment variable

---

### FR-006: Strategy Analyzer

| Attribute | Value |
|-----------|-------|
| **ID** | FR-006 |
| **Priority** | P2 (Medium) |
| **Description** | Analyze and reverse-engineer trader strategies |

**Requirements:**
- FR-006.1: System shall fetch historical trades for specified wallets
- FR-006.2: System shall analyze trading patterns (timing, frequency)
- FR-006.3: System shall calculate win rates and profit metrics
- FR-006.4: System shall identify preferred market categories
- FR-006.5: System shall classify strategy type (momentum, mean-reversion, etc.)
- FR-006.6: System shall generate actionable recommendations

**Acceptance Criteria:**
- [ ] Historical data fetched successfully
- [ ] Analysis metrics calculated correctly
- [ ] Strategy classification accurate
- [ ] Recommendations actionable

---

### FR-007: Risk Management

| Attribute | Value |
|-----------|-------|
| **ID** | FR-007 |
| **Priority** | P0 (Critical) |
| **Description** | Enforce safety limits and risk controls |

**Requirements:**
- FR-007.1: System shall enforce maximum order size limit
- FR-007.2: System shall enforce maximum position size limit
- FR-007.3: System shall enforce daily volume cap
- FR-007.4: System shall enforce slippage tolerance
- FR-007.5: System shall pause trading if consecutive failures exceed threshold
- FR-007.6: System shall support emergency stop (kill switch)

**Risk Limits:**
| Limit | Default | Description |
|-------|---------|-------------|
| MAX_ORDER_SIZE_USD | $100 | Maximum single order value |
| MAX_POSITION_SIZE_USD | $500 | Maximum position in single market |
| DAILY_VOLUME_CAP_USD | $1000 | Maximum daily trading volume |
| SLIPPAGE_TOLERANCE | 5% | Maximum acceptable price deviation |
| CONSECUTIVE_FAILURES | 5 | Failures before pause |

**Acceptance Criteria:**
- [ ] All limits enforced correctly
- [ ] Trading pauses when limits exceeded
- [ ] Kill switch works immediately
- [ ] Limit violations logged

---

## 3. Non-Functional Requirements

### NFR-001: Performance

| Requirement | Target |
|-------------|--------|
| Trade detection latency | < 5 seconds |
| Order placement latency | < 500ms |
| WebSocket reconnection | < 10 seconds |
| CPU usage | < 20% idle, < 50% active |
| Memory usage | < 512MB |

### NFR-002: Reliability

| Requirement | Target |
|-------------|--------|
| Bot uptime | > 99.5% |
| Trade success rate | > 95% |
| Data persistence | Zero data loss |
| Recovery time | < 60 seconds |

### NFR-003: Security

| Requirement | Description |
|-------------|-------------|
| Key storage | Private keys in environment variables only |
| No git commits | .env file never committed |
| Audit trail | All trades logged with timestamps |
| Input validation | All user inputs sanitized |

### NFR-004: Maintainability

| Requirement | Description |
|-------------|-------------|
| Code coverage | > 80% for critical paths |
| Documentation | All public functions documented |
| Logging | Structured logging with levels |
| Configuration | All settings configurable via .env |

---

## 4. User Stories

### Epic 1: Core Trading

| ID | Story | Priority |
|----|-------|----------|
| US-001 | As a user, I want to specify wallet addresses to copy so I can follow specific traders | P0 |
| US-002 | As a user, I want to choose a copy strategy (percentage/fixed/adaptive) so I can control risk | P0 |
| US-003 | As a user, I want the bot to automatically execute copies so I don't miss trades | P0 |
| US-004 | As a user, I want to set maximum order sizes so I don't overexpose | P0 |
| US-005 | As a user, I want to see trade logs so I can verify bot activity | P1 |

### Epic 2: Safety & Risk

| ID | Story | Priority |
|----|-------|----------|
| US-006 | As a user, I want a demo mode so I can test without risking money | P1 |
| US-007 | As a user, I want daily volume caps so I limit my exposure | P0 |
| US-008 | As a user, I want a kill switch so I can stop immediately | P0 |
| US-009 | As a user, I want slippage protection so I don't buy at bad prices | P1 |

### Epic 3: Strategy Research

| ID | Story | Priority |
|----|-------|----------|
| US-010 | As a user, I want to analyze wallet performance so I choose good traders | P2 |
| US-011 | As a user, I want win rate statistics so I assess trader quality | P2 |
| US-012 | As a user, I want strategy classification so I understand trading style | P2 |

---

## 5. Technical Constraints

### TC-001: External Dependencies
- Polymarket CLOB API (subject to rate limits)
- Polygon network (for wallet operations)
- MongoDB (for trade history storage)

### TC-002: Platform Requirements
- Python 3.9+
- py-clob-client library
- pymongo for database
- websocket-client for real-time updates

### TC-003: Security Constraints
- Private keys must be stored securely
- No credentials in source code
- All API calls over HTTPS/WSS

---

## 6. Risks & Mitigations

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| API rate limiting | High | Medium | Implement request queuing, respect limits |
| WebSocket disconnection | Medium | High | Auto-reconnection with backoff |
| Market volatility | High | High | Slippage tolerance, position limits |
| Database failure | High | Low | Graceful degradation, local caching |
| API breaking changes | Critical | Low | Abstract API layer, version pinning |

---

## 7. Out of Scope

- Web dashboard (Phase 2)
- Multi-user support (Phase 2)
- Mobile app (Phase 3)
- Social features (Phase 3)
- Advanced charting (Phase 2)

---

## 8. Success Metrics

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Bot uptime | > 99.5% | Health check monitoring |
| Trade success rate | > 95% | Order execution logs |
| Copy accuracy | > 90% | Time-based comparison |
| User profitability | Positive ROAS | Monthly P&L calculation |
| Demo mode adoption | > 80% | Demo vs live ratio |

---

## 9. Appendices

### A. Glossary
- **CLOB**: Central Limit Order Book - Polymarket's trading mechanism
- **ROAS**: Return on Ad Spend (profit/cost ratio)
- **USDC**: USD Coin - stablecoin used on Polymarket
- **YES/NO**: Outcome tokens for prediction markets

### B. References
- Polymarket CLOB API Documentation
- py-clob-client Python Library
- Original TypeScript Bot Architecture

---

*PRD prepared for BMAD Phase 1: Analysis*
*Next: Validate PRD → Create Architecture → Epics & Stories*