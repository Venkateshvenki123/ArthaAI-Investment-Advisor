from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.data.universe import CURATED_MUTUAL_FUNDS, MF_CATEGORIES
from app.schemas.api_schemas import CompareFundsRequest
from app.services.mf_advisor import analyze_mutual_fund
from app.services.mf_provider import search_mutual_funds
from app.services.report_service import log_recommendation_audit

router = APIRouter(prefix="/api/mutual-funds", tags=["Mutual Funds"])


@router.get("/categories")
def mf_categories():
    return {"categories": MF_CATEGORIES}


@router.get("/curated")
def curated_funds(category: str = Query("All")):
    cat = category.strip()
    items = [
        f for f in CURATED_MUTUAL_FUNDS
        if cat.lower() == "all" or f["category"].lower() == cat.lower()
    ]
    return {"funds": items, "categories": MF_CATEGORIES}


@router.get("/search")
def search_funds(q: str = Query(..., min_length=2, max_length=80), limit: int = Query(20, ge=1, le=50)):
    return search_mutual_funds(q, limit=limit)


@router.get("/{scheme_code}/analyze")
def analyze_fund(
    scheme_code: str,
    horizon_years: int = Query(5, ge=1, le=40),
    existing: bool = Query(False),
    db: Session = Depends(get_db),
):
    result = analyze_mutual_fund(scheme_code, horizon_years=horizon_years, is_existing_holding=existing)
    if result.get("analysis"):
        log_recommendation_audit(db, "mf", result)
    return result


@router.post("/compare")
def compare_funds(payload: CompareFundsRequest):
    results = []
    for code in payload.scheme_codes:
        res = analyze_mutual_fund(code)
        results.append(res)
    return {"funds": results}
