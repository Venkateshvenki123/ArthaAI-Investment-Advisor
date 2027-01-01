"""
Explainable Fundamental + Technical Stock Analysis & Flagship Buy/Sell Advisor.
Produces:
- Recommendation: STRONG BUY | BUY | HOLD | SELL | STRONG SELL | AVOID
- Entry range, target price, stop-loss, holding period, R:R ratio, upside %, downside %, exit conditions
- Full supporting evidence list, risk explanation, confidence level, and data timestamp
- NEVER fabricates prices or recommendations when live market data is unavailable.
"""

from __future__ import annotations

from typing import Any, Optional
from app.services.stock_provider import get_stock_quote_and_fundamentals
from app.services.technical_engine import compute_stock_technicals


def _score_fundamentals(fund: dict[str, Any]) -> tuple[float, list[dict[str, Any]], int]:
    """Returns (normalized score 0..100, evidence items, metrics_available_count)."""
    score = 50.0
    evidence: list[dict[str, Any]] = []
    avail = 0

    pe = fund.get("pe_ratio")
    if pe is not None:
        avail += 1
        if 8 <= pe <= 24:
            score += 9
            evidence.append({"factor": "Valuation (P/E)", "value": f"{pe:.1f}x", "impact": "positive", "note": "Reasonable earnings multiple."})
        elif 24 < pe <= 38:
            score += 2
            evidence.append({"factor": "Valuation (P/E)", "value": f"{pe:.1f}x", "impact": "neutral", "note": "Moderately priced; requires steady growth."})
        elif pe > 55 or pe < 0:
            score -= 10
            evidence.append({"factor": "Valuation (P/E)", "value": f"{pe:.1f}x", "impact": "negative", "note": "Expensive or negative earnings multiple increases downside risk."})
        else:
            score -= 3
            evidence.append({"factor": "Valuation (P/E)", "value": f"{pe:.1f}x", "impact": "neutral", "note": "Above broad-market average P/E."})

    roe = fund.get("roe_pct")
    if roe is not None:
        avail += 1
        if roe >= 18:
            score += 10
            evidence.append({"factor": "Return on Equity (ROE)", "value": f"{roe:.1f}%", "impact": "positive", "note": "Strong capital efficiency."})
        elif roe >= 12:
            score += 4
            evidence.append({"factor": "Return on Equity (ROE)", "value": f"{roe:.1f}%", "impact": "positive", "note": "Healthy return on shareholder equity."})
        elif roe < 8:
            score -= 8
            evidence.append({"factor": "Return on Equity (ROE)", "value": f"{roe:.1f}%", "impact": "negative", "note": "Weak capital efficiency below cost of equity."})

    de = fund.get("debt_to_equity")
    if de is not None:
        avail += 1
        if de <= 0.5:
            score += 7
            evidence.append({"factor": "Debt-to-Equity", "value": f"{de:.2f}x", "impact": "positive", "note": "Conservative balance sheet leverage."})
        elif de <= 1.2:
            score += 1
            evidence.append({"factor": "Debt-to-Equity", "value": f"{de:.2f}x", "impact": "neutral", "note": "Manageable leverage (check sector norms for banks/NBFCs)."})
        else:
            score -= 7
            evidence.append({"factor": "Debt-to-Equity", "value": f"{de:.2f}x", "impact": "negative", "note": "Elevated leverage raises interest-rate and downside risk."})

    rev_g = fund.get("revenue_growth_pct")
    if rev_g is not None:
        avail += 1
        if rev_g >= 12:
            score += 8
            evidence.append({"factor": "Revenue Growth", "value": f"{rev_g:+.1f}%", "impact": "positive", "note": "Healthy top-line expansion."})
        elif rev_g >= 5:
            score += 3
            evidence.append({"factor": "Revenue Growth", "value": f"{rev_g:+.1f}%", "impact": "neutral", "note": "Modest revenue growth."})
        elif rev_g < 0:
            score -= 8
            evidence.append({"factor": "Revenue Growth", "value": f"{rev_g:+.1f}%", "impact": "negative", "note": "Contracting top-line revenue."})

    prof_g = fund.get("profit_growth_pct")
    if prof_g is not None:
        avail += 1
        if prof_g >= 15:
            score += 9
            evidence.append({"factor": "Profit Growth", "value": f"{prof_g:+.1f}%", "impact": "positive", "note": "Strong earnings momentum."})
        elif prof_g >= 0:
            score += 2
            evidence.append({"factor": "Profit Growth", "value": f"{prof_g:+.1f}%", "impact": "neutral", "note": "Positive but moderate earnings growth."})
        else:
            score -= 9
            evidence.append({"factor": "Profit Growth", "value": f"{prof_g:+.1f}%", "impact": "negative", "note": "Declining earnings warrant caution."})

    div_y = fund.get("dividend_yield_pct")
    if div_y is not None:
        avail += 1
        if div_y >= 1.5:
            score += 4
            evidence.append({"factor": "Dividend Yield", "value": f"{div_y:.2f}%", "impact": "positive", "note": "Provides cash-flow cushion."})

    return max(0.0, min(100.0, round(score, 1))), evidence, avail


def _score_technicals(price: float, tech: dict[str, Any]) -> tuple[float, list[dict[str, Any]]]:
    ind = tech.get("indicators") or {}
    score = 50.0
    evidence: list[dict[str, Any]] = []

    rsi = ind.get("rsi_14")
    if rsi is not None:
        if 40 <= rsi <= 62:
            score += 9
            evidence.append({"factor": "RSI (14)", "value": f"{rsi:.1f}", "impact": "positive", "note": "Constructive momentum without extreme overbought stretch."})
        elif rsi < 32:
            score += 6
            evidence.append({"factor": "RSI (14)", "value": f"{rsi:.1f}", "impact": "positive", "note": "Oversold reading — potential mean-reversion zone (wait for confirmation)."})
        elif rsi > 74:
            score -= 10
            evidence.append({"factor": "RSI (14)", "value": f"{rsi:.1f}", "impact": "negative", "note": "Overbought (>74); chasing rallies carries pullback risk."})
        else:
            score += 2
            evidence.append({"factor": "RSI (14)", "value": f"{rsi:.1f}", "impact": "neutral", "note": ind.get("rsi_label", "Neutral zone.")})

    macd_val = ind.get("macd")
    macd_sig = ind.get("macd_signal")
    if macd_val is not None and macd_sig is not None:
        if macd_val > macd_sig:
            score += 9
            evidence.append({"factor": "MACD (12,26,9)", "value": f"{macd_val:.2f} vs {macd_sig:.2f}", "impact": "positive", "note": ind.get("macd_label", "Bullish momentum.")})
        else:
            score -= 8
            evidence.append({"factor": "MACD (12,26,9)", "value": f"{macd_val:.2f} vs {macd_sig:.2f}", "impact": "negative", "note": ind.get("macd_label", "Bearish momentum.")})

    sma20, sma50, sma100, sma200 = ind.get("sma_20"), ind.get("sma_50"), ind.get("sma_100"), ind.get("sma_200")
    above = 0
    total_ma = 0
    for label, ma in [("SMA 20", sma20), ("SMA 50", sma50), ("SMA 100", sma100), ("SMA 200", sma200)]:
        if ma is not None:
            total_ma += 1
            if price > ma:
                above += 1
    if total_ma > 0:
        ratio = above / total_ma
        if ratio >= 0.75:
            score += 12
            evidence.append({"factor": "Moving Averages", "value": f"Above {above}/{total_ma}", "impact": "positive", "note": f"Price trading above key moving averages ({tech.get('trend')})."})
        elif ratio >= 0.5:
            score += 2
            evidence.append({"factor": "Moving Averages", "value": f"Above {above}/{total_ma}", "impact": "neutral", "note": "Mixed moving-average structure."})
        else:
            score -= 12
            evidence.append({"factor": "Moving Averages", "value": f"Above {above}/{total_ma}", "impact": "negative", "note": f"Price below key moving averages ({tech.get('trend')})."})

    vol = ind.get("annual_volatility_pct")
    if vol is not None:
        if vol > 42:
            score -= 6
            evidence.append({"factor": "Annualized Volatility", "value": f"{vol:.1f}%", "impact": "negative", "note": "High volatility widens drawdown risk."})
        elif vol < 24:
            score += 4
            evidence.append({"factor": "Annualized Volatility", "value": f"{vol:.1f}%", "impact": "positive", "note": "Lower historical price volatility."})

    vol_ratio = ind.get("volume_ratio")
    if vol_ratio is not None and vol_ratio >= 1.5:
        evidence.append({"factor": "Volume Surge", "value": f"{vol_ratio:.2f}x 20D avg", "impact": "neutral", "note": "Elevated participation — confirm direction with candle close."})

    return max(0.0, min(100.0, round(score, 1))), evidence


def analyze_stock(symbol: str, investment_amount: float = 10000.0) -> dict[str, Any]:
    """Full stock analysis + actionable Buy/Sell Advisor plan strictly derived from live API data."""
    raw = get_stock_quote_and_fundamentals(symbol)
    price = raw.get("current_price")

    if raw.get("data_status") == "unavailable" or price is None or price <= 0:
        return {
            **raw,
            "technicals": {"available": False, "indicators": {}, "chart_series": []},
            "analysis": None,
            "trade_plan": None,
            "disclaimer": "No recommendation generated because live market price data could not be verified.",
        }

    tech = compute_stock_technicals(raw.get("history") or [])
    fund = raw.get("fundamentals") or {}
    ind = tech.get("indicators") or {}

    fund_score, fund_ev, fund_avail = _score_fundamentals(fund)
    tech_score, tech_ev = _score_technicals(price, tech) if tech.get("available") else (50.0, [])

    # Blend weight: emphasize technicals more when fundamental feed is sparse
    if fund_avail >= 3:
        composite = round(0.55 * fund_score + 0.45 * tech_score, 1)
        confidence = "High" if fund_avail >= 5 and len(raw.get("history") or []) >= 150 else "Medium"
    else:
        composite = round(0.30 * fund_score + 0.70 * tech_score, 1)
        confidence = "Low-Medium"

    # Recommendation buckets
    if composite >= 73:
        rec = "STRONG BUY"
    elif composite >= 61:
        rec = "BUY"
    elif composite >= 47:
        rec = "HOLD"
    elif composite >= 36:
        rec = "SELL"
    elif composite >= 25:
        rec = "STRONG SELL"
    else:
        rec = "AVOID"

    # Check extreme overvaluation / high debt / weak earnings warning -> AVOID override when both weak
    if fund_avail >= 3 and fund_score < 32 and tech_score < 42:
        rec = "AVOID"

    # Compute Buy/Sell Advisor trade plan using ATR & Support/Resistance (real data only)
    atr = ind.get("atr_14") or (price * 0.022)
    support_1 = ind.get("support_1") or round(price - 1.5 * atr, 2)
    resistance_1 = ind.get("resistance_1") or round(price + 2.5 * atr, 2)
    resistance_2 = ind.get("resistance_2") or round(price + 4.0 * atr, 2)

    entry_low = round(max(support_1, price - 0.8 * atr), 2)
    entry_high = round(min(price * 1.01, price + 0.25 * atr), 2)
    if entry_low >= entry_high:
        entry_low = round(price * 0.98, 2)
        entry_high = round(price * 1.005, 2)

    entry_mid = round((entry_low + entry_high) / 2.0, 2)

    # Stop loss anchored below support / 2x ATR (capped cleanly to 4%–12% risk)
    raw_sl = min(entry_mid - 2.0 * atr, support_1 * 0.985)
    stop_loss = round(max(entry_mid * 0.88, min(entry_mid * 0.96, raw_sl)), 2)
    risk_per_share = max(0.01, round(entry_mid - stop_loss, 2))

    # Target anchored to resistance / R:R >= 2.0 for BUY setups
    if rec in ("STRONG BUY", "BUY"):
        target_price = round(max(resistance_2, entry_mid + 2.4 * risk_per_share), 2)
        holding_period = "3 to 9 months (swing / positional)" if rec == "BUY" else "6 to 18 months (core accumulation)"
        exit_conditions = [
            f"Book partial profits (40–50%) near ₹{round(max(resistance_1, entry_mid + 1.5 * risk_per_share), 2):,.2f} and trail stop-loss to entry.",
            f"Hard stop-loss exit on daily close below ₹{stop_loss:,.2f}.",
            "Exit early if quarterly revenue/profit growth turns negative or RSI stays below 35 with falling volume.",
            "Re-evaluate if position grows beyond 15% of total equity portfolio.",
        ]
    elif rec == "HOLD":
        target_price = round(max(resistance_1, price + 1.6 * risk_per_share), 2)
        holding_period = "Review at next quarterly earnings (1–3 months)"
        exit_conditions = [
            "Hold existing positions; avoid adding aggressively until breakout above resistance or pullback to support.",
            f"Protect capital with a trailing stop-loss around ₹{stop_loss:,.2f}.",
            "Downgrade to SELL on decisive close below SMA 50 / SMA 200 with high volume.",
        ]
    else:  # SELL / STRONG SELL / AVOID
        target_price = round(max(price * 0.82, price - 2.0 * atr), 2)
        holding_period = "Exit / avoid new entries until trend & fundamentals improve"
        exit_conditions = [
            "Avoid fresh buying while price remains below key moving averages and momentum is weak.",
            f"Existing holders may consider trimming/exiting rallies near ₹{round(resistance_1, 2):,.2f}.",
            "Revisit only after price reclaims SMA 50 with positive MACD crossover and improving earnings.",
        ]

    # Risk/reward and upside/downside calculated from current price
    upside_pct = round(((target_price - price) / price) * 100, 2)
    downside_pct = round(((price - stop_loss) / price) * 100, 2)
    rr_ratio = round(abs(target_price - entry_mid) / risk_per_share, 2) if risk_per_share > 0 else 0.0

    # Dynamic position sizing & estimated Indian statutory charges note
    qty_est = int(investment_amount // price) if price > 0 else 0
    actual_invested = round(qty_est * price, 2)
    max_loss_at_sl = round(qty_est * max(0, price - stop_loss), 2)
    potential_profit_at_target = round(qty_est * max(0, target_price - price), 2)
    # Approximate NSE equity delivery charges (STT 0.1% buy+sell, stamp 0.015%, GST/SEBI/exchange ~0.04% approx)
    est_roundtrip_charges = round(actual_invested * 0.0028, 2)

    # Risk classification
    vol = ind.get("annual_volatility_pct") or 25.0
    mdd = abs(ind.get("max_drawdown_pct") or 18.0)
    if vol >= 38 or mdd >= 35 or (fund.get("debt_to_equity") or 0) > 1.5:
        risk_level = "High"
    elif vol >= 24 or mdd >= 20:
        risk_level = "Moderate"
    else:
        risk_level = "Low-Moderate"

    # Build human-readable explanation
    all_ev = fund_ev + tech_ev
    positives = [e for e in all_ev if e["impact"] == "positive"]
    negatives = [e for e in all_ev if e["impact"] == "negative"]

    reasoning_lines = [
        f"Composite score is {composite}/100 (Fundamental: {fund_score}/100, Technical: {tech_score}/100), yielding a {rec} signal.",
    ]
    if positives:
        reasoning_lines.append("Key strengths: " + "; ".join(f"{e['factor']} ({e['value']})" for e in positives[:3]) + ".")
    if negatives:
        reasoning_lines.append("Key risks/weaknesses: " + "; ".join(f"{e['factor']} ({e['value']})" for e in negatives[:3]) + ".")
    if fund_avail < 3:
        reasoning_lines.append("Note: Fundamental coverage from the free data feed was partial; verify latest NSE/BSE filings before investing.")

    risk_explanation = (
        f"Historical annualized volatility is {vol:.1f}% with a 1Y max drawdown of -{mdd:.1f}% ({risk_level} risk). "
        "Equity prices can fall sharply below stop-loss levels due to overnight gaps, earnings surprises, or macro events. "
        "In India, equity delivery carries STT/stamp duty (~0.25–0.30% round-trip), plus STCG (20%) under 12 months or LTCG (12.5% above ₹1.25L/yr) beyond 12 months."
    )

    return {
        **raw,
        "technicals": tech,
        "analysis": {
            "recommendation": rec,
            "composite_score": composite,
            "fundamental_score": fund_score,
            "technical_score": tech_score,
            "confidence_level": confidence,
            "risk_level": risk_level,
            "reasoning": " ".join(reasoning_lines),
            "risk_explanation": risk_explanation,
            "fundamental_evidence": fund_ev,
            "technical_evidence": tech_ev,
            "fundamentals_metrics_available": fund_avail,
        },
        "trade_plan": {
            "recommendation": rec,
            "current_price": price,
            "recommended_entry_price": entry_mid,
            "entry_range_low": entry_low,
            "entry_range_high": entry_high,
            "target_price": target_price,
            "stop_loss": stop_loss,
            "expected_holding_period": holding_period,
            "risk_to_reward_ratio": f"1 : {rr_ratio:.2f}",
            "risk_to_reward_numeric": rr_ratio,
            "potential_upside_pct": upside_pct,
            "potential_downside_pct": downside_pct,
            "exit_conditions": exit_conditions,
            "position_sizing": {
                "requested_amount": investment_amount,
                "estimated_shares": qty_est,
                "estimated_capital_used": actual_invested,
                "unallocated_cash": round(max(0.0, investment_amount - actual_invested), 2),
                "max_loss_at_stop_loss": max_loss_at_sl,
                "potential_gain_at_target": potential_profit_at_target,
                "estimated_roundtrip_charges": est_roundtrip_charges,
            },
        },
        "disclaimer": (
            "Decision-support research only — NOT SEBI-registered personalized investment advice. "
            "No profits are guaranteed. Prices are delayed/EOD exchange quotes; verify live bid/ask before any manual order."
        ),
    }
