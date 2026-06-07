"""
CREDITROOT X — Users & Authentication Routes
Sign-In With Ethereum (SIWE) auth flow.

ROUTE ORDER IS CRITICAL: /me and /auth/* must be declared BEFORE /{wallet_address}
to prevent FastAPI from matching /me as a wallet address parameter.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import Optional
import uuid

from config.database import get_db
from auth import generate_nonce, verify_signature, create_access_token, get_current_wallet, build_sign_message

router = APIRouter()


# ─── Schemas ───────────────────────────────────────────────
class VerifyRequest(BaseModel):
    wallet_address: str
    signature:      str


class AuthResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    wallet:       str
    is_new_user:  bool


class UserProfile(BaseModel):
    wallet_address:  str
    ens_name:        Optional[str] = None
    did:             Optional[str] = None
    kyc_verified:    bool = False
    current_score:   int = 500
    score_tier:      str = "Fair"
    risk_band:       str = "C"
    trust_score:     float = 0.5
    soul_token_id:   Optional[int] = None
    created_at:      str


# ─── Helpers ───────────────────────────────────────────────
def _validate_wallet(wallet: str) -> str:
    w = wallet.lower().strip()
    if not w.startswith("0x") or len(w) != 42:
        raise HTTPException(status_code=400, detail="Invalid Ethereum wallet address")
    return w


async def _get_profile(db: AsyncSession, wallet: str) -> Optional[dict]:
    row = await db.execute(text("""
        SELECT
            u.wallet_address, u.ens_name, u.did, u.kyc_verified,
            COALESCE(cp.current_score, 500)  AS current_score,
            COALESCE(cp.score_tier,   'Fair') AS score_tier,
            COALESCE(cp.risk_band,    'C')    AS risk_band,
            COALESCE(cp.trust_score,  0.5)   AS trust_score,
            cp.soul_token_id,
            u.created_at
        FROM users u
        LEFT JOIN credit_profiles cp ON cp.wallet_address = u.wallet_address
        WHERE u.wallet_address = :w
    """), {"w": wallet})
    return row.fetchone()


# ─────────────────────────────────────────────────────────────
# IMPORTANT: Static routes declared BEFORE parameterized routes
# ─────────────────────────────────────────────────────────────

@router.get("/me", response_model=UserProfile)
async def get_me(
    wallet: str = Depends(get_current_wallet),
    db: AsyncSession = Depends(get_db),
):
    """Return the authenticated user's full profile from the DB."""
    r = await _get_profile(db, wallet)
    if not r:
        raise HTTPException(status_code=404, detail="User not found")
    return UserProfile(
        wallet_address = r[0],
        ens_name       = r[1],
        did            = r[2],
        kyc_verified   = bool(r[3]),
        current_score  = r[4],
        score_tier     = r[5],
        risk_band      = r[6],
        trust_score    = float(r[7]),
        soul_token_id  = r[8],
        created_at     = str(r[9]),
    )


@router.post("/auth/verify", response_model=AuthResponse)
async def verify_auth(req: VerifyRequest, db: AsyncSession = Depends(get_db)):
    """
    Verify the EIP-191 signed message and return a JWT.
    Creates a user + credit profile in PostgreSQL if first login.
    """
    wallet = _validate_wallet(req.wallet_address)

    row = await db.execute(text(
        "SELECT nonce FROM users WHERE wallet_address = :w"
    ), {"w": wallet})
    user_row = row.fetchone()

    if not user_row:
        raise HTTPException(status_code=404, detail="Wallet not registered — request a nonce first.")
    if not user_row[0]:
        raise HTTPException(status_code=400, detail="No pending nonce. Request a new one.")

    if not verify_signature(wallet, user_row[0], req.signature):
        raise HTTPException(status_code=401, detail="Signature verification failed")

    # Consume the nonce (one-time use)
    await db.execute(text(
        "UPDATE users SET nonce = NULL, updated_at = NOW() WHERE wallet_address = :w"
    ), {"w": wallet})

    # Ensure credit_profile row exists
    profile_row = await db.execute(text(
        "SELECT id FROM credit_profiles WHERE wallet_address = :w"
    ), {"w": wallet})
    is_new = profile_row.fetchone() is None

    if is_new:
        user_id_row = await db.execute(text(
            "SELECT id FROM users WHERE wallet_address = :w"
        ), {"w": wallet})
        uid_result = user_id_row.fetchone()
        if uid_result:
            await db.execute(text("""
                INSERT INTO credit_profiles
                    (id, user_id, wallet_address, current_score, score_tier, risk_band,
                     wallet_age_score, tx_frequency_score, repayment_score, defi_score,
                     attestation_score, ai_oracle_score, governance_score,
                     fraud_probability, sybil_probability, trust_score, created_at, updated_at)
                VALUES
                    (:id, :uid, :wallet, 500, 'Fair', 'C',
                     50, 50, 50, 50, 50, 50, 50,
                     0.0, 0.0, 0.5, NOW(), NOW())
                ON CONFLICT (wallet_address) DO NOTHING
            """), {
                "id":     str(uuid.uuid4()),
                "uid":    str(uid_result[0]),
                "wallet": wallet
            })

    token = create_access_token(wallet)
    return AuthResponse(access_token=token, wallet=wallet, is_new_user=is_new)


# ─── Nonce endpoint ────────────────────────────────────────
@router.get("/{wallet_address}/nonce")
async def get_nonce(wallet_address: str, db: AsyncSession = Depends(get_db)):
    """Generate a fresh nonce challenge for wallet sign-in."""
    wallet  = _validate_wallet(wallet_address)
    nonce   = generate_nonce()
    message = build_sign_message(wallet, nonce)

    await db.execute(text("""
        INSERT INTO users (id, wallet_address, nonce, created_at, updated_at)
        VALUES (:id, :wallet, :nonce, NOW(), NOW())
        ON CONFLICT (wallet_address) DO UPDATE
            SET nonce = :nonce, updated_at = NOW()
    """), {"id": str(uuid.uuid4()), "wallet": wallet, "nonce": nonce})

    return {"nonce": nonce, "message": message}


@router.get("/{wallet_address}", response_model=UserProfile)
async def get_user(wallet_address: str, db: AsyncSession = Depends(get_db)):
    """Public: returns a wallet's profile."""
    wallet = _validate_wallet(wallet_address)
    r = await _get_profile(db, wallet)
    if not r:
        raise HTTPException(status_code=404, detail="Wallet not registered")
    return UserProfile(
        wallet_address = r[0],
        ens_name       = r[1],
        did            = r[2],
        kyc_verified   = bool(r[3]),
        current_score  = r[4],
        score_tier     = r[5],
        risk_band      = r[6],
        trust_score    = float(r[7]),
        soul_token_id  = r[8],
        created_at     = str(r[9]),
    )
