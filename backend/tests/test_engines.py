import math
import pytest
from datetime import date, timedelta

from app.core.security import hash_password, verify_password, create_access_token, decode_access_token
from app.schemas.api_schemas import InvestmentCalculatorRequest, SIPCalculatorRequest
from app.services.calculator_engine import calculate_investment_budget, calculate_sip
from app.services.risk_engine import evaluate_portfolio_risk
from app.services.technical_engine import compute_stock_technicals, compute_nav_metrics


def _synthetic_bars(n: int = 220, start_price: float = 1000.0):
    bars = []
    base_date = date(2025, 1, 1)
    price = start_price
    for i in range(n):
        price = round(price * (1 + 0.0018 + 0.008 * math.sin(i / 6.0)), 2)
        bars.append(
            {
                "date": (base_date + timedelta(days=i)).isoformat(),
                "open": round(price * 0.995, 2),
                "high": round(price * 1.012, 2),
                "low": round(price * 0.988, 2),
                "close": price,
                "volume": 100000 + i * 250,
            }
        )
    return bars


def test_password_hashing_and_jwt():
    pw = "StrongTestPass!123"
    hashed = hash_password(pw)
    assert verify_password(pw, hashed) is True
    assert verify_password("wrong", hashed) is False
    token = create_access_token(42, "investor@example.com")
    decoded = decode_access_token(token)
    assert decoded is not None and decoded["sub"] == "42"


def test_technical_indicators_compute_cleanly():
    bars = _synthetic_bars(220)
    tech = compute_stock_technicals(bars)
    assert tech["available"] is True
    ind = tech["indicators"]
    assert 0 <= ind["rsi_14"] <= 100
    assert ind["sma_20"] is not None
    assert ind["sma_50"] is not None
    assert ind["sma_100"] is not None
    assert ind["sma_200"] is not None
    assert ind["support_1"] is not None
    assert ind["resistance_1"] is not None
    assert ind["atr_14"] > 0


def test_investment_calculator_protects_emergency_and_borrowed_money():
    req_borrowed = InvestmentCalculatorRequest(
        available_capital=100000,
        monthly_income=80000,
        monthly_expenses=40000,
        existing_investments=0,
        emergency_savings=300000,
        investment_duration_years=7,
        risk_tolerance="aggressive",
        investment_objective="wealth_creation",
        includes_borrowed_money=True,
    )
    res_borrowed = calculate_investment_budget(req_borrowed)
    assert res_borrowed["allocation"]["investable_capital"] == 0.0
    assert res_borrowed["allocation"]["stock_budget"] == 0.0
    assert any("borrowed money" in w.lower() for w in res_borrowed["warnings"])

    req_mod = InvestmentCalculatorRequest(
        available_capital=100000,
        monthly_income=100000,
        monthly_expenses=40000,
        existing_investments=50000,
        emergency_savings=300000,
        investment_duration_years=7,
        risk_tolerance="moderate",
        investment_objective="wealth_creation",
        includes_borrowed_money=False,
    )
    res_mod = calculate_investment_budget(req_mod)
    assert res_mod["allocation"]["stock_budget"] == 30000.0
    assert res_mod["allocation"]["mutual_fund_budget"] == 50000.0
    assert res_mod["allocation"]["cash_reserve"] == 20000.0


def test_sip_calculator_projection():
    req = SIPCalculatorRequest(
        monthly_sip=10000,
        expected_annual_return_pct=12,
        duration_years=10,
        step_up_pct=0,
        monthly_income=80000,
        monthly_expenses=45000,
        risk_tolerance="moderate",
    )
    res = calculate_sip(req)
    assert res["summary"]["total_invested"] == 1200000.0
    assert res["summary"]["estimated_maturity_value"] > 2200000.0
    assert len(res["yearly_breakdown"]) == 10
    assert res["budget_recommendation"]["entered_sip_status"] == "within_budget"


def test_nav_metrics_and_risk_engine():
    bars = _synthetic_bars(400, start_price=50.0)
    navs = [{"date": b["date"], "nav": b["close"]} for b in bars]
    metrics = compute_nav_metrics(navs)
    assert metrics["available"] is True
    assert metrics["return_1y_pct"] is not None
    assert metrics["sharpe_ratio"] is not None

    risk = evaluate_portfolio_risk(
        stock_items=[
            {
                "symbol": "TEST.NS",
                "company_name": "Test Ltd",
                "sector": "IT",
                "current_price": 100.0,
                "current_value": 90000.0,
                "stop_loss": 105.0,
                "target_price": 140.0,
            }
        ],
        mf_items=[
            {
                "scheme_code": "120716",
                "scheme_name": "Index Fund",
                "category": "Index Fund",
                "current_value": 10000.0,
            }
        ],
        max_single_stock_pct=15.0,
        max_sector_pct=30.0,
        risk_tolerance="moderate",
    )
    assert risk["has_holdings"] is True
    assert any(w["type"] == "position_concentration" for w in risk["warnings"])
    assert any(w["type"] == "stop_loss_breach" for w in risk["warnings"])
