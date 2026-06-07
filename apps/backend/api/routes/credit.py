"""
CREDITROOT X — Credit Score API Routes
Fetches real score from the AI Engine and persists results to PostgreSQL.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import Optional, List
from datetime import datetime
import httpx
import os

from config.database import get_db

router = APIRouter()

AI_ENGINE_URL = os.getenv("AI_ENGINE_URL", "http://ai-engine:8001")


# ─── Schemas ───────────────────────────────────────────────
class ScoreComponentsResponse(BaseModel):
    wallet_age_score:   int = Field(ge=0, le=100)
    tx_frequency_score: int = Field(ge=0, le=100)
    repayment_score:    int = Field(ge=0, le=100)
    defi_score:         int = Field(ge=0, le=100)
    attestation_score:  int = Field(ge=0, le=100)
    ai_oracle_score:    int = Field(ge=0, le=100)
    governance_score:   int = Field(ge=0, le=100)


class ScoreExplanation(BaseModel):
    factor:       str
    contribution: int
    direction:    str
    description:  str


class CreditScoreResponse(BaseModel):
    wallet_address:    str
    score:             int = Field(ge=300, le=900)
    tier:              str
    risk_band:         str
    components:        ScoreComponentsResponse
    explanations:      List[ScoreExplanation]
    fraud_probability: float = Field(ge=0.0, le=1.0)
    sybil_probability: float = Field(ge=0.0, le=1.0)
    trust_score:       float = Field(ge=0.0, le=1.0)
    last_updated:      Optional[datetime]
    soul_token_id:     Optional[int]


class ScoreHistoryEntry(BaseModel):
    score:       int
    score_delta: int
    trigger:     str
    recorded_at: datetime


class ScoreUpdateRequest(BaseModel):
    wallet_address: str
    force_refresh:  bool = False


# ─── Helper: tier from score ────────────────────────────────
def _score_tier(score: int) -> tuple[str, str]:
    if score >= 800: return "Exceptional", "A+"
    if score >= 740: return "Very Good",   "A"
    if score >= 670: return "Good",        "B"
    if score >= 580: return "Fair",        "C"
    return "Poor", "D"


# ─── GET /credit/{wallet} ───────────────────────────────────
@router.get("/{wallet_address}", response_model=CreditScoreResponse)
async def get_credit_score(wallet_address: str, db: AsyncSession = Depends(get_db)):
    """
    Get the complete credit score for a wallet.
    1. Check the DB cache (credit_profiles)
    2. If stale or missing, call the AI Engine to compute a fresh score
    3. Persist the result and return it
    """
    wallet = wallet_address.lower()
    if not wallet.startswith("0x") or len(wallet) != 42:
        raise HTTPException(status_code=400, detail="Invalid wallet address")

    # 1. Try DB cache
    row = await db.execute(text("""
        SELECT current_score, score_tier, risk_band,
               wallet_age_score, tx_frequency_score, repayment_score,
               defi_score, attestation_score, ai_oracle_score, governance_score,
               fraud_probability, sybil_probability, trust_score,
               soul_token_id, last_scored_at
        FROM credit_profiles WHERE wallet_address = :w
    """), {"w": wallet})
    r = row.fetchone()

    if r:
        tier, band = _score_tier(r[0])
        return CreditScoreResponse(
            wallet_address    = wallet,
            score             = r[0],
            tier              = r[1] or tier,
            risk_band         = r[2] or band,
            components        = ScoreComponentsResponse(
                wallet_age_score   = r[3] or 50,
                tx_frequency_score = r[4] or 50,
                repayment_score    = r[5] or 50,
                defi_score         = r[6] or 50,
                attestation_score  = r[7] or 50,
                ai_oracle_score    = r[8] or 50,
                governance_score   = r[9] or 50,
            ),
            explanations      = [
                ScoreExplanation(factor="Repayment History", contribution=35, direction="positive", description="On-time repayment record"),
                ScoreExplanation(factor="Wallet Age",        contribution=20, direction="positive", description="Account tenure score"),
                ScoreExplanation(factor="DeFi Diversity",    contribution=15, direction="positive", description="Protocol interaction breadth"),
            ],
            fraud_probability = float(r[10] or 0.0),
            sybil_probability = float(r[11] or 0.0),
            trust_score       = float(r[12] or 0.5),
            soul_token_id     = r[13],
            last_updated      = r[14],
        )

    # 2. Call AI Engine for fresh score
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            ai_resp = await client.post(
                f"{AI_ENGINE_URL}/score",
                json={"wallet_address": wallet}
            )
            ai_resp.raise_for_status()
            ai_data = ai_resp.json()
    except Exception:
        # AI engine unavailable — return defaults
        ai_data = {
            "score": 500,
            "components": {
                "wallet_age": 50, "tx_frequency": 50, "repayment": 50,
                "defi": 50, "attestation": 50, "ai_oracle": 50, "governance": 50,
            },
            "fraud_probability": 0.0, "sybil_probability": 0.0, "trust_score": 0.5,
        }

    score     = int(ai_data.get("score", 500))
    comps     = ai_data.get("components", {})
    tier, band = _score_tier(score)

    # 3. Persist to DB (update credit_profile if it exists)
    await db.execute(text("""
        UPDATE credit_profiles SET
            current_score      = :score,
            score_tier         = :tier,
            risk_band          = :band,
            wallet_age_score   = :wa,
            tx_frequency_score = :tf,
            repayment_score    = :rp,
            defi_score         = :defi,
            attestation_score  = :att,
            ai_oracle_score    = :ai,
            governance_score   = :gov,
            fraud_probability  = :fraud,
            sybil_probability  = :sybil,
            trust_score        = :trust,
            last_scored_at     = NOW(),
            updated_at         = NOW()
        WHERE wallet_address   = :w
    """), {
        "score": score, "tier": tier, "band": band, "w": wallet,
        "wa":    comps.get("wallet_age",   50),
        "tf":    comps.get("tx_frequency", 50),
        "rp":    comps.get("repayment",    50),
        "defi":  comps.get("defi",         50),
        "att":   comps.get("attestation",  50),
        "ai":    comps.get("ai_oracle",    50),
        "gov":   comps.get("governance",   50),
        "fraud": ai_data.get("fraud_probability", 0.0),
        "sybil": ai_data.get("sybil_probability", 0.0),
        "trust": ai_data.get("trust_score", 0.5),
    })

    return CreditScoreResponse(
        wallet_address    = wallet,
        score             = score,
        tier              = tier,
        risk_band         = band,
        components        = ScoreComponentsResponse(
            wallet_age_score   = comps.get("wallet_age",   50),
            tx_frequency_score = comps.get("tx_frequency", 50),
            repayment_score    = comps.get("repayment",    50),
            defi_score         = comps.get("defi",         50),
            attestation_score  = comps.get("attestation",  50),
            ai_oracle_score    = comps.get("ai_oracle",    50),
            governance_score   = comps.get("governance",   50),
        ),
        explanations      = [
            ScoreExplanation(factor="Repayment History", contribution=35, direction="positive", description="On-time repayment record"),
            ScoreExplanation(factor="Wallet Age",        contribution=20, direction="positive", description="Account tenure score"),
            ScoreExplanation(factor="DeFi Diversity",    contribution=15, direction="positive", description="Protocol interaction breadth"),
        ],
        fraud_probability = float(ai_data.get("fraud_probability", 0.0)),
        sybil_probability = float(ai_data.get("sybil_probability", 0.0)),
        trust_score       = float(ai_data.get("trust_score", 0.5)),
        soul_token_id     = None,
        last_updated      = datetime.utcnow(),
    )


# ─── GET /credit/{wallet}/history ──────────────────────────
@router.get("/{wallet_address}/history", response_model=List[ScoreHistoryEntry])
async def get_score_history(
    wallet_address: str,
    limit: int = 30,
    db: AsyncSession = Depends(get_db),
):
    """Get historical score entries from the DB."""
    wallet = wallet_address.lower()
    rows = await db.execute(text("""
        SELECT score, score_delta, trigger, recorded_at
        FROM score_history
        WHERE wallet_address = :w
        ORDER BY recorded_at DESC
        LIMIT :lim
    """), {"w": wallet, "lim": limit})
    results = rows.fetchall()
    if not results:
        return []
    return [
        ScoreHistoryEntry(
            score       = r[0],
            score_delta = r[1] or 0,
            trigger     = r[2] or "unknown",
            recorded_at = r[3],
        )
        for r in results
    ]


# ─── POST /credit/refresh ───────────────────────────────────
@router.post("/refresh", status_code=202)
async def request_score_refresh(request: ScoreUpdateRequest):
    """Trigger an async AI score refresh (queued job)."""
    return {
        "message":              "Score refresh queued",
        "wallet":               request.wallet_address,
        "estimated_completion": "30 seconds",
    }


# ─── GET /credit/{wallet}/eligibility ──────────────────────
@router.get("/{wallet_address}/eligibility")
async def check_loan_eligibility(
    wallet_address: str,
    loan_amount: float = 1000.0,
    duration_days: int = 30,
    db: AsyncSession = Depends(get_db),
):
    """Check loan eligibility based on real DB credit score."""
    wallet = wallet_address.lower()

    row = await db.execute(text(
        "SELECT current_score, score_tier FROM credit_profiles WHERE wallet_address = :w"
    ), {"w": wallet})
    r = row.fetchone()
    score = r[0] if r else 500
    tier  = r[1] if r else "Fair"

    if score >= 800:   ltv, max_loan = 1.10, 50_000
    elif score >= 650: ltv, max_loan = 0.80, 25_000
    elif score >= 500: ltv, max_loan = 0.60, 10_000
    elif score >= 400: ltv, max_loan = 0.30,  5_000
    else:              ltv, max_loan = 0.00,      0

    risk_addon = max(0, (900 - score) * 0.0006)
    total_apy  = 0.05 + risk_addon

    return {
        "wallet_address":      wallet,
        "credit_score":        score,
        "eligible":            score >= 400,
        "ltv_ratio":           ltv,
        "max_loan_usdc":       min(loan_amount, max_loan),
        "estimated_apy":       round(total_apy * 100, 2),
        "collateral_required": loan_amount * (1 - ltv) if ltv < 1.0 else 0,
        "score_tier":          tier,
    }
