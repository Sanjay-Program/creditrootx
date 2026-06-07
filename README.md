# CREDITROOT X

<div align="center">

### Decentralized Financial Identity & Undercollateralized Lending Protocol

[![License: MIT](https://img.shields.io/badge/License-MIT-violet.svg)](https://opensource.org/licenses/MIT)
[![Solidity](https://img.shields.io/badge/Solidity-0.8.24-blue)](https://soliditylang.org/)
[![Next.js](https://img.shields.io/badge/Next.js-15-black)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.14-blue)](https://python.org/)
[![Hardhat](https://img.shields.io/badge/Hardhat-Latest-yellow)](https://hardhat.org/)

**Stripe + Plaid + Aave + Credit Bureau — reimagined for Web3.**

*Financial identity for the 1.4 billion globally unbanked.*

[Launch App](https://creditrootx.app) · [Docs](./docs) · [API Reference](./docs/api.md) · [Whitepaper](./docs/whitepaper.md)

</div>

---

## Overview

CREDITROOT X is a production-grade decentralized financial identity and undercollateralized lending protocol. It creates portable credit identities using on-chain wallet behavior, repayment history, community attestations, AI fraud detection, and DeFi interactions.

### What It Does

- **On-Chain Credit Scoring** (300–900 range) — AI-powered, oracle-verified, modular
- **Soulbound NFT Identity** (ERC-5192) — non-transferable, one per wallet
- **Undercollateralized Loans** — up to 110% LTV for high scorers
- **Community Attestations** — stake CRT to vouch for borrowers
- **Cross-Chain Reputation** — portable identity across Ethereum, Polygon, Base
- **DAO Governance** — CRT token holders vote on all protocol parameters
- **AI Fraud Detection** — Isolation Forest + Graph ML blocks sybil wallets

---

## Repository Structure

```
creditrootx/
├── apps/
│   ├── frontend/          # Next.js 15 + TypeScript + TailwindCSS + ShadCN
│   └── backend/           # FastAPI + PostgreSQL + Redis + GraphQL
├── contracts/             # Solidity smart contracts
│   ├── src/
│   │   ├── CreditScorer.sol          # Credit scoring engine (300-900)
│   │   ├── CreditSoulToken.sol       # ERC-5192 soulbound NFT
│   │   ├── AttestationRegistry.sol   # Community vouching
│   │   ├── DynamicLendingPool.sol    # Undercollateralized lending
│   │   ├── ReputationStaking.sol     # CRT staking + guarantees
│   │   ├── GovernanceToken.sol       # CRT ERC20 + voting
│   │   ├── DAOGovernor.sol           # Protocol governance
│   │   └── TreasuryVault.sol         # Reserve management
│   ├── test/              # Hardhat + Foundry tests
│   └── scripts/           # Deployment scripts
├── ai-engine/             # AI scoring engine (XGBoost + SHAP)
├── indexer/               # Blockchain event indexer (viem)
├── docs/                  # Architecture, whitepaper, API docs
├── docker/                # Dockerfiles per service
├── k8s/                   # Kubernetes manifests
└── .github/               # CI/CD workflows
```

---

## Smart Contracts

| Contract | Description | Network |
|----------|-------------|---------|
| `CreditScorer` | Behavioral credit scoring, 300–900 range, AI oracle ingestion | Sepolia, Amoy, Base |
| `CreditSoulToken` | ERC-5192 soulbound NFT identity | Sepolia, Amoy, Base |
| `AttestationRegistry` | Community vouching with stake-to-attest | Sepolia |
| `DynamicLendingPool` | Score-based LTV, dynamic APY, liquidation | Sepolia |
| `ReputationStaking` | CRT staking tiers, borrower guarantees | Sepolia |
| `GovernanceToken` | CRT — 1B supply, ERC20Votes, staking | Sepolia |
| `DAOGovernor` | 7-day voting, 4% quorum, Timelock | Sepolia |
| `TreasuryVault` | Multi-sig reserves, yield strategies | Sepolia |

### Score-Based LTV Table

| Credit Score | Tier | LTV | APY Range |
|-------------|------|-----|-----------|
| 800–900 | Exceptional | 110% (uncollateralized) | 5–8% |
| 650–799 | Very Good | 80% | 8–12% |
| 500–649 | Good | 60% | 12–18% |
| 400–499 | Fair | 30% | 18–25% |
| 300–399 | Poor | Not eligible | — |

---

## Tech Stack

### Frontend
- **Next.js 15** + TypeScript + App Router
- **TailwindCSS** + ShadCN UI
- **Framer Motion** — animations
- **Recharts** — analytics charts
- **RainbowKit + Wagmi + Viem** — wallet connection
- **Zustand + React Query** — state management

### Backend
- **FastAPI** — REST + WebSocket API
- **PostgreSQL 16** + SQLAlchemy + Alembic
- **Redis 7** — caching + rate limiting
- **Strawberry GraphQL** — unified data layer
- **JWT + SIWE** — wallet authentication

### Blockchain
- **Solidity 0.8.24** — all contracts
- **Hardhat** — testing + deployment
- **Foundry** — fuzz testing
- **OpenZeppelin** — secure primitives
- **ERC-5192** — soulbound token standard

### AI Engine
- **XGBoost** — primary credit scorer
- **LightGBM** — fraud detection
- **SHAP** — explainability
- **Isolation Forest** — anomaly detection
- **Graph ML** — sybil detection
- **FastAPI** — scoring microservice

---

## Quick Start

### Prerequisites
- Node.js 22+
- Python 3.14+
- Docker + Docker Compose

### 1. Clone & Setup

```bash
git clone https://github.com/yourorg/creditrootx
cd creditrootx
cp .env.example .env
# Fill in your API keys in .env
```

### 2. Install Contract Dependencies

```bash
cd contracts
npm install
npx hardhat compile
npx hardhat test
```

### 3. Start Local Stack

```bash
docker-compose up -d postgres redis
cd apps/backend && pip install -r requirements.txt && uvicorn main:app --reload
cd ai-engine && uvicorn api.server:app --port 8001 --reload
cd apps/frontend && npm install && npm run dev
```

### 4. Deploy Contracts Locally

```bash
cd contracts
npx hardhat node           # Start local node
npx hardhat run scripts/deploy.ts --network localhost
```

### 5. Deploy to Testnet

```bash
cd contracts
npx hardhat run scripts/deploy.ts --network sepolia
npx hardhat run scripts/deploy.ts --network polygon-amoy
npx hardhat run scripts/deploy.ts --network base-sepolia
```

---

## Environment Variables

Copy `.env.example` and fill in your values:

```bash
# Blockchain
DEPLOYER_PRIVATE_KEY=0x...
ALCHEMY_API_KEY=...
ETHERSCAN_API_KEY=...

# Database
DATABASE_URL=postgresql+asyncpg://...

# Redis
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=...  # 256-bit random key
```

See `.env.example` for all variables.

---

## Testing

```bash
# Smart contracts
cd contracts
npx hardhat test
npx hardhat coverage

# Foundry fuzz tests
forge test

# Backend
cd apps/backend
pytest tests/ -v --cov

# AI engine
cd ai-engine
python models/credit_scorer.py   # smoke test
pytest tests/ -v
```

---

## Architecture

```
                    ┌─────────────────────────────┐
                    │      Next.js Frontend        │
                    │  RainbowKit + Wagmi + Viem   │
                    └──────────┬──────────────────┘
                               │ REST / GraphQL / WebSocket
                    ┌──────────▼──────────────────┐
                    │      FastAPI Backend         │
                    │  PostgreSQL + Redis Cache    │
                    └──────┬───────────────────────┘
              ┌────────────┘        └────────────────┐
   ┌──────────▼────────┐          ┌─────────────────▼──────┐
   │   AI Engine       │          │   Blockchain Indexer    │
   │  XGBoost + SHAP  │          │   viem + PostgreSQL     │
   └──────────┬────────┘          └─────────────────┬──────┘
              │ AI Scores                            │ Events
   ┌──────────▼──────────────────────────────────────▼──────┐
   │                  EVM Smart Contracts                    │
   │   CreditScorer · SoulToken · LendingPool · DAO         │
   │   Sepolia · Polygon Amoy · Base Sepolia                │
   └─────────────────────────────────────────────────────────┘
```

---

## Tokenomics (CRT — CreditRoot Token)

| Allocation | Amount | % | Vesting |
|-----------|--------|---|---------|
| Community Rewards | 400M | 40% | 4 years linear |
| Treasury | 200M | 20% | DAO-controlled |
| Team | 150M | 15% | 4yr, 1yr cliff |
| Investors | 100M | 10% | 2yr, 6mo cliff |
| Ecosystem | 100M | 10% | 3 years |
| Liquidity | 50M | 5% | Immediate |
| **Total** | **1B** | **100%** | |

---

## Roadmap

| Quarter | Milestone |
|---------|-----------|
| Q2 2026 | Testnet launch (Sepolia + Amoy + Base) |
| Q3 2026 | Security audit + Mainnet beta |
| Q4 2026 | Mobile PWA + SMS onboarding |
| Q1 2027 | LayerZero cross-chain reputation bridge |
| Q2 2027 | ZK identity verification (zkSync) |
| Q3 2027 | UPI integration + emerging markets expansion |
| Q4 2027 | ISO 20022 bridge + TradFi integrations |

---

## Security

- All contracts: `Pausable`, `AccessControl`, `ReentrancyGuard`
- Multi-sig ownership via Safe
- Timelock: 2-day delay on governance execution
- Slither + Mythril automated scanning
- Foundry invariant fuzz testing
- Rate limiting on all APIs
- Anti-sybil on loan eligibility
- See [Security Documentation](./docs/security.md)

---

## Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feat/your-feature`
3. Run tests: `npx hardhat test && pytest tests/`
4. Submit PR with description

---

## License

MIT License — see [LICENSE](./LICENSE)

---

<div align="center">

Built for Alchemy University · Hackathons · Startup Accelerators · VC Demos

*Financial identity for the world.*

</div>
# creditrootx
