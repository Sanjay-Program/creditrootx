# CREDITROOT X — Demo Script
# Alchemy University Certification & VC Demo Walkthrough

## Prerequisites
- MetaMask installed with Sepolia ETH
- Node.js 22+, Python 3.14+

---

## Demo Flow (15 minutes)

### Step 1: Landing Page (2 min)
- Open http://localhost:3000
- Show hero: "Financial Identity For Everyone"
- Point to animated score meter (742 demo)
- Show AI explanation badges: "+35 Repayment, -8 Tx Burst"
- Show stats: 4,217 identities, $2.4M volume, 1.8% default rate

### Step 2: Wallet Connect + Score (3 min)
```bash
# Show wallet connection flow
1. Click "Launch App"
2. Connect MetaMask (Sepolia)
3. Show wallet analysis loading
4. Dashboard appears with score 720 "Very Good"
5. Show ScoreMeter SVG animation (score fills 0→720)
6. Show SHAP explainability panel
```

### Step 3: Loan Simulation (3 min)
```bash
# Navigate to /borrow
1. Click "Borrow" in sidebar
2. Enter loan amount: $3,000
3. Duration: 30 days
4. Show simulation result:
   - APY: 8.4% (score-based)
   - LTV: 80% (Very Good tier)
   - Collateral: $600 ETH
   - Weekly payment: $255
5. Click "Request Loan" → MetaMask popup
```

### Step 4: AI Scoring Demo (3 min)
```bash
# Call AI engine directly
curl -X POST http://localhost:8001/score \
  -H "Content-Type: application/json" \
  -d '{
    "wallet_address": "0x742d35Cc6634C0532925a3b8D4C9",
    "features": {
      "wallet_age_days": 547,
      "on_chain_repayment_rate": 0.95,
      "defi_protocol_count": 7,
      "attestation_quality_score": 72,
      "mixer_interaction_flag": 0
    }
  }'

# Show response: score 720, SHAP values, explanations
```

### Step 5: Smart Contract Interaction (2 min)
```bash
cd contracts
npx hardhat console --network localhost

# Live demo
const scorer = await ethers.getContractAt("CreditScorer", SCORER_ADDR)
await scorer.getScore("0xYOUR_WALLET")  # → 720n
await scorer.getScoreTier("0xYOUR_WALLET")  # → "Very Good"
await scorer.getHistory("0xYOUR_WALLET")  # → [snapshots]
```

### Step 6: Governance (2 min)
- Navigate to /governance
- Show active proposal: "Increase max loan to $100k"
- Show votes: 4.2M For / 0.8M Against / 0.2M Abstain
- Show quorum: 2M required (met)
- Demo: cast vote with CRT tokens

---

## Key Talking Points for VCs

1. **TAM**: 1.4B unbanked × average $3k loan = $4.2T addressable market
2. **Moat**: Network effects — more repayments → better scores → more users
3. **Revenue**: 0.5% origination + 1-2% spread = $84M at $5B TVL
4. **Default Rate**: AI model targets <2% vs 5-8% for traditional microfinance
5. **Regulatorily clear**: Non-custodial, users own their data and identity
6. **Traction path**: Start with DeFi-native users, expand to emerging markets

---

## Contract Addresses (Sepolia Testnet)

After deployment, addresses saved to `scripts/deployments/11155111.json`

```json
{
  "TreasuryVault": "0x...",
  "GovernanceToken": "0x...",
  "CreditScorer": "0x...",
  "CreditSoulToken": "0x...",
  "AttestationRegistry": "0x...",
  "DynamicLendingPool": "0x...",
  "ReputationStaking": "0x..."
}
```

View on Etherscan: https://sepolia.etherscan.io/address/0x...
