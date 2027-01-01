from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.portfolio import build_portfolio_snapshot
from app.core.database import get_db
from app.models.entities import User
from app.services.risk_engine import evaluate_portfolio_risk

router = APIRouter(prefix="/api/risk", tags=["Risk Management"])


@router.get("/analysis")
def get_risk_analysis(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    snapshot = build_portfolio_snapshot(db, user)
    p = user.profile
    return evaluate_portfolio_risk(
        stock_items=snapshot["stock_holdings"],
        mf_items=snapshot["mf_holdings"],
        max_single_stock_pct=p.max_single_stock_pct if p else 15.0,
        max_sector_pct=p.max_sector_pct if p else 30.0,
        risk_tolerance=p.risk_tolerance if p else "moderate",
    )
