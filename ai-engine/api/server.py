"""
CREDITROOT X — AI Engine FastAPI Server
Exposes scoring, fraud detection, and SHAP endpoints.
"""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
import uvicorn
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from models.credit_scorer import (
    CreditScoringPipeline, WalletFeatures, ScoringResult, FEATURE_NAMES
)

app = FastAPI(
    title="CREDITROOT X — AI Engine",
    description="AI credit scoring, fraud detection, and SHAP explainability API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global pipeline instance
pipeline: Optional[CreditScoringPipeline] = None


@app.on_event("startup")
async def startup():
    global pipeline
    print("🧠 Loading AI scoring pipeline...")
    pipeline = CreditScoringPipeline()
    print("✅ AI Engine ready")


# =========================================================
# SCHEMAS
# =========================================================
class ScoreRequest(BaseModel):
    wallet_address: str
    features: Dict[str, float] = Field(
        default_factory=dict,
        description=f"Wallet feature vector. Recognized features: {FEATURE_NAMES[:5]}... (40+ total)"
    )


class ScoreResponse(BaseModel):
    wallet_address:     str
    component_score:    float
    credit_score:       int
    fraud_probability:  float
    sybil_probability:  float
    trust_score:        float
    risk_tier:          str
    positive_signals:   List[Dict]
    negative_signals:   List[Dict]
    shap_values:        Dict[str, float]
    confidence:         float
    explanation:        str


class BatchScoreRequest(BaseModel):
    wallets: List[ScoreRequest] = Field(max_length=100)


# =========================================================
# ENDPOINTS
# =========================================================

@app.get("/health")
async def health():
    return {"status": "healthy", "model_loaded": pipeline is not None, "version": "1.0.0"}


@app.post("/score", response_model=ScoreResponse)
async def score_wallet(request: ScoreRequest):
    """Score a single wallet address."""
    if pipeline is None:
        raise HTTPException(status_code=503, detail="AI engine not initialized")

    features = WalletFeatures(
        wallet_address=request.wallet_address,
        features=request.features,
    )
    result = pipeline.score_wallet(features)

    return ScoreResponse(
        wallet_address=    result.wallet_address,
        component_score=   result.component_score,
        credit_score=      result.credit_score,
        fraud_probability= result.fraud_probability,
        sybil_probability= result.sybil_probability,
        trust_score=       result.trust_score,
        risk_tier=         result.risk_tier,
        positive_signals=  result.positive_signals,
        negative_signals=  result.negative_signals,
        shap_values=       result.shap_values,
        confidence=        result.confidence,
        explanation=       result.explanation,
    )


@app.post("/score/batch", response_model=List[ScoreResponse])
async def batch_score(request: BatchScoreRequest):
    """Score multiple wallets in a single request (max 100)."""
    if pipeline is None:
        raise HTTPException(status_code=503, detail="AI engine not initialized")

    results = []
    for wallet_req in request.wallets:
        features = WalletFeatures(
            wallet_address=wallet_req.wallet_address,
            features=wallet_req.features,
        )
        result = pipeline.score_wallet(features)
        results.append(ScoreResponse(
            wallet_address=    result.wallet_address,
            component_score=   result.component_score,
            credit_score=      result.credit_score,
            fraud_probability= result.fraud_probability,
            sybil_probability= result.sybil_probability,
            trust_score=       result.trust_score,
            risk_tier=         result.risk_tier,
            positive_signals=  result.positive_signals,
            negative_signals=  result.negative_signals,
            shap_values=       result.shap_values,
            confidence=        result.confidence,
            explanation=       result.explanation,
        ))
    return results


@app.post("/fraud/detect")
async def detect_fraud(request: ScoreRequest):
    """Dedicated fraud detection endpoint."""
    if pipeline is None:
        raise HTTPException(status_code=503, detail="AI engine not initialized")

    features = WalletFeatures(
        wallet_address=request.wallet_address,
        features=request.features,
    )
    fraud_prob  = pipeline.fraud_detector.predict_fraud(features)
    sybil_prob  = pipeline.fraud_detector.predict_sybil(features)

    flags = []
    if request.features.get("mixer_interaction_flag", 0) > 0:
        flags.append("mixer_interaction")
    if request.features.get("tx_burst_score", 0) > 0.7:
        flags.append("tx_burst_anomaly")
    if request.features.get("wallet_age_days", 365) < 7:
        flags.append("new_wallet")

    return {
        "wallet_address":    request.wallet_address,
        "fraud_probability": round(fraud_prob, 4),
        "sybil_probability": round(sybil_prob, 4),
        "risk_level":        "High" if fraud_prob > 0.5 else "Low",
        "flags":             flags,
        "blocked":           fraud_prob > 0.8,
    }


@app.get("/features")
async def list_features():
    """List all recognized feature names with descriptions."""
    return {
        "total_features": len(FEATURE_NAMES),
        "feature_names":  FEATURE_NAMES,
        "feature_groups": {
            "wallet_behavior":  FEATURE_NAMES[:6],
            "value_metrics":    FEATURE_NAMES[6:11],
            "defi_behavior":    FEATURE_NAMES[11:18],
            "repayment":        FEATURE_NAMES[18:23],
            "social_reputation":FEATURE_NAMES[23:27],
            "governance":       FEATURE_NAMES[27:30],
            "risk_signals":     FEATURE_NAMES[30:35],
            "behavioral":       FEATURE_NAMES[35:],
        }
    }


if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8001, reload=True)
