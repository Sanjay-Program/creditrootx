"""
Stub modules so main.py imports work.
Each route module will be filled out in production.
"""
from fastapi import APIRouter

# Attestations
router = APIRouter()

@router.get("/")
async def root(): return []
