# CREDITROOT X — Whitepaper v1.0

**Decentralized Financial Identity Protocol for the Globally Unbanked**

*May 2026*

---

## Abstract

CREDITROOT X introduces a decentralized protocol for constructing portable financial identities anchored to cryptographic wallet addresses. By synthesizing on-chain behavioral signals, community attestations, AI-computed risk assessments, and DeFi repayment histories, the protocol produces a standardized credit score (300–900) that unlocks access to undercollateralized loans and financial services historically inaccessible to the 1.4 billion globally unbanked.

The protocol consists of eight interconnected smart contracts deployed across Ethereum-compatible chains, a machine learning scoring engine (XGBoost + Graph Neural Networks), a community attestation system with economic slashing, and a DAO governance framework for continuous protocol evolution.

---

## 1. Problem Statement

### 1.1 The Global Credit Gap

1.4 billion adults worldwide lack access to formal financial services. This exclusion stems from:

- **No credit history**: Traditional bureaus (Experian, CIBIL) require years of bank-mediated transactions.
- **Geographic exclusion**: 46% of adults in Sub-Saharan Africa are unbanked; 22% in South Asia.
- **Documentation barriers**: 990M adults lack government-issued identification.
- **High intermediary costs**: Remittance fees average 6.4% globally.

### 1.2 Existing Solutions Are Insufficient

| Solution | Limitation |
|----------|-----------|
| Microfinance (Grameen) | Not scalable, high operational cost |
| Mobile money (M-Pesa) | Siloed, non-portable credit |
| DeFi lending (Aave) | Requires overcollateralization (150%+) |
| KYC-based neobanks | Excludes undocumented populations |
| Reputation protocols (Goldfinch) | Limited credit model sophistication |

### 1.3 The Opportunity

Web3 creates a new primitive: **cryptographic wallets as financial identity roots**. Every DeFi interaction, repayment, DAO vote, and attestation creates verifiable, tamper-proof behavioral data. CREDITROOT X converts this data into portable credit identity.

---

## 2. Protocol Architecture

### 2.1 Credit Score Model

The credit score S is computed as:

```
S = MIN_SCORE + Σᵢ (componentᵢ × weightᵢ / totalWeight) × (MAX_SCORE - MIN_SCORE)
```

Where:
- MIN_SCORE = 300, MAX_SCORE = 900
- Components: wallet age (15%), repayment (25%), DeFi activity (15%), tx frequency (10%), attestations (10%), AI oracle (15%), governance (5%)
- Components are 0–100 scores computed off-chain and submitted by trusted oracle relayers

### 2.2 Soulbound Identity (ERC-5192)

Each wallet receives exactly one CreditSoul token:
- **Non-transferable**: Enforced at the `_update()` hook level
- **Dynamic metadata**: IPFS-hosted JSON updated on score changes
- **Score tier encoding**: "Poor" / "Fair" / "Good" / "Very Good" / "Exceptional"
- **Composable**: Other protocols can query `CreditSoulToken.getIdentity(wallet)`

### 2.3 Lending Pool Mechanics

**LTV Schedule:**

| Score | LTV | APY Formula |
|-------|-----|-------------|
| ≥800  | 110% | `baseAPY + 0` |
| ≥650  | 80%  | `baseAPY + (900-score)×0.006` |
| ≥500  | 60%  | `baseAPY + (900-score)×0.006` |
| ≥400  | 30%  | `baseAPY + (900-score)×0.006` |

**Dynamic APY** incorporates:
- Base rate: 5% (governance-adjustable)
- Risk premium: inversely proportional to credit score
- Utilization premium: `utilization% × 20bps`

**Liquidation**: After 3-day grace period post-due-date, liquidators receive collateral + 5% bonus.

### 2.4 Attestation System

The community vouching mechanism introduces a trust graph:

```
AttestationWeight = (StakedAmount / MinStake) × (50 + AttesterReputation/2)
```

Attesters stake CRT tokens to guarantee a subject. Fraudulent attestation results in:
- 20-point reputation penalty
- Token slashing (governance-set rate)
- Ban at reputation = 0

### 2.5 AI Scoring Engine

**Input**: 40+ on-chain signals across 8 categories:
1. Wallet characteristics (age, tx frequency, counterparty diversity)
2. Value metrics (volume, stablecoin ratio)
3. DeFi behavior (protocol diversity, AMM usage)
4. Repayment history (on-chain loan data)
5. Social reputation (attestation quality)
6. Governance participation (DAO votes)
7. Risk signals (mixer interactions, flash loans, burst patterns)
8. Behavioral patterns (time-of-day entropy, chain diversity)

**Model**: XGBoost regressor (500 trees, depth 6) trained on synthetic + labeled on-chain data. Supplemented by Graph Neural Networks for wallet relationship analysis.

**Explainability**: SHAP (SHapley Additive exPlanations) values computed for every prediction, surfaced to users as human-readable factor contributions.

**Fraud Detection**: Isolation Forest anomaly detection identifies wallets with:
- Mixer protocol interactions → +0.5 fraud probability
- Tx burst score > 0.8 → +0.2
- Wallet age < 30 days → +0.1

---

## 3. Token Economics (CRT)

### 3.1 CRT Utility

- **Governance voting** (stake to amplify voting power)
- **Attestation collateral** (stake to vouch for borrowers)
- **Protocol fee payments** (origination fee discounts)
- **Staking yield** (12% base APY, up to 18% with 2-year lock)

### 3.2 Supply Distribution

| Allocation | Amount | % | Vesting |
|-----------|--------|---|---------|
| Community Rewards | 400M | 40% | 4-year linear |
| Treasury | 200M | 20% | DAO-controlled |
| Team | 150M | 15% | 4yr, 1yr cliff |
| Investors | 100M | 10% | 2yr, 6mo cliff |
| Ecosystem | 100M | 10% | 3 years |
| Liquidity | 50M | 5% | Immediate |
| **Total** | **1B CRT** | 100% | |

### 3.3 Value Accrual

Protocol revenue flows to treasury from:
1. Origination fee: 0.5% of loan principal
2. Interest rate spread: 1–2% of borrower APY
3. Attestation slashing: 100% to treasury
4. Governance proposal fees: 100 CRT burned

Treasury allocates 50% to CRT buyback-and-burn, 30% to reserve growth, 20% to ecosystem grants.

---

## 4. Governance

All protocol parameters are governed by CRT holders:

- **Voting period**: 7 days
- **Quorum**: 4% of total supply
- **Timelock**: 2-day execution delay
- **Proposal threshold**: 100,000 CRT

Governable parameters:
- Scoring weights (per component)
- Base APY
- Minimum credit score for loan eligibility
- LTV ratios
- Oracle set
- Treasury allocations
- Emergency pause authority

---

## 5. Security Model

### 5.1 Smart Contract Security

- `ReentrancyGuard` on all state-changing functions
- `Pausable` emergency halt mechanism
- `AccessControl` role-based permissions
- TimelockController: 2-day delay on governance actions
- Safe multisig: 3-of-5 for admin operations

### 5.2 Oracle Security

- Multiple independent oracle relayers (quorum voting)
- Slashable stake on oracle relayers
- On-chain verification of score bounds (300–900)
- Heartbeat monitoring; stale scores revert to BASE_SCORE

### 5.3 Anti-Sybil

- ERC-5192 one-per-wallet enforcement
- AI sybil detection (graph clustering + wallet age)
- Attestation lock-in period before weight activated
- Social graph requirement (minimum 2 connections)

---

## 6. Deployment

### 6.1 Testnet Phase (Current)
- Sepolia (Ethereum testnet)
- Polygon Amoy
- Base Sepolia

### 6.2 Mainnet Roadmap
- Q3 2026: Audited mainnet beta
- Q4 2026: Full launch with liquidity mining

---

## 7. Competitive Analysis

| Protocol | Credit Model | Undercollateralized | Portable | AI | Governance |
|----------|-------------|---------------------|----------|----|----|
| Aave | None | ✗ | ✗ | ✗ | ✓ |
| Goldfinch | Off-chain | ✓ | ✗ | ✗ | ✓ |
| Maple Finance | KYB | ✓ | ✗ | ✗ | ✓ |
| TrueFi | Off-chain | ✓ | ✗ | ✗ | ✓ |
| **CREDITROOT X** | **On-chain AI** | **✓** | **✓** | **✓** | **✓** |

---

## 8. Future Work

- **ZK Identity**: zkSNARK-based private credential verification
- **LayerZero Bridge**: Cross-chain score propagation
- **SMS Onboarding**: Feature phone access (USSD/SMS)
- **DID Integration**: W3C DID standard compatibility
- **TradFi Bridge**: ISO 20022 credit report export
- **UPI Integration**: India UPI payment history ingestion

---

## References

1. ERC-5192: Minimal Soulbound NFTs (Weiss et al., 2022)
2. SHAP: A Unified Approach to Interpreting Model Predictions (Lundberg & Lee, 2017)
3. World Bank Global Findex Database 2021
4. Sybil: A Technique for Social Network-Based Sybil Detection (Yu et al., 2006)
5. Isolation Forest (Liu et al., 2008)

---

*CREDITROOT X Protocol Team — May 2026*

*This document is for informational purposes only and does not constitute financial advice or an offer to sell securities.*
