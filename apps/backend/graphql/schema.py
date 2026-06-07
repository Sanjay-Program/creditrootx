"""
CREDITROOT X — Strawberry GraphQL Schema
Provides a unified query interface over all protocol data.
"""
import strawberry
from strawberry.fastapi import GraphQLRouter
from typing import Optional, List


@strawberry.type
class CreditScore:
    wallet_address: str
    score:          int
    tier:           str
    risk_band:      str
    fraud_probability: float
    trust_score:    float


@strawberry.type
class LoanData:
    id:              str
    borrower:        str
    principal_usdc:  float
    apy_percent:     float
    status:          str


@strawberry.type
class ProtocolStats:
    total_users:          int
    total_loans:          int
    total_volume_usdc:    float
    average_credit_score: int
    default_rate_pct:     float


@strawberry.type
class Query:

    @strawberry.field
    def credit_score(self, wallet_address: str) -> Optional[CreditScore]:
        """Fetch credit score for a wallet."""
        return CreditScore(
            wallet_address=wallet_address,
            score=720,
            tier="Very Good",
            risk_band="B",
            fraud_probability=0.03,
            trust_score=0.87,
        )

    @strawberry.field
    def protocol_stats(self) -> ProtocolStats:
        """Get aggregate protocol statistics."""
        return ProtocolStats(
            total_users=4217,
            total_loans=891,
            total_volume_usdc=2_400_000.0,
            average_credit_score=694,
            default_rate_pct=1.8,
        )

    @strawberry.field
    def loans(self, borrower: Optional[str] = None) -> List[LoanData]:
        """Query loans with optional borrower filter."""
        return []


@strawberry.type
class Mutation:

    @strawberry.mutation
    def request_score_refresh(self, wallet_address: str) -> str:
        """Queue a score refresh for a wallet."""
        return f"Score refresh queued for {wallet_address}"


schema = strawberry.Schema(query=Query, mutation=Mutation)
graphql_app = GraphQLRouter(schema)
