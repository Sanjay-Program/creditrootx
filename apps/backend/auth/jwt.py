"""
CREDITROOT X — JWT Authentication Helpers
Sign-In With Ethereum (SIWE) pattern:
  1. Frontend fetches a nonce for the wallet address
  2. User signs the nonce message with MetaMask
  3. Backend verifies the EIP-191 signature and issues a JWT
"""
import secrets
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from eth_account import Account
from eth_account.messages import encode_defunct

# ─── Config ────────────────────────────────────────────────
JWT_SECRET  = os.getenv("JWT_SECRET", "creditrootx-dev-secret-change-in-production")
JWT_ALGO    = "HS256"
JWT_EXPIRE  = int(os.getenv("JWT_EXPIRE_HOURS", "720"))   # 30 days

security = HTTPBearer(auto_error=False)


# ─── Nonce generation ──────────────────────────────────────
def generate_nonce() -> str:
    """Return a 32-byte hex nonce for the sign-in challenge."""
    return secrets.token_hex(32)


def build_sign_message(wallet: str, nonce: str) -> str:
    """Construct the human-readable EIP-191 message the user signs."""
    return (
        f"Welcome to CREDITROOT X!\n\n"
        f"Sign this message to verify wallet ownership.\n"
        f"This request will not trigger a blockchain transaction.\n\n"
        f"Wallet: {wallet}\n"
        f"Nonce: {nonce}"
    )


# ─── Signature verification ────────────────────────────────
def verify_signature(wallet: str, nonce: str, signature: str) -> bool:
    """
    Verify an EIP-191 personal_sign signature.
    Returns True if the signature was made by `wallet`.
    """
    try:
        message    = build_sign_message(wallet, nonce)
        msg_hash   = encode_defunct(text=message)
        recovered  = Account.recover_message(msg_hash, signature=signature)
        return recovered.lower() == wallet.lower()
    except Exception:
        return False


# ─── JWT helpers ───────────────────────────────────────────
def create_access_token(wallet: str) -> str:
    """Create a signed JWT for the given wallet address."""
    payload = {
        "sub":  wallet.lower(),
        "iat":  datetime.now(timezone.utc),
        "exp":  datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRE),
        "type": "access",
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def decode_access_token(token: str) -> Optional[str]:
    """Decode a JWT and return the wallet address, or None on failure."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
        return payload.get("sub")
    except JWTError:
        return None


# ─── FastAPI dependency ────────────────────────────────────
async def get_current_wallet(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> str:
    """
    FastAPI dependency — extract and validate the Bearer JWT.
    Raises 401 if missing or invalid.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    wallet = decode_access_token(credentials.credentials)
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return wallet
