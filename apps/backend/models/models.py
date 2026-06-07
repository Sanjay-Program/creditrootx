"""
CREDITROOT X — SQLAlchemy ORM Models
"""
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime,
    BigInteger, ForeignKey, Text, Enum as SAEnum, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship, DeclarativeBase
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import enum


class Base(DeclarativeBase):
    pass


# =========================================================
# ENUMS
# =========================================================
class LoanStatus(str, enum.Enum):
    PENDING    = "pending"
    ACTIVE     = "active"
    REPAID     = "repaid"
    DEFAULTED  = "defaulted"
    LIQUIDATED = "liquidated"


class ScoreTier(str, enum.Enum):
    POOR       = "Poor"
    FAIR       = "Fair"
    GOOD       = "Good"
    VERY_GOOD  = "Very Good"
    EXCEPTIONAL= "Exceptional"


class RiskBand(str, enum.Enum):
    F = "F"
    D = "D"
    C = "C"
    B = "B"
    A = "A"


# =========================================================
# USER / WALLET IDENTITY
# =========================================================
class User(Base):
    __tablename__ = "users"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    wallet_address  = Column(String(42), unique=True, nullable=False, index=True)
    ens_name        = Column(String(255), nullable=True)
    did             = Column(String(512), nullable=True)
    created_at      = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    kyc_verified    = Column(Boolean, default=False)
    nonce           = Column(String(64), nullable=True)  # for wallet signature auth

    # Relationships
    credit_profile  = relationship("CreditProfile", back_populates="user", uselist=False)
    loans           = relationship("Loan", back_populates="borrower")
    attestations_given    = relationship("Attestation", foreign_keys="Attestation.attester_address", back_populates="attester")
    attestations_received = relationship("Attestation", foreign_keys="Attestation.subject_address", back_populates="subject")

    def __repr__(self):
        return f"<User {self.wallet_address[:10]}...>"


# =========================================================
# CREDIT PROFILE
# =========================================================
class CreditProfile(Base):
    __tablename__ = "credit_profiles"

    id                  = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id             = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    wallet_address      = Column(String(42), unique=True, nullable=False, index=True)

    # On-chain score
    current_score       = Column(Integer, default=500)
    score_tier          = Column(SAEnum(ScoreTier), default=ScoreTier.FAIR)
    risk_band           = Column(SAEnum(RiskBand), default=RiskBand.C)

    # Score components
    wallet_age_score    = Column(Integer, default=50)
    tx_frequency_score  = Column(Integer, default=50)
    repayment_score     = Column(Integer, default=50)
    defi_score          = Column(Integer, default=50)
    attestation_score   = Column(Integer, default=50)
    ai_oracle_score     = Column(Integer, default=50)
    governance_score    = Column(Integer, default=50)

    # AI metadata
    fraud_probability   = Column(Float, default=0.0)
    sybil_probability   = Column(Float, default=0.0)
    trust_score         = Column(Float, default=0.5)

    # On-chain NFT
    soul_token_id       = Column(BigInteger, nullable=True)
    soul_token_uri      = Column(String(512), nullable=True)

    # Timestamps
    last_scored_at      = Column(DateTime, nullable=True)
    created_at          = Column(DateTime, default=datetime.utcnow)
    updated_at          = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user                = relationship("User", back_populates="credit_profile")
    score_history       = relationship("ScoreHistory", back_populates="profile")

    def __repr__(self):
        return f"<CreditProfile {self.wallet_address[:10]}... score={self.current_score}>"


# =========================================================
# SCORE HISTORY
# =========================================================
class ScoreHistory(Base):
    __tablename__ = "score_history"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id      = Column(UUID(as_uuid=True), ForeignKey("credit_profiles.id"), nullable=False)
    wallet_address  = Column(String(42), nullable=False, index=True)
    score           = Column(Integer, nullable=False)
    score_delta     = Column(Integer, default=0)
    trigger         = Column(String(100))  # "oracle_update", "repayment", "attestation"
    tx_hash         = Column(String(66), nullable=True)
    block_number    = Column(BigInteger, nullable=True)
    recorded_at     = Column(DateTime, default=datetime.utcnow)

    # Explainability
    shap_values     = Column(JSONB, nullable=True)
    positive_signals = Column(JSONB, nullable=True)
    negative_signals = Column(JSONB, nullable=True)

    profile         = relationship("CreditProfile", back_populates="score_history")

    __table_args__ = (
        Index("ix_score_history_wallet_time", "wallet_address", "recorded_at"),
    )


# =========================================================
# LOANS
# =========================================================
class Loan(Base):
    __tablename__ = "loans"

    id                      = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    on_chain_loan_id        = Column(BigInteger, nullable=True, unique=True)
    borrower_id             = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    borrower_address        = Column(String(42), nullable=False, index=True)

    principal               = Column(BigInteger, nullable=False)  # in wei/smallest unit
    asset_address           = Column(String(42), nullable=False)
    asset_symbol            = Column(String(10), default="USDC")
    apy                     = Column(Integer, nullable=False)        # basis points
    collateral_amount       = Column(BigInteger, default=0)          # ETH wei

    status                  = Column(SAEnum(LoanStatus), default=LoanStatus.PENDING)
    credit_score_at_issuance= Column(Integer, nullable=False)

    start_time              = Column(DateTime, nullable=True)
    due_time                = Column(DateTime, nullable=True)
    repaid_at               = Column(DateTime, nullable=True)
    liquidated_at           = Column(DateTime, nullable=True)

    total_repaid            = Column(BigInteger, default=0)
    origination_fee         = Column(BigInteger, default=0)

    tx_hash_issued          = Column(String(66), nullable=True)
    tx_hash_repaid          = Column(String(66), nullable=True)
    block_number_issued     = Column(BigInteger, nullable=True)

    created_at              = Column(DateTime, default=datetime.utcnow)
    updated_at              = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    borrower                = relationship("User", back_populates="loans")
    repayments              = relationship("Repayment", back_populates="loan")

    __table_args__ = (
        Index("ix_loans_borrower_status", "borrower_address", "status"),
    )


# =========================================================
# REPAYMENTS
# =========================================================
class Repayment(Base):
    __tablename__ = "repayments"

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_id     = Column(UUID(as_uuid=True), ForeignKey("loans.id"), nullable=False)
    amount      = Column(BigInteger, nullable=False)
    on_time     = Column(Boolean, default=True)
    tx_hash     = Column(String(66), nullable=True)
    block_number= Column(BigInteger, nullable=True)
    paid_at     = Column(DateTime, default=datetime.utcnow)

    loan        = relationship("Loan", back_populates="repayments")


# =========================================================
# ATTESTATIONS
# =========================================================
class Attestation(Base):
    __tablename__ = "attestations"

    id                  = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    on_chain_id         = Column(BigInteger, nullable=True, unique=True)
    attester_address    = Column(String(42), ForeignKey("users.wallet_address"), nullable=False)
    subject_address     = Column(String(42), ForeignKey("users.wallet_address"), nullable=False)
    weight              = Column(Integer, default=0)
    staked_amount       = Column(BigInteger, default=0)
    metadata_uri        = Column(String(512), nullable=True)
    active              = Column(Boolean, default=True)
    revoked             = Column(Boolean, default=False)
    tx_hash             = Column(String(66), nullable=True)
    created_at          = Column(DateTime, default=datetime.utcnow)
    revoked_at          = Column(DateTime, nullable=True)

    attester            = relationship("User", foreign_keys=[attester_address], back_populates="attestations_given")
    subject             = relationship("User", foreign_keys=[subject_address], back_populates="attestations_received")

    __table_args__ = (
        UniqueConstraint("attester_address", "subject_address", name="uq_attestation_pair"),
        Index("ix_attestations_subject", "subject_address", "active"),
    )


# =========================================================
# GOVERNANCE PROPOSALS
# =========================================================
class GovernanceProposal(Base):
    __tablename__ = "governance_proposals"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    on_chain_id     = Column(String(78), unique=True, nullable=False)  # uint256 as string
    proposer        = Column(String(42), nullable=False, index=True)
    title           = Column(String(256), nullable=False)
    description     = Column(Text, nullable=False)
    status          = Column(String(50), default="active")
    votes_for       = Column(BigInteger, default=0)
    votes_against   = Column(BigInteger, default=0)
    votes_abstain   = Column(BigInteger, default=0)
    quorum          = Column(BigInteger, nullable=True)
    start_block     = Column(BigInteger, nullable=True)
    end_block       = Column(BigInteger, nullable=True)
    executed        = Column(Boolean, default=False)
    tx_hash         = Column(String(66), nullable=True)
    created_at      = Column(DateTime, default=datetime.utcnow)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
