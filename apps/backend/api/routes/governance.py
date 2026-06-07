"""
CREDITROOT X — Governance Routes
Reads from governance_proposals table with real DB queries.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from pydantic import BaseModel
from typing import Optional, List
from config.database import get_db

router = APIRouter()


class ProposalResponse(BaseModel):
    id:            str
    on_chain_id:   Optional[str] = None
    title:         str
    description:   Optional[str] = None
    status:        str
    votes_for:     int
    votes_against: int
    votes_abstain: int
    proposer:      Optional[str] = None
    created_at:    Optional[str] = None


@router.get("/proposals", response_model=List[ProposalResponse])
async def get_proposals(db: AsyncSession = Depends(get_db)):
    """Return all governance proposals ordered by most recent."""
    rows = await db.execute(text("""
        SELECT id::text, on_chain_id, title, description, status,
               votes_for, votes_against, votes_abstain, proposer,
               created_at
        FROM governance_proposals
        ORDER BY created_at DESC
        LIMIT 50
    """))
    results = rows.fetchall()
    return [
        ProposalResponse(
            id            = r[0],
            on_chain_id   = r[1],
            title         = r[2],
            description   = r[3],
            status        = r[4],
            votes_for     = r[5] or 0,
            votes_against = r[6] or 0,
            votes_abstain = r[7] or 0,
            proposer      = r[8],
            created_at    = str(r[9]) if r[9] else None,
        )
        for r in results
    ]


@router.get("/treasury")
async def treasury():
    return {"usdc_balance": 320_000, "cxg_staked": 12_500_000}
