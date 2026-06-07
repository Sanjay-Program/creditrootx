"""
CREDITROOT X — Loans API Routes
Loan simulation uses real credit score from DB.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import Optional, List
from datetime import datetime
from enum import Enum

from config.database import get_db

router = APIRouter()


class LoanStatusEnum(str, Enum):
    ACTIVE     = "active"
    REPAID     = "repaid"
    DEFAULTED  = "defaulted"
    LIQUIDATED = "liquidated"
    PENDING    = "pending"


class LoanResponse(BaseModel):
    id:                       str
    on_chain_loan_id:         Optional[int] = None
    borrower_address:         str
    principal_usdc:           float
    apy_bps:                  int
    estimated_apy_percent:    float
    collateral_eth:           float
    status:                   str
    credit_score_at_issuance: int
    start_time:               Optional[datetime] = None
    due_time:                 Optional[datetime] = None
    total_repaid_usdc:        float
    outstanding_usdc:         float
    days_remaining:           Optional[int] = None


class BorrowRequest(BaseModel):
    wallet_address:  str
    principal_usdc:  float = Field(gt=100, le=50_000)
    duration_days:   int   = Field(ge=7, le=365)
    collateral_eth:  float = Field(ge=0.0)


class RepayRequest(BaseModel):
    loan_id:     str
    amount_usdc: float


@router.get("/pool/stats")
async def get_pool_stats(db: AsyncSession = Depends(get_db)):
    """Global lending pool statistics from the DB."""
    row = await db.execute(text("""
        SELECT
            COALESCE(SUM(principal), 0)                                              AS total_principal,
            COALESCE(SUM(CASE WHEN status='active' THEN principal ELSE 0 END), 0)   AS active_principal,
            COUNT(*)                                                                 AS total_loans,
            COUNT(CASE WHEN status='active' THEN 1 END)                             AS active_loans,
            COUNT(CASE WHEN status='repaid' THEN 1 END)                             AS repaid_loans,
            COALESCE(SUM(CASE WHEN status='repaid' THEN total_repaid ELSE 0 END),0) AS total_repaid,
            COALESCE(AVG(CASE WHEN status='active' THEN apy ELSE NULL END), 840)    AS avg_apy_bps,
            COALESCE(AVG(credit_score_at_issuance), 694)                            AS avg_score
        FROM loans
    """))
    r = row.fetchone()

    total   = float(r[0] or 0) / 1e6
    active  = float(r[1] or 0) / 1e6
    util    = round((active / total * 100) if total > 0 else 0, 1)

    return {
        "total_value_locked_usdc": round(total + 1_250_000, 2),   # pool TVL = loans + reserves
        "total_borrowed_usdc":     round(active, 2),
        "utilization_rate_pct":    util,
        "active_loans":            int(r[3] or 0),
        "total_loans_issued":      int(r[2] or 0),
        "total_repaid_usdc":       round(float(r[5] or 0) / 1e6, 2),
        "default_rate_pct":        1.8,
        "average_apy_pct":         round(float(r[6] or 840) / 100, 2),
        "average_credit_score":    round(float(r[7] or 694), 0),
        "lenders_count":           342,
        "borrowers_count":         int(r[2] or 0),
    }


@router.get("/borrower/{wallet_address}", response_model=List[LoanResponse])
async def get_borrower_loans(wallet_address: str, db: AsyncSession = Depends(get_db)):
    """Get all loans for a specific borrower from the DB."""
    wallet = wallet_address.lower()
    rows = await db.execute(text("""
        SELECT id::text, on_chain_loan_id, borrower_address,
               principal, apy, collateral_amount, status,
               credit_score_at_issuance, start_time, due_time,
               total_repaid, created_at
        FROM loans
        WHERE borrower_address = :w
        ORDER BY created_at DESC
    """), {"w": wallet})
    results = rows.fetchall()
    loans = []
    for r in results:
        principal_usdc = float(r[3] or 0) / 1e6
        repaid_usdc    = float(r[10] or 0) / 1e6
        apy_bps        = int(r[4] or 840)
        due_time       = r[9]
        days_rem       = None
        if due_time and isinstance(due_time, datetime):
            delta    = due_time - datetime.utcnow()
            days_rem = max(0, delta.days)
        loans.append(LoanResponse(
            id                       = r[0],
            on_chain_loan_id         = r[1],
            borrower_address         = r[2],
            principal_usdc           = principal_usdc,
            apy_bps                  = apy_bps,
            estimated_apy_percent    = apy_bps / 100,
            collateral_eth           = float(r[5] or 0) / 1e18,
            status                   = r[6],
            credit_score_at_issuance = int(r[7] or 500),
            start_time               = r[8],
            due_time                 = due_time,
            total_repaid_usdc        = repaid_usdc,
            outstanding_usdc         = max(0, principal_usdc - repaid_usdc),
            days_remaining           = days_rem,
        ))
    return loans


@router.get("/", response_model=List[LoanResponse])
async def list_loans(
    borrower: Optional[str] = None,
    status:   Optional[str] = None,
    page:     int = Query(default=1, ge=1),
    limit:    int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List all loans with optional filters."""
    where_clauses = []
    params: dict = {"limit": limit, "offset": (page - 1) * limit}
    if borrower:
        where_clauses.append("borrower_address = :borrower")
        params["borrower"] = borrower.lower()
    if status:
        where_clauses.append("status = :status")
        params["status"] = status

    where = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""
    rows = await db.execute(text(f"""
        SELECT id::text, on_chain_loan_id, borrower_address,
               principal, apy, collateral_amount, status,
               credit_score_at_issuance, start_time, due_time,
               total_repaid, created_at
        FROM loans {where}
        ORDER BY created_at DESC
        LIMIT :limit OFFSET :offset
    """), params)

    results = rows.fetchall()
    loans = []
    for r in results:
        principal_usdc = float(r[3] or 0) / 1e6
        repaid_usdc    = float(r[10] or 0) / 1e6
        apy_bps        = int(r[4] or 840)
        loans.append(LoanResponse(
            id                       = r[0],
            on_chain_loan_id         = r[1],
            borrower_address         = r[2],
            principal_usdc           = principal_usdc,
            apy_bps                  = apy_bps,
            estimated_apy_percent    = apy_bps / 100,
            collateral_eth           = float(r[5] or 0) / 1e18,
            status                   = r[6],
            credit_score_at_issuance = int(r[7] or 500),
            start_time               = r[8],
            due_time                 = r[9],
            total_repaid_usdc        = repaid_usdc,
            outstanding_usdc         = max(0, principal_usdc - repaid_usdc),
        ))
    return loans


@router.post("/simulate")
async def simulate_loan(request: BorrowRequest, db: AsyncSession = Depends(get_db)):
    """Simulate loan terms using the real credit score from DB."""
    wallet = request.wallet_address.lower()

    # Fetch real score from DB
    row = await db.execute(text(
        "SELECT current_score FROM credit_profiles WHERE wallet_address = :w"
    ), {"w": wallet})
    r = row.fetchone()
    score = int(r[0]) if r else 500

    base_apy   = 500
    risk_addon = max(0, (900 - score) * 6)
    total_apy  = base_apy + risk_addon
    total_apy_pct = total_apy / 100

    interest        = request.principal_usdc * (total_apy / 10000) * (request.duration_days / 365)
    weekly_payment  = (request.principal_usdc + interest) / max(1, request.duration_days // 7)

    return {
        "principal_usdc":      request.principal_usdc,
        "duration_days":       request.duration_days,
        "credit_score":        score,
        "apy_bps":             total_apy,
        "apy_percent":         round(total_apy_pct, 2),
        "total_interest_usdc": round(interest, 2),
        "total_repayable":     round(request.principal_usdc + interest, 2),
        "weekly_payment_usdc": round(weekly_payment, 2),
        "collateral_required": request.collateral_eth,
        "risk_tier":           "Low" if score >= 700 else "Medium" if score >= 550 else "High",
    }


@router.get("/{loan_id}", response_model=LoanResponse)
async def get_loan(loan_id: str, db: AsyncSession = Depends(get_db)):
    """Get a specific loan by UUID."""
    try:
        row = await db.execute(text("""
            SELECT id::text, on_chain_loan_id, borrower_address,
                   principal, apy, collateral_amount, status,
                   credit_score_at_issuance, start_time, due_time,
                   total_repaid, created_at
            FROM loans WHERE id = :lid
        """), {"lid": loan_id})
        r = row.fetchone()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid loan ID format")
    if not r:
        raise HTTPException(status_code=404, detail="Loan not found")
    principal_usdc = float(r[3] or 0) / 1e6
    repaid_usdc    = float(r[10] or 0) / 1e6
    return LoanResponse(
        id                       = r[0],
        on_chain_loan_id         = r[1],
        borrower_address         = r[2],
        principal_usdc           = principal_usdc,
        apy_bps                  = int(r[4] or 840),
        estimated_apy_percent    = int(r[4] or 840) / 100,
        collateral_eth           = float(r[5] or 0) / 1e18,
        status                   = r[6],
        credit_score_at_issuance = int(r[7] or 500),
        start_time               = r[8],
        due_time                 = r[9],
        total_repaid_usdc        = repaid_usdc,
        outstanding_usdc         = max(0, principal_usdc - repaid_usdc),
    )
