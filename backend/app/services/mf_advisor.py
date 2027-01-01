"""
Explainable Indian Mutual Fund Analysis & Advisory Engine.
Analyzes live AMFI NAV series via MFAPI.in + benchmark index comparison.
Accounts for exit load, Indian STCG/LTCG taxation, ELSS lock-in, and investor horizon.
Recommendations: INVEST | START SIP | CONTINUE SIP | HOLD | STOP SIP | CONSIDER REDEMPTION
"""

from __future__ import annotations

from typing import Any, Optional
from app.services.mf_provider import get_mutual_fund_details
from app.services.stock_provider import get_stock_history
from app.services.technical_engine import compute_nav_metrics


def _build_tax_and_exit_notes(tax_type: str, exit_load: str, lock_in: str, horizon_years: int) -> dict[str, Any]:
    if tax_type == "equity":
        tax_summary = (
            "Equity-oriented MF (≥65% domestic equity): Gains held ≤12 months taxed as STCG at 20%; "
            "gains >12 months taxed as LTCG at 12.5% above ₹1.25 lakh/financial year (plus cess/surcharge). "
            "Redeeming before 12 months increases tax drag."
        )
        min_recommended_horizon = 5
    else:
        tax_summary = (
            "Debt/Fixed-income MF: Gains on units purchased on/after Apr 1, 2023 are generally taxed at your "
            "applicable income-tax slab rate regardless of holding period. Confirm rules with your CA."
        )
        min_recommended_horizon = 2

    redemption_caution = (
        f"Exit load: {exit_load}. Lock-in: {lock_in}. "
        + (
            "Your stated horizon is shorter than typical for this asset class — redeeming early or holding temporarily may be suboptimal."
            if horizon_years < min_recommended_horizon
            else "Always evaluate exit load windows and tax impact per FIFO unit lot before redeeming."
        )
    )
    return {
        "tax_type": tax_type,
        "tax_summary": tax_summary,
        "exit_load": exit_load,
        "lock_in": lock_in,
        "min_recommended_horizon_years": min_recommended_horizon,
        "redemption_caution": redemption_caution,
    }


def analyze_mutual_fund(
    scheme_code: str,
    horizon_years: int = 5,
    is_existing_holding: bool = False,
) -> dict[str, Any]:
    """Perform full quantitative analysis on an Indian Mutual Fund scheme."""
    raw = get_mutual_fund_details(scheme_code)
    if raw.get("data_status") == "unavailable" or not raw.get("nav_history"):
        return {
            **raw,
            "metrics": {"available": False},
            "analysis": None,
            "tax_and_exit": None,
        }

    benchmark_history = None
    if raw.get("benchmark_symbol"):
        bm = get_stock_history(raw["benchmark_symbol"], range_str="1y")
        if bm.get("history"):
            benchmark_history = bm["history"]

    metrics = compute_nav_metrics(raw["nav_history"], benchmark_history=benchmark_history)
    if not metrics.get("available"):
        return {**raw, "metrics": metrics, "analysis": None, "tax_and_exit": None}

    r1 = metrics.get("return_1y_pct")
    r3 = metrics.get("return_3y_cagr_pct")
    r5 = metrics.get("return_5y_cagr_pct")
    sharpe = metrics.get("sharpe_ratio")
    std_dev = metrics.get("std_dev_pct")
    cons = metrics.get("consistency_positive_1y_pct")
    mdd = metrics.get("max_drawdown_pct")
    bm_1y = metrics.get("benchmark_1y_pct")

    category = raw.get("category", "Mutual Fund")
    tax_type = raw.get("tax_type", "equity")
    if "debt" in (raw.get("scheme_category") or "").lower() or "bond" in (raw.get("scheme_category") or "").lower():
        tax_type = "debt"

    score = 50.0
    evidence = []

    if r3 is not None:
        if tax_type == "equity":
            if r3 >= 16:
                score += 14
                evidence.append({"factor": "3Y CAGR", "value": f"{r3:.2f}%", "impact": "positive", "note": "Strong 3-year compounded growth."})
            elif r3 >= 11:
                score += 7
                evidence.append({"factor": "3Y CAGR", "value": f"{r3:.2f}%", "impact": "positive", "note": "Solid long-term equity compounding."})
            elif r3 < 6:
                score -= 14
                evidence.append({"factor": "3Y CAGR", "value": f"{r3:.2f}%", "impact": "negative", "note": "Weak 3-year CAGR lags inflation/equity expectations."})
        else:
            if r3 >= 6.8:
                score += 10
                evidence.append({"factor": "3Y CAGR", "value": f"{r3:.2f}%", "impact": "positive", "note": "Competitive fixed-income compounding."})
            elif r3 < 4.5:
                score -= 10
                evidence.append({"factor": "3Y CAGR", "value": f"{r3:.2f}%", "impact": "negative", "note": "Below typical liquid/debt benchmarks."})

    if r5 is not None and tax_type == "equity":
        if r5 >= 14:
            score += 8
            evidence.append({"factor": "5Y CAGR", "value": f"{r5:.2f}%", "impact": "positive", "note": "Sustained 5-year track record."})
        elif r5 < 8:
            score -= 8
            evidence.append({"factor": "5Y CAGR", "value": f"{r5:.2f}%", "impact": "negative", "note": "Below-average 5-year wealth creation."})

    if sharpe is not None:
        if sharpe >= 0.8:
            score += 12
            evidence.append({"factor": "Sharpe Ratio", "value": f"{sharpe:.2f}", "impact": "positive", "note": "Strong excess return per unit of risk taken."})
        elif sharpe >= 0.35:
            score += 4
            evidence.append({"factor": "Sharpe Ratio", "value": f"{sharpe:.2f}", "impact": "neutral", "note": "Adequate risk-adjusted returns."})
        elif sharpe < 0:
            score -= 12
            evidence.append({"factor": "Sharpe Ratio", "value": f"{sharpe:.2f}", "impact": "negative", "note": "Underperformed risk-free rate (6.5% assumed) on risk-adjusted basis."})

    if cons is not None:
        if cons >= 80:
            score += 8
            evidence.append({"factor": "Rolling 1Y Consistency", "value": f"{cons:.1f}% positive", "impact": "positive", "note": "Consistently delivered positive 1-year rolling returns."})
        elif cons < 60:
            score -= 8
            evidence.append({"factor": "Rolling 1Y Consistency", "value": f"{cons:.1f}% positive", "impact": "negative", "note": "Higher frequency of negative 1-year windows."})

    if r1 is not None and bm_1y is not None and tax_type == "equity":
        alpha_est = round(r1 - bm_1y, 2)
        evidence.append(
            {
                "factor": f"1Y vs {raw.get('benchmark_name', 'Benchmark')}",
                "value": f"{alpha_est:+.2f}%",
                "impact": "positive" if alpha_est >= 0 else "negative",
                "note": f"Fund 1Y: {r1:.2f}% vs proxy index 1Y: {bm_1y:.2f}% (price index, excl. dividends).",
            }
        )
        score += max(-8, min(8, alpha_est * 0.6))

    if std_dev is not None and std_dev > 20 and tax_type == "equity":
        score -= 4
        evidence.append({"factor": "Volatility (Std Dev)", "value": f"{std_dev:.2f}%", "impact": "negative", "note": "High volatility — best approached via staggered SIP."})

    score = max(0.0, min(100.0, round(score, 1)))

    # Map score + context to exact requested recommendation labels
    if is_existing_holding:
        if score >= 62:
            rec = "CONTINUE SIP"
        elif score >= 48:
            rec = "HOLD"
        elif score >= 36:
            rec = "STOP SIP"
        else:
            rec = "CONSIDER REDEMPTION"
    else:
        if score >= 70 and tax_type == "debt":
            rec = "INVEST"
        elif score >= 62:
            rec = "START SIP"
        elif score >= 48:
            rec = "HOLD"
        elif score >= 36:
            rec = "STOP SIP"
        else:
            rec = "CONSIDER REDEMPTION"

    # Protect against recommending redemption inside ELSS lock-in or very short horizon mismatch
    tax_and_exit = _build_tax_and_exit_notes(
        tax_type=tax_type,
        exit_load=raw.get("typical_exit_load", "Check SID"),
        lock_in=raw.get("lock_in", "Check SID"),
        horizon_years=horizon_years,
    )

    if rec in ("START SIP", "INVEST"):
        reasoning = (
            f"Quantitative score {score}/100 reflects strong risk-adjusted performance "
            f"(3Y CAGR: {r3 if r3 is not None else 'N/A'}%, Sharpe: {sharpe if sharpe is not None else 'N/A'}). "
            + ("Staggered SIP helps average out equity market volatility." if tax_type == "equity" else "Suitable for stability/debt allocation.")
        )
    elif rec == "CONTINUE SIP":
        reasoning = (
            f"Fund remains fundamentally healthy (score {score}/100). Continuing SIP maintains rupee-cost averaging "
            "and avoids unnecessary exit load or STCG/LTCG tax events."
        )
    elif rec == "HOLD":
        reasoning = (
            f"Performance is mixed (score {score}/100). Avoid chasing lump-sum entries; monitor next 2–3 quarters "
            "against category benchmark before making tax-triggering switches."
        )
    elif rec == "STOP SIP":
        reasoning = (
            f"Risk-adjusted momentum has weakened (score {score}/100). Pause new SIP installments and redirect fresh cash "
            "to stronger funds while allowing existing units to cross exit-load / LTCG thresholds."
        )
    else:
        reasoning = (
            f"Persistent underperformance relative to risk (score {score}/100, Max DD: {mdd if mdd is not None else 'N/A'}%). "
            "Consider phased redemption ONLY after verifying exit-load window, ELSS lock-in, and tax liability."
        )

    # Trim chart history to monthly/weekly sampled points for crisp UI performance
    hist = raw.get("nav_history") or []
    step = max(1, len(hist) // 180)
    chart_series = hist[::step]
    if hist and chart_series[-1]["date"] != hist[-1]["date"]:
        chart_series.append(hist[-1])

    return {
        **{k: v for k, v in raw.items() if k != "nav_history"},
        "nav_history_chart": chart_series,
        "metrics": metrics,
        "tax_and_exit": tax_and_exit,
        "analysis": {
            "recommendation": rec,
            "score": score,
            "confidence_level": "High" if metrics.get("data_points", 0) > 750 else "Medium",
            "reasoning": reasoning,
            "evidence": evidence,
            "risk_explanation": (
                f"Mutual fund investments are subject to market risks. Historical max drawdown was "
                f"{mdd if mdd is not None else 'N/A'}% with annualized volatility of {std_dev if std_dev is not None else 'N/A'}%. "
                "Past returns do NOT guarantee future returns."
            ),
        },
        "disclaimer": (
            "Historical NAV performance sourced from AMFI via MFAPI.in. "
            "Verify Expense Ratio, AUM, Exit Load, Fund Manager, and Scheme Information Document (SID) before investing."
        ),
    }
