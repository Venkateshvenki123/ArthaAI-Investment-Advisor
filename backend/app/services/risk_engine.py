"""
Portfolio Risk Management Engine.
Computes:
- Overall Risk Score (0–100)
- Herfindahl-Hirschman Index (HHI) concentration
- Sector exposure & single-position limit warnings
- Pairwise stock correlation matrix (from real aligned historical returns)
- Stop-loss & target proximity monitoring
- Portfolio drawdown estimate & rebalancing recommendations
"""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd

from app.services.stock_provider import get_stock_history


def evaluate_portfolio_risk(
    stock_items: list[dict[str, Any]],
    mf_items: list[dict[str, Any]],
    max_single_stock_pct: float = 15.0,
    max_sector_pct: float = 30.0,
    risk_tolerance: str = "moderate",
) -> dict[str, Any]:
    total_stock_val = sum(float(i.get("current_value") or i.get("invested_value") or 0) for i in stock_items)
    total_mf_val = sum(float(i.get("current_value") or i.get("invested_value") or 0) for i in mf_items)
    total_val = total_stock_val + total_mf_val

    if total_val <= 0:
        return {
            "has_holdings": False,
            "risk_score": 0,
            "risk_band": "None",
            "warnings": [],
            "rebalancing_suggestions": [
                "Add your existing stock or mutual fund holdings in Portfolio Management to unlock live risk scoring, sector exposure, and correlation analysis."
            ],
            "position_exposure": [],
            "sector_exposure": [],
            "correlation_matrix": {"symbols": [], "matrix": []},
            "stop_loss_monitor": [],
            "metrics": {
                "total_value": 0,
                "hhi_index": 0,
                "diversification_grade": "N/A",
                "equity_share_pct": 0,
                "mf_share_pct": 0,
                "weighted_annual_volatility_pct": None,
                "estimated_max_drawdown_pct": None,
            },
        }

    warnings: list[dict[str, Any]] = []
    rebalancing: list[str] = []

    # 1. Position exposure & HHI
    position_exposure = []
    weights_for_hhi = []
    for item in stock_items:
        val = float(item.get("current_value") or item.get("invested_value") or 0)
        pct = round((val / total_val) * 100, 2) if total_val else 0.0
        weights_for_hhi.append(pct / 100.0)
        breached = pct > max_single_stock_pct
        position_exposure.append(
            {
                "symbol": item["symbol"],
                "name": item.get("company_name") or item["symbol"],
                "asset_type": "stock",
                "value": round(val, 2),
                "weight_pct": pct,
                "limit_pct": max_single_stock_pct,
                "limit_breached": breached,
            }
        )
        if breached:
            warnings.append(
                {
                    "severity": "danger",
                    "type": "position_concentration",
                    "title": f"{item['symbol']} exceeds single-stock limit ({pct:.1f}% > {max_single_stock_pct:.0f}%)",
                    "detail": f"Consider trimming roughly ₹{round(val - total_val * max_single_stock_pct / 100, 0):,.0f} or adding capital to other diversified assets.",
                }
            )
            rebalancing.append(
                f"Trim {item['symbol']} from {pct:.1f}% toward ≤{max_single_stock_pct:.0f}% to lower single-company risk."
            )

    for item in mf_items:
        val = float(item.get("current_value") or item.get("invested_value") or 0)
        pct = round((val / total_val) * 100, 2) if total_val else 0.0
        weights_for_hhi.append(pct / 100.0)
        position_exposure.append(
            {
                "symbol": item["scheme_code"],
                "name": item.get("scheme_name") or item["scheme_code"],
                "asset_type": "mf",
                "value": round(val, 2),
                "weight_pct": pct,
                "limit_pct": 40.0,
                "limit_breached": False,
            }
        )

    position_exposure.sort(key=lambda x: x["weight_pct"], reverse=True)
    hhi = round(sum((w * 100) ** 2 for w in weights_for_hhi), 0)
    div_grade = "A (Well Diversified)" if hhi < 1500 else "B (Moderate)" if hhi < 2500 else "C (Concentrated)" if hhi < 4000 else "D (Highly Concentrated)"

    if hhi >= 2500:
        warnings.append(
            {
                "severity": "warning",
                "type": "hhi_concentration",
                "title": f"High portfolio concentration (HHI: {hhi:.0f})",
                "detail": "Holding too few positions or unequal weights increases idiosyncratic loss risk.",
            }
        )

    # 2. Sector exposure
    sector_map: dict[str, float] = {}
    for item in stock_items:
        sec = item.get("sector") or "Diversified"
        val = float(item.get("current_value") or item.get("invested_value") or 0)
        sector_map[sec] = sector_map.get(sec, 0.0) + val
    for item in mf_items:
        sec = f"MF: {item.get('category') or 'Diversified'}"
        val = float(item.get("current_value") or item.get("invested_value") or 0)
        sector_map[sec] = sector_map.get(sec, 0.0) + val

    sector_exposure = []
    for sec, val in sorted(sector_map.items(), key=lambda x: x[1], reverse=True):
        pct = round((val / total_val) * 100, 2)
        breached = (not sec.startswith("MF:")) and pct > max_sector_pct
        sector_exposure.append({"sector": sec, "value": round(val, 2), "weight_pct": pct, "limit_breached": breached})
        if breached:
            warnings.append(
                {
                    "severity": "warning",
                    "type": "sector_concentration",
                    "title": f"High {sec} exposure ({pct:.1f}% > {max_sector_pct:.0f}%)",
                    "detail": f"A downturn in {sec} would disproportionately hurt portfolio value.",
                }
            )
            rebalancing.append(f"Diversify new contributions away from {sec} ({pct:.1f}%) into under-represented sectors.")

    # 3. Stop-loss & target monitoring
    stop_loss_monitor = []
    for item in stock_items:
        curr = item.get("current_price")
        sl = item.get("stop_loss")
        tgt = item.get("target_price")
        status = "ok"
        msg = "No stop-loss configured"
        distance_pct = None
        if curr is not None and sl is not None:
            distance_pct = round(((curr - sl) / curr) * 100, 2)
            if curr <= sl:
                status = "triggered"
                msg = f"STOP-LOSS BREACHED (₹{curr:,.2f} ≤ ₹{sl:,.2f})"
                warnings.append(
                    {
                        "severity": "danger",
                        "type": "stop_loss_breach",
                        "title": f"Stop-loss hit on {item['symbol']}",
                        "detail": msg,
                    }
                )
            elif distance_pct <= 4.0:
                status = "near"
                msg = f"Within {distance_pct:.1f}% of stop-loss ₹{sl:,.2f}"
            else:
                status = "safe"
                msg = f"{distance_pct:.1f}% cushion above stop-loss"
        elif curr is not None and sl is None:
            warnings.append(
                {
                    "severity": "info",
                    "type": "missing_stop_loss",
                    "title": f"No stop-loss set for {item['symbol']}",
                    "detail": "Consider defining a stop-loss level to cap downside risk.",
                }
            )
        target_hit = bool(curr is not None and tgt is not None and curr >= tgt)
        stop_loss_monitor.append(
            {
                "symbol": item["symbol"],
                "current_price": curr,
                "stop_loss": sl,
                "target_price": tgt,
                "distance_to_sl_pct": distance_pct,
                "status": status,
                "target_hit": target_hit,
                "message": msg,
            }
        )

    # 4. Pairwise Correlation Matrix & Portfolio Volatility (real historical data only)
    corr_symbols: list[str] = []
    corr_matrix: list[list[float]] = []
    weighted_vol: float | None = None
    est_max_dd: float | None = None

    stock_syms = list({i["symbol"] for i in stock_items})[:8]
    if len(stock_syms) >= 2:
        series_map = {}
        for sym in stock_syms:
            h = get_stock_history(sym, range_str="6mo")
            bars = h.get("history") or []
            if len(bars) >= 25:
                s = pd.Series({b["date"]: float(b["close"]) for b in bars}).sort_index()
                series_map[sym] = s.pct_change().dropna()
        if len(series_map) >= 2:
            ret_df = pd.DataFrame(series_map).dropna()
            if len(ret_df) >= 20:
                corr_df = ret_df.corr().round(2)
                corr_symbols = list(corr_df.columns)
                corr_matrix = corr_df.values.tolist()
                # Check high correlation pairs (>0.78)
                for i in range(len(corr_symbols)):
                    for j in range(i + 1, len(corr_symbols)):
                        c_val = float(corr_matrix[i][j])
                        if c_val >= 0.78:
                            warnings.append(
                                {
                                    "severity": "info",
                                    "type": "high_correlation",
                                    "title": f"High correlation ({c_val:.2f}) between {corr_symbols[i]} & {corr_symbols[j]}",
                                    "detail": "These stocks tend to move together, offering limited diversification benefit.",
                                }
                            )
                # Equal-ish portfolio weighted volatility estimate
                vols = ret_df.std() * np.sqrt(252) * 100
                weighted_vol = round(float(vols.mean()), 2)
                # Synthetic portfolio daily return series for historical drawdown estimate
                w_map = {}
                s_total = sum(float(i.get("current_value") or 0) for i in stock_items if i["symbol"] in ret_df.columns)
                for col in ret_df.columns:
                    col_val = sum(float(i.get("current_value") or 0) for i in stock_items if i["symbol"] == col)
                    w_map[col] = (col_val / s_total) if s_total > 0 else (1.0 / len(ret_df.columns))
                port_ret = sum(ret_df[col] * w_map[col] for col in ret_df.columns)
                cum = (1 + port_ret).cumprod()
                est_max_dd = round(float(((cum - cum.cummax()) / cum.cummax() * 100).min()), 2)

    # 5. Asset-mix check vs risk tolerance
    stock_share = round((total_stock_val / total_val) * 100, 1)
    mf_share = round((total_mf_val / total_val) * 100, 1)
    ideal_stock_cap = {"conservative": 25.0, "moderate": 50.0, "aggressive": 70.0}.get(risk_tolerance, 50.0)
    if stock_share > ideal_stock_cap:
        warnings.append(
            {
                "severity": "warning",
                "type": "risk_profile_mismatch",
                "title": f"Direct equity weight ({stock_share:.1f}%) exceeds {risk_tolerance} guideline ({ideal_stock_cap:.0f}%)",
                "detail": "Consider directing fresh inflows to diversified index/debt mutual funds.",
            }
        )
        rebalancing.append(f"Rebalance direct equity down toward {ideal_stock_cap:.0f}% to align with your {risk_tolerance} risk profile.")

    if not rebalancing:
        rebalancing.append("Portfolio allocation is currently within configured position and sector limits. Review quarterly.")

    # 6. Composite Risk Score (0 = safest, 100 = riskiest)
    risk_score = 25.0
    risk_score += min(30.0, stock_share * 0.35)
    risk_score += min(25.0, max(0.0, (hhi - 1000) / 200.0))
    if weighted_vol is not None:
        risk_score += min(20.0, max(0.0, (weighted_vol - 15) * 0.7))
    risk_score += sum(5 for w in warnings if w["severity"] == "danger")
    risk_score = round(max(5.0, min(100.0, risk_score)), 1)

    risk_band = "Low" if risk_score < 35 else "Moderate" if risk_score < 60 else "Elevated" if risk_score < 78 else "High"

    return {
        "has_holdings": True,
        "risk_score": risk_score,
        "risk_band": risk_band,
        "warnings": warnings,
        "rebalancing_suggestions": rebalancing,
        "position_exposure": position_exposure,
        "sector_exposure": sector_exposure,
        "correlation_matrix": {"symbols": corr_symbols, "matrix": corr_matrix},
        "stop_loss_monitor": stop_loss_monitor,
        "metrics": {
            "total_value": round(total_val, 2),
            "hhi_index": int(hhi),
            "diversification_grade": div_grade,
            "equity_share_pct": stock_share,
            "mf_share_pct": mf_share,
            "weighted_annual_volatility_pct": weighted_vol,
            "estimated_max_drawdown_pct": est_max_dd,
        },
    }
