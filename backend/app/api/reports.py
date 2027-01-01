from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_optional
from app.api.portfolio import build_portfolio_snapshot
from app.core.database import get_db
from app.models.entities import DailyReport, RecommendationAudit, User
from app.services.report_service import generate_daily_report
from app.services.risk_engine import evaluate_portfolio_risk

router = APIRouter(prefix="/api/reports", tags=["Reports & Audit Trail"])


@router.post("/daily/generate")
def generate_report(
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    portfolio_summary = None
    risk_report = None
    if user is not None:
        snap = build_portfolio_snapshot(db, user)
        portfolio_summary = {"has_holdings": snap["has_holdings"], **snap["summary"]}
        p = user.profile
        risk_report = evaluate_portfolio_risk(
            stock_items=snap["stock_holdings"],
            mf_items=snap["mf_holdings"],
            max_single_stock_pct=p.max_single_stock_pct if p else 15.0,
            max_sector_pct=p.max_sector_pct if p else 30.0,
            risk_tolerance=p.risk_tolerance if p else "moderate",
        )
    return generate_daily_report(
        db=db,
        user_id=user.id if user else None,
        portfolio_summary=portfolio_summary,
        risk_report=risk_report,
    )


@router.get("/daily/latest")
def latest_report(
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    q = db.query(DailyReport)
    if user is not None:
        q = q.filter((DailyReport.user_id == user.id) | (DailyReport.user_id.is_(None)))
    report = q.order_by(DailyReport.created_at.desc()).first()
    if not report:
        return {"report": None, "message": "No daily report generated yet. Click 'Generate Today's Report' to run a live scan."}
    return {"report": report.payload_json}


@router.get("/audit-trail")
def recommendation_audit_trail(
    symbol: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(RecommendationAudit)
    if symbol:
        q = q.filter(RecommendationAudit.symbol.ilike(f"%{symbol.strip()}%"))
    rows = q.order_by(RecommendationAudit.created_at.desc()).limit(limit).all()
    return {
        "total": len(rows),
        "entries": [
            {
                "id": r.id,
                "asset_type": r.asset_type,
                "symbol": r.symbol,
                "recommendation": r.recommendation,
                "confidence_level": r.confidence_level,
                "reference_price": r.reference_price,
                "data_source": r.data_source,
                "data_status": r.data_status,
                "data_timestamp": r.data_timestamp,
                "evidence": r.evidence_json,
                "risk_summary": r.risk_summary,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }
