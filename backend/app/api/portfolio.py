from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.data.universe import lookup_mf_meta, lookup_stock_meta, normalize_nse_symbol
from app.models.entities import (
    DividendRecord,
    MutualFundHolding,
    SIPPlan,
    StockHolding,
    User,
    WatchlistItem,
)
from app.schemas.api_schemas import (
    DividendCreate,
    MFHoldingCreate,
    SIPPlanCreate,
    StockHoldingCreate,
    StockHoldingUpdate,
    WatchlistCreate,
)
from app.services.mf_provider import get_mutual_fund_details
from app.services.risk_engine import evaluate_portfolio_risk
from app.services.stock_provider import get_stock_history

router = APIRouter(prefix="/api/portfolio", tags=["Portfolio Management"])


def build_portfolio_snapshot(db: Session, user: User) -> dict:
    """Computes live portfolio summary, P&L, daily P&L, allocation, best/worst performers."""
    stocks = db.query(StockHolding).filter(StockHolding.user_id == user.id).all()
    mfs = db.query(MutualFundHolding).filter(MutualFundHolding.user_id == user.id).all()
    dividends = db.query(DividendRecord).filter(DividendRecord.user_id == user.id).all()
    sips = db.query(SIPPlan).filter(SIPPlan.user_id == user.id).all()

    total_invested = 0.0
    total_current = 0.0
    daily_pnl_total = 0.0
    stock_invested = 0.0
    stock_current = 0.0
    mf_invested = 0.0
    mf_current = 0.0
    any_unavailable = False

    stock_items = []
    for s in stocks:
        invested = round(s.quantity * s.avg_buy_price + (s.brokerage_paid or 0.0), 2)
        hist = get_stock_history(s.symbol, range_str="1mo")
        curr_price = hist.get("current_price")
        day_change = hist.get("day_change")
        if curr_price is None:
            any_unavailable = True
            curr_val = None
            pnl = None
            pnl_pct = None
            day_pnl = None
        else:
            curr_val = round(s.quantity * curr_price, 2)
            pnl = round(curr_val - invested, 2)
            pnl_pct = round((pnl / invested) * 100, 2) if invested else 0.0
            day_pnl = round(s.quantity * (day_change or 0.0), 2)
            total_current += curr_val
            stock_current += curr_val
            daily_pnl_total += day_pnl

        total_invested += invested
        stock_invested += invested
        stock_items.append(
            {
                "id": s.id,
                "symbol": s.symbol,
                "company_name": s.company_name,
                "exchange": s.exchange,
                "sector": s.sector,
                "quantity": s.quantity,
                "avg_buy_price": s.avg_buy_price,
                "purchase_date": s.purchase_date.isoformat(),
                "stop_loss": s.stop_loss,
                "target_price": s.target_price,
                "brokerage_paid": s.brokerage_paid,
                "notes": s.notes,
                "invested_value": invested,
                "current_price": curr_price,
                "current_value": curr_val,
                "profit_loss": pnl,
                "profit_loss_pct": pnl_pct,
                "day_change": day_change,
                "day_pnl": day_pnl,
                "data_status": hist.get("data_status"),
                "last_updated": hist.get("last_updated"),
            }
        )

    mf_items = []
    for m in mfs:
        invested = round(m.units * m.avg_nav, 2)
        detail = get_mutual_fund_details(m.scheme_code)
        curr_nav = detail.get("current_nav")
        if curr_nav is None:
            any_unavailable = True
            curr_val = None
            pnl = None
            pnl_pct = None
        else:
            curr_val = round(m.units * curr_nav, 2)
            pnl = round(curr_val - invested, 2)
            pnl_pct = round((pnl / invested) * 100, 2) if invested else 0.0
            total_current += curr_val
            mf_current += curr_val

        total_invested += invested
        mf_invested += invested
        mf_items.append(
            {
                "id": m.id,
                "scheme_code": m.scheme_code,
                "scheme_name": m.scheme_name,
                "category": m.category,
                "units": m.units,
                "avg_nav": m.avg_nav,
                "purchase_date": m.purchase_date.isoformat(),
                "investment_type": m.investment_type,
                "notes": m.notes,
                "invested_value": invested,
                "current_nav": curr_nav,
                "current_value": curr_val,
                "profit_loss": pnl,
                "profit_loss_pct": pnl_pct,
                "nav_date": detail.get("nav_date"),
                "data_status": detail.get("data_status"),
                "last_updated": detail.get("last_updated"),
            }
        )

    # Best & worst performers (across priced holdings)
    all_priced = []
    for i in stock_items:
        if i["profit_loss_pct"] is not None:
            all_priced.append(
                {
                    "asset_type": "stock",
                    "symbol": i["symbol"],
                    "name": i["company_name"],
                    "profit_loss": i["profit_loss"],
                    "profit_loss_pct": i["profit_loss_pct"],
                    "current_value": i["current_value"],
                }
            )
    for i in mf_items:
        if i["profit_loss_pct"] is not None:
            all_priced.append(
                {
                    "asset_type": "mf",
                    "symbol": i["scheme_code"],
                    "name": i["scheme_name"],
                    "profit_loss": i["profit_loss"],
                    "profit_loss_pct": i["profit_loss_pct"],
                    "current_value": i["current_value"],
                }
            )
    all_priced.sort(key=lambda x: x["profit_loss_pct"], reverse=True)
    best = all_priced[:3]
    worst = list(reversed(all_priced[-3:])) if len(all_priced) > 0 else []

    total_dividends = round(sum(d.amount for d in dividends), 2)
    total_pnl = round(total_current - total_invested, 2) if (total_current > 0 or not any_unavailable) else 0.0
    total_return_pct = round((total_pnl / total_invested) * 100, 2) if total_invested > 0 else 0.0

    # Allocation breakdown
    available_balance = user.profile.available_balance if user.profile else 0.0
    grand_total = total_current + available_balance
    stock_alloc_pct = round((stock_current / grand_total) * 100, 1) if grand_total > 0 else 0.0
    mf_alloc_pct = round((mf_current / grand_total) * 100, 1) if grand_total > 0 else 0.0
    cash_alloc_pct = round((available_balance / grand_total) * 100, 1) if grand_total > 0 else 0.0

    # Risk & rebalancing summary
    profile = user.profile
    risk_report = evaluate_portfolio_risk(
        stock_items=stock_items,
        mf_items=mf_items,
        max_single_stock_pct=profile.max_single_stock_pct if profile else 15.0,
        max_sector_pct=profile.max_sector_pct if profile else 30.0,
        risk_tolerance=profile.risk_tolerance if profile else "moderate",
    )

    return {
        "has_holdings": bool(stocks or mfs),
        "summary": {
            "total_invested": round(total_invested, 2),
            "current_value": round(total_current, 2),
            "total_profit_loss": total_pnl,
            "total_return_pct": total_return_pct,
            "daily_profit_loss": round(daily_pnl_total, 2),
            "available_balance": round(available_balance, 2),
            "total_dividends": total_dividends,
            "stock_value": round(stock_current, 2),
            "stock_invested": round(stock_invested, 2),
            "mf_value": round(mf_current, 2),
            "mf_invested": round(mf_invested, 2),
            "stock_allocation_pct": stock_alloc_pct,
            "mf_allocation_pct": mf_alloc_pct,
            "cash_allocation_pct": cash_alloc_pct,
            "active_sip_monthly_total": round(sum(sp.monthly_amount for sp in sips if sp.active), 2),
            "any_price_unavailable": any_unavailable,
        },
        "stock_holdings": stock_items,
        "mf_holdings": mf_items,
        "dividends": [
            {
                "id": d.id,
                "symbol": d.symbol,
                "amount": d.amount,
                "ex_date": d.ex_date.isoformat(),
                "notes": d.notes,
            }
            for d in sorted(dividends, key=lambda x: x.ex_date, reverse=True)
        ],
        "sips": [
            {
                "id": sp.id,
                "scheme_code": sp.scheme_code,
                "scheme_name": sp.scheme_name,
                "monthly_amount": sp.monthly_amount,
                "sip_day": sp.sip_day,
                "start_date": sp.start_date.isoformat(),
                "active": sp.active,
            }
            for sp in sips
        ],
        "best_performers": best,
        "worst_performers": worst,
        "rebalancing_suggestions": risk_report["rebalancing_suggestions"],
        "risk_score": risk_report["risk_score"],
        "risk_band": risk_report["risk_band"],
    }


@router.get("/summary")
def get_portfolio_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return build_portfolio_snapshot(db, user)


@router.post("/stocks")
def add_stock_holding(payload: StockHoldingCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sym = normalize_nse_symbol(payload.symbol)
    meta = lookup_stock_meta(sym)
    holding = StockHolding(
        user_id=user.id,
        symbol=sym,
        company_name=payload.company_name or meta["name"],
        exchange=payload.exchange or meta["exchange"],
        sector=payload.sector or meta["sector"],
        quantity=payload.quantity,
        avg_buy_price=payload.avg_buy_price,
        purchase_date=payload.purchase_date,
        stop_loss=payload.stop_loss,
        target_price=payload.target_price,
        brokerage_paid=payload.brokerage_paid,
        notes=payload.notes,
    )
    db.add(holding)
    db.commit()
    db.refresh(holding)
    return {"id": holding.id, "symbol": holding.symbol, "message": "Stock holding added."}


@router.put("/stocks/{holding_id}")
def update_stock_holding(
    holding_id: int,
    payload: StockHoldingUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    h = db.query(StockHolding).filter(StockHolding.id == holding_id, StockHolding.user_id == user.id).first()
    if not h:
        raise HTTPException(status_code=404, detail="Stock holding not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(h, field, val)
    db.commit()
    return {"id": h.id, "message": "Holding updated."}


@router.delete("/stocks/{holding_id}")
def delete_stock_holding(holding_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    h = db.query(StockHolding).filter(StockHolding.id == holding_id, StockHolding.user_id == user.id).first()
    if not h:
        raise HTTPException(status_code=404, detail="Stock holding not found.")
    db.delete(h)
    db.commit()
    return {"message": "Stock holding removed."}


@router.post("/mutual-funds")
def add_mf_holding(payload: MFHoldingCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    meta = lookup_mf_meta(payload.scheme_code)
    holding = MutualFundHolding(
        user_id=user.id,
        scheme_code=str(payload.scheme_code).strip(),
        scheme_name=payload.scheme_name or meta["short_name"],
        category=payload.category or meta["category"],
        units=payload.units,
        avg_nav=payload.avg_nav,
        purchase_date=payload.purchase_date,
        investment_type=payload.investment_type,
        notes=payload.notes,
    )
    db.add(holding)
    db.commit()
    db.refresh(holding)
    return {"id": holding.id, "scheme_code": holding.scheme_code, "message": "Mutual fund holding added."}


@router.delete("/mutual-funds/{holding_id}")
def delete_mf_holding(holding_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    h = db.query(MutualFundHolding).filter(MutualFundHolding.id == holding_id, MutualFundHolding.user_id == user.id).first()
    if not h:
        raise HTTPException(status_code=404, detail="Mutual fund holding not found.")
    db.delete(h)
    db.commit()
    return {"message": "Mutual fund holding removed."}


@router.post("/dividends")
def add_dividend(payload: DividendCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    d = DividendRecord(
        user_id=user.id,
        symbol=normalize_nse_symbol(payload.symbol),
        amount=payload.amount,
        ex_date=payload.ex_date,
        notes=payload.notes,
    )
    db.add(d)
    db.commit()
    db.refresh(d)
    return {"id": d.id, "message": "Dividend recorded."}


@router.post("/sips")
def add_sip(payload: SIPPlanCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    meta = lookup_mf_meta(payload.scheme_code)
    sp = SIPPlan(
        user_id=user.id,
        scheme_code=str(payload.scheme_code).strip(),
        scheme_name=payload.scheme_name or meta["short_name"],
        monthly_amount=payload.monthly_amount,
        sip_day=payload.sip_day,
        start_date=payload.start_date,
        active=True,
    )
    db.add(sp)
    db.commit()
    db.refresh(sp)
    return {"id": sp.id, "message": "SIP plan added."}


@router.delete("/sips/{sip_id}")
def delete_sip(sip_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sp = db.query(SIPPlan).filter(SIPPlan.id == sip_id, SIPPlan.user_id == user.id).first()
    if not sp:
        raise HTTPException(status_code=404, detail="SIP plan not found.")
    db.delete(sp)
    db.commit()
    return {"message": "SIP plan removed."}


@router.get("/watchlist")
def get_watchlist(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(WatchlistItem).filter(WatchlistItem.user_id == user.id).order_by(WatchlistItem.created_at.desc()).all()
    out = []
    for item in items:
        curr = None
        chg_pct = None
        if item.asset_type == "stock":
            h = get_stock_history(item.symbol, range_str="1mo")
            curr = h.get("current_price")
            chg_pct = h.get("day_change_pct")
        else:
            m = get_mutual_fund_details(item.symbol)
            curr = m.get("current_nav")
            chg_pct = m.get("nav_change_pct")
        out.append(
            {
                "id": item.id,
                "asset_type": item.asset_type,
                "symbol": item.symbol,
                "name": item.name,
                "target_buy_price": item.target_buy_price,
                "notes": item.notes,
                "current_price": curr,
                "day_change_pct": chg_pct,
            }
        )
    return {"items": out}


@router.post("/watchlist")
def add_watchlist(payload: WatchlistCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sym = normalize_nse_symbol(payload.symbol) if payload.asset_type == "stock" else str(payload.symbol).strip()
    existing = (
        db.query(WatchlistItem)
        .filter(WatchlistItem.user_id == user.id, WatchlistItem.symbol == sym)
        .first()
    )
    if existing:
        return {"id": existing.id, "message": "Already in watchlist."}
    item = WatchlistItem(
        user_id=user.id,
        asset_type=payload.asset_type,
        symbol=sym,
        name=payload.name,
        target_buy_price=payload.target_buy_price,
        notes=payload.notes,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "message": "Added to watchlist."}


@router.delete("/watchlist/{item_id}")
def delete_watchlist(item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(WatchlistItem).filter(WatchlistItem.id == item_id, WatchlistItem.user_id == user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Watchlist item not found.")
    db.delete(item)
    db.commit()
    return {"message": "Removed from watchlist."}
