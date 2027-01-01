"""
Dynamic Investment Amount Calculator & SIP Calculator.
Strictly enforces responsible financial guardrails:
- NEVER recommends investing emergency savings or borrowed money.
- All allocations are dynamically computed from investor income, expenses, horizon, existing assets & risk profile.
"""

from __future__ import annotations

from typing import Any
from app.schemas.api_schemas import InvestmentCalculatorRequest, SIPCalculatorRequest


def calculate_investment_budget(req: InvestmentCalculatorRequest) -> dict[str, Any]:
    warnings: list[str] = []
    if req.includes_borrowed_money:
        warnings.append(
            "CRITICAL: Capital includes borrowed money / leverage. Investing borrowed funds amplifies losses and interest risk. "
            "We strongly advise repaying high-cost debt first and investing ONLY surplus personal savings."
        )

    monthly_surplus = max(0.0, req.monthly_income - req.monthly_expenses)
    recommended_emergency_fund = req.monthly_expenses * (6 if req.risk_tolerance != "conservative" else 9)
    emergency_shortfall = max(0.0, recommended_emergency_fund - req.emergency_savings)

    # Protect emergency buffer before deploying investable capital
    capital = req.available_capital
    if req.includes_borrowed_money:
        investable_capital = 0.0
        reserve_for_emergency = capital
    elif emergency_shortfall > 0:
        reserve_for_emergency = min(capital, emergency_shortfall)
        investable_capital = max(0.0, capital - reserve_for_emergency)
        warnings.append(
            f"Your emergency fund (₹{req.emergency_savings:,.0f}) is below the recommended buffer of "
            f"₹{recommended_emergency_fund:,.0f}. We earmarked ₹{reserve_for_emergency:,.0f} from available capital "
            "to strengthen your safety net before equity investing."
        )
    else:
        reserve_for_emergency = 0.0
        investable_capital = capital

    # Base allocation by risk tolerance
    base_weights = {
        "conservative": {"stocks": 0.15, "mutual_funds": 0.50, "cash": 0.35},
        "moderate": {"stocks": 0.30, "mutual_funds": 0.50, "cash": 0.20},
        "aggressive": {"stocks": 0.45, "mutual_funds": 0.45, "cash": 0.10},
    }[req.risk_tolerance]

    s_w = base_weights["stocks"]
    m_w = base_weights["mutual_funds"]
    c_w = base_weights["cash"]

    # Adjust dynamically for investment horizon
    if req.investment_duration_years <= 2:
        # Short horizon -> preserve capital, minimize direct equity
        s_w = max(0.05, s_w - 0.20)
        c_w = min(0.65, c_w + 0.25)
        m_w = max(0.20, 1.0 - s_w - c_w)
        warnings.append(
            "Short investment horizon (≤2 years): Direct equity allocation reduced sharply to protect against market drawdowns."
        )
    elif req.investment_duration_years >= 10:
        # Long horizon -> slightly lower idle cash
        shift = min(0.05, c_w - 0.08)
        if shift > 0:
            c_w -= shift
            m_w += shift

    # Adjust dynamically for investment objective
    if req.investment_objective == "capital_preservation":
        s_w = min(s_w, 0.10)
        c_w = max(c_w, 0.40)
        m_w = 1.0 - s_w - c_w
    elif req.investment_objective == "tax_saving":
        # ELSS mutual funds help Sec 80C (old tax regime)
        if m_w < 0.55:
            diff = 0.55 - m_w
            m_w += diff
            s_w = max(0.10, s_w - diff)
            c_w = max(0.10, 1.0 - s_w - m_w)
    elif req.investment_objective == "income":
        s_w = min(s_w, 0.20)
        c_w = max(c_w, 0.30)
        m_w = 1.0 - s_w - c_w

    # Normalize weights cleanly to 1.0
    total_w = s_w + m_w + c_w
    s_w, m_w, c_w = s_w / total_w, m_w / total_w, c_w / total_w

    stock_budget = round(investable_capital * s_w, 2)
    mf_budget = round(investable_capital * m_w, 2)
    cash_budget = round(investable_capital * c_w + reserve_for_emergency, 2)

    # Dynamic diversification rules based on capital & risk tolerance
    if stock_budget < 25000:
        recommended_stocks = 3 if stock_budget > 0 else 0
    elif stock_budget < 100000:
        recommended_stocks = 5
    elif stock_budget < 300000:
        recommended_stocks = 8
    else:
        recommended_stocks = 12

    recommended_mfs = 2 if mf_budget < 50000 else 3 if mf_budget < 200000 else 4
    if mf_budget == 0:
        recommended_mfs = 0

    max_single_stock_pct = {"conservative": 8.0, "moderate": 12.0, "aggressive": 15.0}[req.risk_tolerance]
    max_per_company = round(investable_capital * (max_single_stock_pct / 100.0), 2)
    suggested_per_stock = round(stock_budget / recommended_stocks, 2) if recommended_stocks else 0.0
    suggested_per_mf = round(mf_budget / recommended_mfs, 2) if recommended_mfs else 0.0

    # Maximum acceptable portfolio drawdown estimate
    max_loss_pct = {"conservative": 8.0, "moderate": 15.0, "aggressive": 25.0}[req.risk_tolerance]
    max_acceptable_loss = round(investable_capital * (max_loss_pct / 100.0), 2)

    # Monthly SIP budget suggestion from surplus (never > 60% if emergency fund incomplete)
    sip_ratio = 0.25 if emergency_shortfall > 0 else {"conservative": 0.45, "moderate": 0.60, "aggressive": 0.70}[req.risk_tolerance]
    suggested_monthly_sip = round(monthly_surplus * sip_ratio, -2) if monthly_surplus > 0 else 0.0

    # MF sub-allocation suggestion
    if req.risk_tolerance == "conservative":
        mf_mix = {"Debt / Corporate Bond": 55, "Nifty 50 Index / Large-Cap": 30, "Hybrid": 15}
    elif req.risk_tolerance == "moderate":
        mf_mix = {"Nifty 50 Index / Large-Cap": 40, "Flexi-Cap / ELSS": 30, "Mid-Cap": 15, "Debt": 15}
    else:
        mf_mix = {"Flexi-Cap / Index": 35, "Mid-Cap": 30, "Small-Cap": 20, "Debt / Hybrid": 15}

    return {
        "inputs_summary": {
            "available_capital": req.available_capital,
            "monthly_income": req.monthly_income,
            "monthly_expenses": req.monthly_expenses,
            "monthly_surplus": monthly_surplus,
            "existing_investments": req.existing_investments,
            "emergency_savings": req.emergency_savings,
            "recommended_emergency_fund": recommended_emergency_fund,
            "emergency_shortfall": emergency_shortfall,
            "investment_duration_years": req.investment_duration_years,
            "risk_tolerance": req.risk_tolerance,
            "investment_objective": req.investment_objective,
        },
        "allocation": {
            "investable_capital": round(investable_capital, 2),
            "emergency_reserve_set_aside": round(reserve_for_emergency, 2),
            "stock_budget": stock_budget,
            "stock_pct_of_investable": round(s_w * 100, 1),
            "mutual_fund_budget": mf_budget,
            "mutual_fund_pct_of_investable": round(m_w * 100, 1),
            "cash_reserve": cash_budget,
            "cash_pct_of_total": round((cash_budget / capital * 100), 1) if capital > 0 else 100.0,
        },
        "sizing_and_limits": {
            "recommended_number_of_stocks": recommended_stocks,
            "suggested_amount_per_stock": suggested_per_stock,
            "recommended_number_of_mutual_funds": recommended_mfs,
            "suggested_amount_per_mf": suggested_per_mf,
            "max_allocation_per_company_pct": max_single_stock_pct,
            "max_allocation_per_company_inr": max_per_company,
            "max_sector_exposure_pct": 25.0 if req.risk_tolerance != "aggressive" else 30.0,
            "max_acceptable_portfolio_loss_pct": max_loss_pct,
            "max_acceptable_portfolio_loss_inr": max_acceptable_loss,
            "suggested_monthly_sip": max(0.0, suggested_monthly_sip),
        },
        "diversification_plan": {
            "mutual_fund_category_mix_pct": mf_mix,
            "rules": [
                f"Never exceed {max_single_stock_pct:.0f}% (₹{max_per_company:,.0f}) in a single company.",
                "Spread direct equity across at least 3–5 unrelated sectors (e.g. Banking, IT, Pharma, FMCG, Capital Goods).",
                "Keep emergency savings strictly in savings accounts / liquid funds / FDs — never in equities.",
                "Deploy lump-sum stock capital in 2–3 tranches to reduce market-timing risk.",
            ],
        },
        "warnings": warnings,
        "disclaimer": (
            "Allocations are rule-based financial planning estimates calculated dynamically from your inputs. "
            "Adjust for personal tax bracket, liabilities, dependents, and insurance coverage."
        ),
    }


def calculate_sip(req: SIPCalculatorRequest) -> dict[str, Any]:
    """Compound SIP projection with optional annual step-up and budget check. Strictly labeled as ESTIMATE."""
    monthly_rate = (req.expected_annual_return_pct / 100.0) / 12.0
    total_invested = 0.0
    balance = 0.0
    current_monthly = req.monthly_sip

    yearly_breakdown: list[dict[str, Any]] = []
    for year in range(1, req.duration_years + 1):
        for _ in range(12):
            balance = (balance + current_monthly) * (1 + monthly_rate)
            total_invested += current_monthly
        yearly_breakdown.append(
            {
                "year": year,
                "monthly_sip": round(current_monthly, 2),
                "invested": round(total_invested, 2),
                "estimated_value": round(balance, 2),
                "estimated_returns": round(balance - total_invested, 2),
            }
        )
        if req.step_up_pct > 0:
            current_monthly *= 1 + req.step_up_pct / 100.0

    est_returns = balance - total_invested
    wealth_multiplier = round(balance / total_invested, 2) if total_invested > 0 else 0.0

    # Budget-based SIP recommendation
    budget_recommendation = None
    if req.monthly_income is not None and req.monthly_expenses is not None:
        surplus = max(0.0, req.monthly_income - req.monthly_expenses)
        risk = req.risk_tolerance or "moderate"
        ratio = {"conservative": 0.45, "moderate": 0.60, "aggressive": 0.70}[risk]
        rec_sip = round(surplus * ratio, -2)
        status = (
            "within_budget"
            if req.monthly_sip <= surplus * 0.75
            else "stretched"
            if req.monthly_sip <= surplus
            else "exceeds_surplus"
        )
        budget_recommendation = {
            "monthly_surplus": round(surplus, 2),
            "recommended_sip": max(0.0, rec_sip),
            "entered_sip_status": status,
            "note": (
                "Entered SIP fits comfortably within your monthly surplus."
                if status == "within_budget"
                else "Entered SIP uses a large share of surplus — keep buffer for unexpected expenses."
                if status == "stretched"
                else "Warning: Entered SIP exceeds monthly surplus! Never fund SIPs using loans or emergency savings."
            ),
        }

    # Sensitivity scenarios (-3% / base / +3%)
    def _scenario(rate: float) -> float:
        r = (rate / 100.0) / 12.0
        bal = 0.0
        cm = req.monthly_sip
        for _y in range(req.duration_years):
            for _m in range(12):
                bal = (bal + cm) * (1 + r)
            if req.step_up_pct > 0:
                cm *= 1 + req.step_up_pct / 100.0
        return round(bal, 2)

    low_rate = max(1.0, req.expected_annual_return_pct - 3.0)
    high_rate = min(30.0, req.expected_annual_return_pct + 3.0)

    return {
        "assumptions": {
            "monthly_sip": req.monthly_sip,
            "expected_annual_return_pct": req.expected_annual_return_pct,
            "duration_years": req.duration_years,
            "step_up_pct": req.step_up_pct,
            "compounding": "Monthly (annuity-due estimate)",
        },
        "summary": {
            "total_invested": round(total_invested, 2),
            "estimated_returns": round(est_returns, 2),
            "estimated_maturity_value": round(balance, 2),
            "wealth_multiplier": wealth_multiplier,
        },
        "scenarios": [
            {"label": "Conservative", "rate_pct": low_rate, "estimated_value": _scenario(low_rate)},
            {"label": "Expected", "rate_pct": req.expected_annual_return_pct, "estimated_value": round(balance, 2)},
            {"label": "Optimistic", "rate_pct": high_rate, "estimated_value": _scenario(high_rate)},
        ],
        "yearly_breakdown": yearly_breakdown,
        "budget_recommendation": budget_recommendation,
        "disclaimer": (
            "PROJECTION ONLY — NOT GUARANTEED RETURNS. Actual mutual fund returns fluctuate with market conditions "
            "and exclude expense ratio differences, exit loads, inflation, and STCG/LTCG taxes."
        ),
    }
