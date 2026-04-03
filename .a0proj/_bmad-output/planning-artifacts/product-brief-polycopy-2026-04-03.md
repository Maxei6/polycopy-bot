---
stepsCompleted: [1, 2, 3, 4, 5]
date: 2026-04-03
author: BMAD Analyst (Mary)
status: draft
---

# Product Brief: Polymarket Copy Trading Bot (PolyCopy)

## 1. Product Vision

**PolyCopy** is an intelligent copy trading bot for Polymarket that automatically monitors and replicates trades from proven top-performing wallet addresses. The bot enables users to leverage the expertise of successful traders without requiring deep market analysis skills.

### Core Value Proposition
- **Passive Income**: Copy winning traders automatically
- **Risk Management**: Built-in safety controls and position limits
- **Smart Filtering**: Only copy trades from wallets with proven track records
- **Flexible Strategies**: Multiple copy modes (percentage, fixed, adaptive)

## 2. Target Users

| User Type | Description | Primary Need |
|-----------|-------------|--------------|
| **Retail Investors** | Individual traders wanting exposure to Polymarket | Passive income, simplicity |
| **Crypto Enthusiasts** | Users familiar with DeFi but new to prediction markets | Low barrier to entry |
| **Quantitative Traders** | Data-driven users wanting systematic strategies | Customization, data access |
| **Portfolio Managers** | Professionals managing multiple accounts | Multi-wallet support, reporting |

## 3. Key Features

### MVP Features (Phase 1)
1. **Wallet Monitoring**
   - Track specified trader wallets via Polymarket CLOB API
   - WebSocket real-time trade detection
   - Historical trade analysis

2. **Copy Strategies**
   - **PERCENTAGE**: Copy X% of trader's order size
   - **FIXED**: Copy fixed USD amount per trade
   - **ADAPTIVE**: Dynamic percentage based on order size with tiered multipliers

3. **Safety Controls**
   - Maximum order size limits
   - Maximum position size limits
   - Daily volume caps
   - Slippage tolerance configuration
   - Demo mode for testing

4. **Trade Execution**
   - Automatic order placement via CLOB API
   - Post-order processing (merge, buy, sell strategies)
   - Retry logic with exponential backoff
   - Atomic database operations to prevent race conditions

### Future Features (Phase 2+)
- **Strategy Analyzer**: Reverse-engineer top wallet strategies
- **Telegram Notifications**: Real-time trade alerts
- **Performance Dashboard**: Web UI for monitoring
- **Multi-chain Support**: Expand beyond Polygon
- **Social Features**: Leaderboard, strategy sharing

## 4. Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Uptime** | >99.5% | Bot availability monitoring |
| **Trade Success Rate** | >95% | Successful order executions |
| **Copy Accuracy** | >90% | Trades executed within 2s of source |
| **User Profitability** | Positive ROAS | Monthly profit/loss tracking |
| **Latency** | <500ms | Order placement latency |

## 5. Constraints

### Technical Constraints
- Polymarket CLOB API rate limits
- WebSocket connection stability
- Polygon network gas costs
- MongoDB storage costs

### Security Constraints
- Private keys must never be committed to git
- API credentials stored in environment variables only
- All trades logged for audit trail
- No admin functions accessible remotely

### Business Constraints
- Initial development budget: Time-limited
- Operating costs: Minimize (target <$50/month)
- Legal compliance: Respect Polymarket ToS

## 6. MVP Scope

### In Scope
- ✅ Single-user bot (one wallet)
- ✅ Monitor 1-10 trader wallets
- ✅ Three copy strategies (percentage, fixed, adaptive)
- ✅ MongoDB for trade history
- ✅ Demo mode for testing
- ✅ CLI-based interface
- ✅ Basic logging

### Out of Scope (Phase 2)
- ❌ Web dashboard
- ❌ Multi-user support
- ❌ Mobile app
- ❌ Social/copy-following features
- ❌ Advanced charting

## 7. Risks

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| API changes | High | Medium | Abstract API calls, monitor Polymarket updates |
| Market volatility | Medium | High | Slippage tolerance, position limits |
| Wallet tracking failure | Medium | Low | Health checks, alerting |
| Security breach | Critical | Low | Key rotation, audit logging |

## 8. Recommended Next Steps

1. **Create PRD** - Detailed product requirements document
2. **Architecture Design** - Technical architecture and component design
3. **Epics & Stories** - Break down into development tasks
4. **Implementation** - Build MVP features
5. **Testing** - Demo mode validation, integration tests
6. **Deployment** - Production setup and monitoring

---

*Brief prepared for BMAD Phase 1: Analysis*
*Next: Create PRD (Product Requirements Document)*