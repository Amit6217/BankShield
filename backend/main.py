"""BankShield FastAPI Risk Scoring, Transaction Explorer & Analytics Backend."""

from __future__ import annotations

import json
import math
import pickle
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import asc, case, desc, func, or_, select, update

try:
    from backend.db import (
        ARTIFACTS_DIR,
        DEFAULT_SQLITE_PATH,
        ensure_schema,
        get_database_url,
        get_engine,
        load_transactions_dataframe,
        transactions_table,
    )
    from backend.ml_pipeline import (
        FEATURE_META,
        classify_pattern_tag,
        engineer_features,
        risk_tier_from_score,
    )
except ImportError:
    from db import (
        ARTIFACTS_DIR,
        DEFAULT_SQLITE_PATH,
        ensure_schema,
        get_database_url,
        get_engine,
        load_transactions_dataframe,
        transactions_table,
    )
    from ml_pipeline import (
        FEATURE_META,
        classify_pattern_tag,
        engineer_features,
        risk_tier_from_score,
    )

OVERVIEW_PATH = ARTIFACTS_DIR / "overview_summary.json"
INSIGHTS_PATH = ARTIFACTS_DIR / "model_insights.json"
MODEL_PATH = ARTIFACTS_DIR / "model_bundle.pkl"

app = FastAPI(title="BankShield Fraud Detection API", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_STATE: dict[str, Any] = {}


def load_artifacts() -> None:
    if not OVERVIEW_PATH.exists() or not INSIGHTS_PATH.exists() or not MODEL_PATH.exists():
        raise RuntimeError(
            "Model artifacts not found. Run `python backend/ml_pipeline.py` first."
        )
    with open(OVERVIEW_PATH, "r", encoding="utf-8") as f:
        _STATE["overview"] = json.load(f)
    with open(INSIGHTS_PATH, "r", encoding="utf-8") as f:
        _STATE["insights"] = json.load(f)
    with open(MODEL_PATH, "rb") as f:
        _STATE["bundle"] = pickle.load(f)

    engine = get_engine()
    ensure_schema(engine)
    # If connected to PostgreSQL and table is empty, hydrate from pre-built local store if present
    with engine.connect() as conn:
        count = conn.execute(select(func.count()).select_from(transactions_table)).scalar_one()
    if count == 0 and DEFAULT_SQLITE_PATH.exists() and "postgresql" in get_database_url():
        sq_conn = sqlite3.connect(DEFAULT_SQLITE_PATH)
        df_seed = pd.read_sql_query("SELECT * FROM transactions", sq_conn)
        sq_conn.close()
        if not df_seed.empty:
            load_transactions_dataframe(engine, df_seed, replace=False)

    _STATE["engine"] = engine


def _predict_calibrated(bundle: dict[str, Any], X: np.ndarray) -> np.ndarray:
    raw = bundle["model"].predict_proba(X)[:, 1]
    clipped = np.clip(raw, 1e-7, 1.0 - 1e-7)
    logits = np.log(clipped / (1.0 - clipped)) + bundle["prior_offset"]
    return 1.0 / (1.0 + np.exp(-logits))


def explain_transaction(row_dict: dict[str, Any]) -> tuple[float, list[dict[str, Any]], str]:
    """Compute calibrated probability + baseline-replacement local feature attributions."""
    bundle = _STATE["bundle"]
    df_one = pd.DataFrame(
        [
            {
                "step": row_dict["step"],
                "type": row_dict["type"],
                "amount": row_dict["amount"],
                "oldbalanceOrg": row_dict["oldbalanceOrg"],
                "newbalanceOrig": row_dict["newbalanceOrig"],
                "oldbalanceDest": row_dict["oldbalanceDest"],
                "newbalanceDest": row_dict["newbalanceDest"],
            }
        ]
    )
    x_vec = engineer_features(df_one)[0]
    baseline = bundle["baseline_vec"]

    batch = np.tile(x_vec, (len(x_vec) + 1, 1))
    for i in range(len(x_vec)):
        batch[i + 1, i] = baseline[i]

    probs = _predict_calibrated(bundle, batch)
    full_prob = float(probs[0])
    full_logit = math.log(max(min(full_prob, 0.999999), 1e-6) / (1.0 - max(min(full_prob, 0.999999), 1e-6)))

    contributions: list[dict[str, Any]] = []
    for i, meta in enumerate(FEATURE_META):
        masked_prob = float(probs[i + 1])
        masked_logit = math.log(max(min(masked_prob, 0.999999), 1e-6) / (1.0 - max(min(masked_prob, 0.999999), 1e-6)))
        delta_prob_pts = round((full_prob - masked_prob) * 100.0, 2)
        delta_logit = round(full_logit - masked_logit, 3)
        val = float(x_vec[i])
        display_val: str | float
        if meta["name"] in (
            "is_risky_type",
            "is_transfer",
            "is_cash_out",
            "is_exact_drain",
            "is_zero_orig_after",
            "is_zero_dest_before",
            "is_dest_unchanged",
        ):
            display_val = "Yes" if val >= 0.5 else "No"
        elif meta["name"] == "log_amount":
            display_val = f"${row_dict['amount']:,.2f}"
        elif meta["name"] == "hour_of_day":
            display_val = f"{int(val):02d}:00"
        elif meta["name"] == "amount_to_orig_ratio":
            display_val = f"{val * 100:.1f}%"
        else:
            display_val = f"${val:,.2f}"

        contrib_val = delta_prob_pts if abs(delta_prob_pts) >= 0.05 else round(delta_logit * 2.0, 2)
        contributions.append(
            {
                "feature": meta["name"],
                "label": meta["label"],
                "value": display_val,
                "contribution": contrib_val,
                "direction": "risk" if contrib_val >= 0 else "safe",
                "explanation": meta["description"],
            }
        )

    contributions.sort(key=lambda c: abs(c["contribution"]), reverse=True)

    top_risks = [c["label"] for c in contributions if c["contribution"] > 0.5][:3]
    top_safes = [c["label"] for c in contributions if c["contribution"] < -0.5][:2]
    score = round(full_prob * 100.0, 2)
    if score >= 85:
        summary = f"Critical fraud risk ({score:.1f}/100). Primary risk drivers: {', '.join(top_risks) or 'high-risk multi-feature alignment'}."
    elif score >= 60:
        summary = f"Elevated fraud risk ({score:.1f}/100) requiring step-up review. Driven by {', '.join(top_risks) or 'anomalous balance behavior'}."
    elif score >= 30:
        summary = f"Moderate anomaly score ({score:.1f}/100). Risk signals ({', '.join(top_risks) or 'channel/amount'}) partially offset by {', '.join(top_safes) or 'standard ledger updates'}."
    else:
        summary = f"Low risk profile ({score:.1f}/100). Transaction aligns with legitimate PaySim behavior" + (
            f" ({', '.join(top_safes)})." if top_safes else "."
        )

    return full_prob, contributions, summary


class TriageUpdate(BaseModel):
    triageStatus: str = Field(..., pattern="^(UNREVIEWED|ESCALATED|BLOCKED|APPROVED)$")


class RiskSimulationRequest(BaseModel):
    type: str = Field(..., pattern="^(TRANSFER|CASH_OUT|PAYMENT|CASH_IN|DEBIT)$")
    amount: float = Field(..., ge=0.0)
    oldbalanceOrg: float = Field(..., ge=0.0)
    newbalanceOrig: float = Field(..., ge=0.0)
    oldbalanceDest: float = Field(..., ge=0.0)
    newbalanceDest: float = Field(..., ge=0.0)
    step: int = Field(default=120, ge=1, le=744)
    bankId: int = Field(default=0, ge=0, le=5)


@app.on_event("startup")
def startup_event() -> None:
    load_artifacts()


@app.get("/api/health")
def health() -> dict[str, str]:
    db_kind = "postgresql" if "postgresql" in get_database_url() else "sqlite"
    return {"status": "ok", "service": "BankShield API", "database": db_kind}


@app.get("/api/overview")
def get_overview() -> dict[str, Any]:
    return _STATE["overview"]


@app.get("/api/model-insights")
def get_model_insights() -> dict[str, Any]:
    return _STATE["insights"]


@app.get("/api/transactions")
def list_transactions(
    search: str = Query(default="", max_length=64),
    tx_type: str = Query(default="ALL"),
    risk_tier: str = Query(default="ALL"),
    ground_truth: str = Query(default="ALL"),
    bank_id: str = Query(default="ALL"),
    triage_status: str = Query(default="ALL"),
    min_amount: float | None = Query(default=None),
    max_amount: float | None = Query(default=None),
    min_day: int | None = Query(default=None),
    max_day: int | None = Query(default=None),
    sort_by: str = Query(default="riskScore"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=5, le=100),
) -> dict[str, Any]:
    t = transactions_table
    conditions = []

    if search.strip():
        q = f"%{search.strip()}%"
        conditions.append(
            or_(
                t.c.tx_id.ilike(q),
                t.c.nameOrig.ilike(q),
                t.c.nameDest.ilike(q),
                t.c.patternTag.ilike(q),
            )
        )
    if tx_type != "ALL":
        conditions.append(t.c.type == tx_type)
    if risk_tier != "ALL":
        conditions.append(t.c.riskTier == risk_tier)
    if ground_truth == "FRAUD":
        conditions.append(t.c.isFraud == 1)
    elif ground_truth == "LEGIT":
        conditions.append(t.c.isFraud == 0)
    elif ground_truth == "FLAGGED":
        conditions.append(t.c.isFlaggedFraud == 1)
    elif ground_truth == "MISSED_LEGACY":
        conditions.append(t.c.isFraud == 1)
        conditions.append(t.c.isFlaggedFraud == 0)
    if bank_id != "ALL":
        conditions.append(t.c.bankId == int(bank_id))
    if triage_status != "ALL":
        conditions.append(t.c.triageStatus == triage_status)
    if min_amount is not None:
        conditions.append(t.c.amount >= min_amount)
    if max_amount is not None:
        conditions.append(t.c.amount <= max_amount)
    if min_day is not None:
        conditions.append(t.c.day >= min_day)
    if max_day is not None:
        conditions.append(t.c.day <= max_day)

    sort_map = {
        "riskScore": t.c.riskScore,
        "amount": t.c.amount,
        "step": t.c.step,
        "day": t.c.day,
        "oldbalanceOrg": t.c.oldbalanceOrg,
        "destBalanceError": func.abs(t.c.destBalanceError),
    }
    sort_expr = sort_map.get(sort_by, t.c.riskScore)
    order_clause = asc(sort_expr) if sort_dir.lower() == "asc" else desc(sort_expr)
    offset = (page - 1) * page_size

    agg_stmt = select(
        func.count().label("totalCount"),
        func.coalesce(func.sum(t.c.amount), 0.0).label("totalVolume"),
        func.coalesce(func.avg(t.c.riskScore), 0.0).label("avgRiskScore"),
        func.coalesce(func.sum(t.c.isFraud), 0).label("fraudCount"),
        func.coalesce(
            func.sum(case((t.c.riskTier.in_(["CRITICAL", "HIGH"]), 1), else_=0)),
            0,
        ).label("highRiskCount"),
    ).select_from(t)

    rows_stmt = select(t).order_by(order_clause, asc(t.c.tx_id)).limit(page_size).offset(offset)

    if conditions:
        agg_stmt = agg_stmt.where(*conditions)
        rows_stmt = rows_stmt.where(*conditions)

    engine = _STATE["engine"]
    with engine.connect() as conn:
        agg = conn.execute(agg_stmt).mappings().one()
        rows = conn.execute(rows_stmt).mappings().all()

    total_count = int(agg["totalCount"])
    return {
        "items": [dict(r) for r in rows],
        "pagination": {
            "page": page,
            "pageSize": page_size,
            "totalCount": total_count,
            "totalPages": max(1, math.ceil(total_count / page_size)),
        },
        "sliceSummary": {
            "totalCount": total_count,
            "totalVolume": round(float(agg["totalVolume"]), 2),
            "avgRiskScore": round(float(agg["avgRiskScore"]), 2),
            "fraudCount": int(agg["fraudCount"]),
            "highRiskCount": int(agg["highRiskCount"]),
        },
    }


@app.get("/api/transactions/{tx_id}")
def get_transaction_detail(tx_id: str) -> dict[str, Any]:
    t = transactions_table
    engine = _STATE["engine"]
    with engine.connect() as conn:
        row = conn.execute(select(t).where(t.c.tx_id == tx_id)).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail=f"Transaction {tx_id} not found")
    data = dict(row)
    _, contributions, summary = explain_transaction(data)
    data["topDrivers"] = contributions
    data["analystSummary"] = summary
    return data


@app.patch("/api/transactions/{tx_id}/triage")
def update_triage_status(tx_id: str, payload: TriageUpdate) -> dict[str, Any]:
    t = transactions_table
    engine = _STATE["engine"]
    with engine.begin() as conn:
        res = conn.execute(
            update(t).where(t.c.tx_id == tx_id).values(triageStatus=payload.triageStatus)
        )
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail=f"Transaction {tx_id} not found")
        row = conn.execute(select(t).where(t.c.tx_id == tx_id)).mappings().one()
    return dict(row)


@app.post("/api/score")
def score_custom_transaction(req: RiskSimulationRequest) -> dict[str, Any]:
    row_dict = req.model_dump()
    prob, contributions, summary = explain_transaction(row_dict)
    score = round(prob * 100.0, 2)
    tier = risk_tier_from_score(score)
    if score >= 85:
        rec = "AUTO_BLOCK"
    elif score >= 60:
        rec = "HOLD_REVIEW"
    elif score >= 30:
        rec = "STEP_UP_AUTH"
    else:
        rec = "APPROVE"

    legacy_flagged = req.type == "TRANSFER" and req.amount > 200_000.0
    pattern_tag = classify_pattern_tag(
        req.type,
        req.amount,
        req.oldbalanceOrg,
        req.newbalanceOrig,
        req.oldbalanceDest,
        req.newbalanceDest,
        prob,
    )

    return {
        "riskScore": score,
        "riskProb": round(prob, 6),
        "riskTier": tier,
        "recommendation": rec,
        "legacyFlagged": legacy_flagged,
        "patternTag": pattern_tag,
        "origBalanceError": round(req.oldbalanceOrg - req.amount - req.newbalanceOrig, 2),
        "destBalanceError": round(req.oldbalanceDest + req.amount - req.newbalanceDest, 2),
        "contributions": contributions,
        "analystSummary": summary,
    }


FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> FileResponse:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        target = FRONTEND_DIST / full_path
        if full_path and target.is_file():
            return FileResponse(target)
        return FileResponse(FRONTEND_DIST / "index.html")
