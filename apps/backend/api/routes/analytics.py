"""
CREDITROOT X — Analytics Routes
Real DB queries for protocol overview and score distribution.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from config.database import get_db

router = APIRouter()


@router.get("/overview")
async def overview(db: AsyncSession = Depends(get_db)):
    """Protocol-wide statistics from the live DB."""
    row = await db.execute(text("""
        SELECT
            (SELECT COUNT(*) FROM users)                            AS total_users,
            (SELECT COUNT(*) FROM loans)                           AS total_loans,
            (SELECT COUNT(*) FROM loans WHERE status = 'active')   AS active_loans,
            (SELECT COALESCE(SUM(principal), 0) FROM loans)        AS total_volume_raw,
            (SELECT COALESCE(AVG(current_score), 500)
               FROM credit_profiles)                               AS avg_score
    """))
    r = row.fetchone()
    return {
        "total_users":        int(r[0] or 0),
        "total_loans":        int(r[1] or 0),
        "active_loans":       int(r[2] or 0),
        "total_volume_usdc":  round(float(r[3] or 0) / 1e6, 2),   # principal stored as USDC * 1e6
        "avg_credit_score":   round(float(r[4] or 500), 1),
    }


@router.get("/score-distribution")
async def score_distribution(db: AsyncSession = Depends(get_db)):
    """Histogram of credit scores in 100-point buckets."""
    rows = await db.execute(text("""
        SELECT
            CASE
                WHEN current_score < 400 THEN '300-399'
                WHEN current_score < 500 THEN '400-499'
                WHEN current_score < 600 THEN '500-599'
                WHEN current_score < 700 THEN '600-699'
                WHEN current_score < 800 THEN '700-799'
                ELSE '800-900'
            END AS bucket,
            COUNT(*) AS count
        FROM credit_profiles
        GROUP BY bucket
        ORDER BY bucket
    """))
    return {
        "buckets": [
            {"range": r[0], "count": int(r[1])}
            for r in rows.fetchall()
        ]
    }
