-- =========================================================
-- CREDITROOT X — PostgreSQL DDL Initialization Schema
-- Matches apps/backend/models/models.py ORM structure
-- =========================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ─────────────────────────────────────────────────────────
-- 1. USERS TABLE
-- ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    wallet_address VARCHAR(42) UNIQUE NOT NULL,
    ens_name VARCHAR(255),
    did VARCHAR(512),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    kyc_verified BOOLEAN DEFAULT FALSE,
    nonce VARCHAR(64)
);

CREATE INDEX IF NOT EXISTS ix_users_wallet_address ON users(wallet_address);

-- ─────────────────────────────────────────────────────────
-- 2. CREDIT PROFILES TABLE
-- ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS credit_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    wallet_address VARCHAR(42) UNIQUE NOT NULL,
    
    current_score INTEGER DEFAULT 500,
    score_tier VARCHAR(50) DEFAULT 'Fair',
    risk_band VARCHAR(10) DEFAULT 'C',
    
    wallet_age_score INTEGER DEFAULT 50,
    tx_frequency_score INTEGER DEFAULT 50,
    repayment_score INTEGER DEFAULT 50,
    defi_score INTEGER DEFAULT 50,
    attestation_score INTEGER DEFAULT 50,
    ai_oracle_score INTEGER DEFAULT 50,
    governance_score INTEGER DEFAULT 50,
    
    fraud_probability FLOAT DEFAULT 0.0,
    sybil_probability FLOAT DEFAULT 0.0,
    trust_score FLOAT DEFAULT 0.5,
    
    soul_token_id BIGINT,
    soul_token_uri VARCHAR(512),
    
    last_scored_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_credit_profiles_wallet_address ON credit_profiles(wallet_address);

-- ─────────────────────────────────────────────────────────
-- 3. SCORE HISTORY TABLE
-- ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS score_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    profile_id UUID NOT NULL REFERENCES credit_profiles(id) ON DELETE CASCADE,
    wallet_address VARCHAR(42) NOT NULL,
    score INTEGER NOT NULL,
    score_delta INTEGER DEFAULT 0,
    trigger VARCHAR(100),
    tx_hash VARCHAR(66),
    block_number BIGINT,
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    shap_values JSONB,
    positive_signals JSONB,
    negative_signals JSONB
);

CREATE INDEX IF NOT EXISTS ix_score_history_wallet_address ON score_history(wallet_address);
CREATE INDEX IF NOT EXISTS ix_score_history_wallet_time ON score_history(wallet_address, recorded_at);

-- ─────────────────────────────────────────────────────────
-- 4. LOANS TABLE
-- ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS loans (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    on_chain_loan_id BIGINT UNIQUE,
    borrower_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    borrower_address VARCHAR(42) NOT NULL,
    
    principal BIGINT NOT NULL,
    asset_address VARCHAR(42) NOT NULL,
    asset_symbol VARCHAR(10) DEFAULT 'USDC',
    apy INTEGER NOT NULL,
    collateral_amount BIGINT DEFAULT 0,
    
    status VARCHAR(50) DEFAULT 'pending',
    credit_score_at_issuance INTEGER NOT NULL,
    
    start_time TIMESTAMP WITH TIME ZONE,
    due_time TIMESTAMP WITH TIME ZONE,
    repaid_at TIMESTAMP WITH TIME ZONE,
    liquidated_at TIMESTAMP WITH TIME ZONE,
    
    total_repaid BIGINT DEFAULT 0,
    origination_fee BIGINT DEFAULT 0,
    
    tx_hash_issued VARCHAR(66),
    tx_hash_repaid VARCHAR(66),
    block_number_issued BIGINT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_loans_borrower_address ON loans(borrower_address);
CREATE INDEX IF NOT EXISTS ix_loans_borrower_status ON loans(borrower_address, status);

-- ─────────────────────────────────────────────────────────
-- 5. REPAYMENTS TABLE
-- ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS repayments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    loan_id UUID NOT NULL REFERENCES loans(id) ON DELETE CASCADE,
    amount BIGINT NOT NULL,
    on_time BOOLEAN DEFAULT TRUE,
    tx_hash VARCHAR(66),
    block_number BIGINT,
    paid_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ─────────────────────────────────────────────────────────
-- 6. ATTESTATIONS TABLE
-- ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS attestations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    on_chain_id BIGINT UNIQUE,
    attester_address VARCHAR(42) NOT NULL REFERENCES users(wallet_address) ON DELETE CASCADE,
    subject_address VARCHAR(42) NOT NULL REFERENCES users(wallet_address) ON DELETE CASCADE,
    weight INTEGER DEFAULT 0,
    staked_amount BIGINT DEFAULT 0,
    metadata_uri VARCHAR(512),
    active BOOLEAN DEFAULT TRUE,
    revoked BOOLEAN DEFAULT FALSE,
    tx_hash VARCHAR(66),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    revoked_at TIMESTAMP WITH TIME ZONE,
    CONSTRAINT uq_attestation_pair UNIQUE (attester_address, subject_address)
);

CREATE INDEX IF NOT EXISTS ix_attestations_subject ON attestations(subject_address, active);

-- ─────────────────────────────────────────────────────────
-- 7. GOVERNANCE PROPOSALS TABLE
-- ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS governance_proposals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    on_chain_id VARCHAR(78) UNIQUE NOT NULL,
    proposer VARCHAR(42) NOT NULL,
    title VARCHAR(256) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(50) DEFAULT 'active',
    votes_for BIGINT DEFAULT 0,
    votes_against BIGINT DEFAULT 0,
    votes_abstain BIGINT DEFAULT 0,
    quorum BIGINT,
    start_block BIGINT,
    end_block BIGINT,
    executed BOOLEAN DEFAULT FALSE,
    tx_hash VARCHAR(66),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_governance_proposals_proposer ON governance_proposals(proposer);

-- ─────────────────────────────────────────────────────────
-- 8. SEED DATA (idempotent — safe to re-run)
-- ─────────────────────────────────────────────────────────
INSERT INTO governance_proposals
    (id, on_chain_id, proposer, title, description, status,
     votes_for, votes_against, votes_abstain, quorum, executed, created_at, updated_at)
VALUES
(
    uuid_generate_v4(),
    '0',
    '0x0000000000000000000000000000000000000001',
    'CRP-012: Adjust Dynamic Lending Pool APY Multipliers',
    'Proposal to recalibrate the risk-adjusted APY multiplier tiers based on Q1 default rate data. Moves Tier A threshold from 720 to 740 and reduces base APY spread by 0.5%.',
    'active',
    1200000, 240000, 50000,
    2000000, FALSE,
    NOW() - INTERVAL '3 days',
    NOW() - INTERVAL '3 days'
),
(
    uuid_generate_v4(),
    '1',
    '0x0000000000000000000000000000000000000002',
    'CRP-011: Add Base Sepolia as Supported Indexer Chain',
    'Expand the CreditRoot X indexer to track on-chain events on Base Sepolia testnet, enabling early access for Base ecosystem participants.',
    'passed',
    2400000, 89000, 30000,
    2000000, TRUE,
    NOW() - INTERVAL '14 days',
    NOW() - INTERVAL '7 days'
)
ON CONFLICT (on_chain_id) DO NOTHING;
