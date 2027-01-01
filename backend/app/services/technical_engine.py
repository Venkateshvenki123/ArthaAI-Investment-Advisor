"""
Pure quantitative technical indicator and risk-metrics engine using pandas & numpy.
Works directly on verified OHLCV / NAV series from live APIs.
"""

from __future__ import annotations

from typing import Any, Optional
import numpy as np
import pandas as pd


def _r(val: Any, digits: int = 2) -> Optional[float]:
    if val is None:
        return None
    try:
        f = float(val)
        if np.isnan(f) or np.isinf(f):
            return None
        return round(f, digits)
    except Exception:
        return None


def compute_stock_technicals(history: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute RSI(14), MACD(12,26,9), SMA/EMA(20,50,100,200), ATR(14), Support/Resistance, and enriched series."""
    if not history or len(history) < 15:
        return {
            "available": False,
            "reason": "Insufficient historical bars to compute technical indicators (need at least 15 sessions).",
            "indicators": {},
            "chart_series": history or [],
        }

    df = pd.DataFrame(history).copy()
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    df["high"] = pd.to_numeric(df["high"], errors="coerce").fillna(df["close"])
    df["low"] = pd.to_numeric(df["low"], errors="coerce").fillna(df["close"])
    df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0)
    df = df.dropna(subset=["close"]).reset_index(drop=True)

    close = df["close"]
    high = df["high"]
    low = df["low"]

    # Moving averages
    for window in (20, 50, 100, 200):
        df[f"sma_{window}"] = close.rolling(window=window, min_periods=min(window, len(df)) if len(df) >= window else window).mean()
        df[f"ema_{window}"] = close.ewm(span=window, adjust=False).mean()

    # RSI (14) using Wilder's smoothing
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi_14"] = 100 - (100 / (1 + rs))
    df["rsi_14"] = df["rsi_14"].fillna(50.0)

    # MACD (12, 26, 9)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    df["macd"] = ema12 - ema26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]

    # ATR (14) for stop-loss & volatility estimation
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    df["atr_14"] = tr.rolling(window=14, min_periods=14).mean()

    # Bollinger Bands (20, 2)
    bb_std = close.rolling(window=20).std()
    df["bb_upper"] = df["sma_20"] + 2 * bb_std
    df["bb_lower"] = df["sma_20"] - 2 * bb_std

    # Support & Resistance (recent 60-session pivot & quantile structure)
    lookback = df.tail(min(60, len(df)))
    last_price = float(close.iloc[-1])
    recent_high = float(lookback["high"].max())
    recent_low = float(lookback["low"].min())
    pivot = (float(lookback["high"].iloc[-1]) + float(lookback["low"].iloc[-1]) + last_price) / 3.0

    lows_below = lookback["low"][lookback["low"] < last_price]
    highs_above = lookback["high"][lookback["high"] > last_price]
    support_1 = float(lows_below.quantile(0.25)) if len(lows_below) >= 3 else recent_low
    support_2 = float(recent_low)
    resistance_1 = float(highs_above.quantile(0.75)) if len(highs_above) >= 3 else recent_high
    resistance_2 = float(recent_high)

    # Annualized volatility & Max Drawdown
    returns = close.pct_change().dropna()
    annual_vol_pct = float(returns.std() * np.sqrt(252) * 100) if len(returns) >= 10 else None
    cummax = close.cummax()
    drawdown_series = (close - cummax) / cummax * 100
    max_drawdown_pct = float(drawdown_series.min()) if len(drawdown_series) else None

    # Volume trend
    avg_vol_20 = float(df["volume"].tail(20).mean()) if len(df) >= 20 else float(df["volume"].mean())
    last_vol = float(df["volume"].iloc[-1])
    vol_ratio = (last_vol / avg_vol_20) if avg_vol_20 > 0 else None

    # Historical period returns
    def _period_return(bars: int) -> Optional[float]:
        if len(close) > bars:
            prev = float(close.iloc[-bars - 1])
            return round(((last_price - prev) / prev) * 100, 2) if prev > 0 else None
        return None

    last = df.iloc[-1]
    prev_bar = df.iloc[-2] if len(df) >= 2 else last

    # Trend regime summary
    sma20 = _r(last["sma_20"])
    sma50 = _r(last["sma_50"])
    sma100 = _r(last["sma_100"])
    sma200 = _r(last["sma_200"])

    ma_bull_count = sum(
        1 for ma in (sma20, sma50, sma100, sma200) if ma is not None and last_price > ma
    )
    ma_available_count = sum(1 for ma in (sma20, sma50, sma100, sma200) if ma is not None)

    if ma_available_count > 0:
        if ma_bull_count == ma_available_count:
            trend = "Strong Uptrend"
        elif ma_bull_count >= ma_available_count * 0.6:
            trend = "Bullish"
        elif ma_bull_count == 0:
            trend = "Strong Downtrend"
        elif ma_bull_count <= ma_available_count * 0.4:
            trend = "Bearish"
        else:
            trend = "Sideways / Consolidation"
    else:
        trend = "Insufficient Data"

    # Compact chart series (last 180 sessions max for crisp rendering)
    chart_df = df.tail(180)
    chart_series = []
    for _, row in chart_df.iterrows():
        chart_series.append(
            {
                "date": row["date"],
                "open": _r(row["open"]),
                "high": _r(row["high"]),
                "low": _r(row["low"]),
                "close": _r(row["close"]),
                "volume": int(row["volume"]),
                "sma_20": _r(row["sma_20"]),
                "sma_50": _r(row["sma_50"]),
                "sma_200": _r(row["sma_200"]),
                "rsi_14": _r(row["rsi_14"]),
                "macd": _r(row["macd"]),
                "macd_signal": _r(row["macd_signal"]),
                "macd_hist": _r(row["macd_hist"]),
            }
        )

    rsi_val = _r(last["rsi_14"])
    macd_val = _r(last["macd"])
    macd_sig = _r(last["macd_signal"])
    macd_hist = _r(last["macd_hist"])
    prev_macd_hist = _r(prev_bar["macd_hist"])

    if macd_val is not None and macd_sig is not None:
        if macd_val > macd_sig and (prev_macd_hist is not None and macd_hist > prev_macd_hist):
            macd_signal_label = "Bullish Strengthening"
        elif macd_val > macd_sig:
            macd_signal_label = "Bullish Crossover"
        elif macd_val < macd_sig and (prev_macd_hist is not None and macd_hist < prev_macd_hist):
            macd_signal_label = "Bearish Strengthening"
        else:
            macd_signal_label = "Bearish"
    else:
        macd_signal_label = "Neutral"

    rsi_label = (
        "Overbought (>70)"
        if rsi_val is not None and rsi_val >= 70
        else "Oversold (<30)"
        if rsi_val is not None and rsi_val <= 30
        else "Bullish Zone (55–70)"
        if rsi_val is not None and rsi_val >= 55
        else "Weak Zone (30–45)"
        if rsi_val is not None and rsi_val <= 45
        else "Neutral (45–55)"
    )

    return {
        "available": True,
        "trend": trend,
        "indicators": {
            "rsi_14": rsi_val,
            "rsi_label": rsi_label,
            "macd": macd_val,
            "macd_signal": macd_sig,
            "macd_histogram": macd_hist,
            "macd_label": macd_signal_label,
            "sma_20": sma20,
            "sma_50": sma50,
            "sma_100": sma100,
            "sma_200": sma200,
            "ema_20": _r(last["ema_20"]),
            "ema_50": _r(last["ema_50"]),
            "atr_14": _r(last["atr_14"]),
            "bb_upper": _r(last["bb_upper"]),
            "bb_lower": _r(last["bb_lower"]),
            "pivot_point": _r(pivot),
            "support_1": _r(support_1),
            "support_2": _r(support_2),
            "resistance_1": _r(resistance_1),
            "resistance_2": _r(resistance_2),
            "annual_volatility_pct": _r(annual_vol_pct),
            "max_drawdown_pct": _r(max_drawdown_pct),
            "avg_volume_20d": int(avg_vol_20) if avg_vol_20 else None,
            "volume_ratio": _r(vol_ratio),
            "return_1m_pct": _period_return(21),
            "return_3m_pct": _period_return(63),
            "return_6m_pct": _period_return(126),
            "return_1y_pct": _period_return(245),
        },
        "chart_series": chart_series,
    }


def compute_nav_metrics(
    nav_history: list[dict[str, Any]],
    benchmark_history: Optional[list[dict[str, Any]]] = None,
    risk_free_rate_pct: float = 6.5,  # Approx India 91-day T-bill yield
) -> dict[str, Any]:
    """Compute CAGR (1Y/3Y/5Y), Std Dev, Sharpe Ratio, Max Drawdown, Beta, and consistency for mutual funds."""
    if not nav_history or len(nav_history) < 20:
        return {"available": False}

    df = pd.DataFrame(nav_history).copy()
    df["dt"] = pd.to_datetime(df["date"])
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna(subset=["nav"]).sort_values("dt").reset_index(drop=True)

    latest_dt = df["dt"].iloc[-1]
    latest_nav = float(df["nav"].iloc[-1])

    def _cagr(years: int) -> Optional[float]:
        target_dt = latest_dt - pd.Timedelta(days=int(365.25 * years))
        past = df[df["dt"] <= target_dt]
        if past.empty:
            return None
        old_nav = float(past["nav"].iloc[-1])
        old_dt = past["dt"].iloc[-1]
        actual_years = max((latest_dt - old_dt).days / 365.25, 0.5)
        if old_nav <= 0:
            return None
        return round(((latest_nav / old_nav) ** (1 / actual_years) - 1) * 100, 2)

    def _abs_return_days(days: int) -> Optional[float]:
        target_dt = latest_dt - pd.Timedelta(days=days)
        past = df[df["dt"] <= target_dt]
        if past.empty:
            return None
        old_nav = float(past["nav"].iloc[-1])
        return round(((latest_nav - old_nav) / old_nav) * 100, 2) if old_nav > 0 else None

    # Use last 3 years (or all available) for risk metrics
    three_yr_cutoff = latest_dt - pd.Timedelta(days=int(365.25 * 3))
    risk_df = df[df["dt"] >= three_yr_cutoff].copy()
    if len(risk_df) < 60:
        risk_df = df.copy()
    risk_df["ret"] = risk_df["nav"].pct_change()
    daily_rets = risk_df["ret"].dropna()

    annual_return_est = float(daily_rets.mean() * 252 * 100) if len(daily_rets) else 0.0
    std_dev_pct = float(daily_rets.std() * np.sqrt(252) * 100) if len(daily_rets) >= 20 else None
    sharpe = (
        round((annual_return_est - risk_free_rate_pct) / std_dev_pct, 2)
        if std_dev_pct and std_dev_pct > 0
        else None
    )

    cummax = risk_df["nav"].cummax()
    max_drawdown_pct = float(((risk_df["nav"] - cummax) / cummax * 100).min())

    # Rolling 1Y consistency: % of rolling 252-day windows with positive return
    consistency_pct = None
    if len(df) >= 300:
        rolling_1y = df["nav"].pct_change(periods=245).dropna()
        if len(rolling_1y) > 0:
            consistency_pct = round(float((rolling_1y > 0).mean() * 100), 1)

    # Beta vs benchmark (aligned by date)
    beta = None
    benchmark_1y_pct = None
    if benchmark_history and len(benchmark_history) > 30:
        bdf = pd.DataFrame(benchmark_history).copy()
        bdf["dt"] = pd.to_datetime(bdf["date"])
        bdf["close"] = pd.to_numeric(bdf["close"], errors="coerce")
        bdf = bdf.dropna(subset=["close"]).sort_values("dt")
        merged = pd.merge(
            df[["dt", "nav"]],
            bdf[["dt", "close"]],
            on="dt",
            how="inner",
        )
        if len(merged) >= 60:
            merged["f_ret"] = merged["nav"].pct_change()
            merged["b_ret"] = merged["close"].pct_change()
            merged = merged.dropna()
            b_var = float(np.var(merged["b_ret"]))
            if b_var > 0:
                cov = float(np.cov(merged["f_ret"], merged["b_ret"])[0, 1])
                beta = round(cov / b_var, 2)
        if len(bdf) > 200:
            b_last = float(bdf["close"].iloc[-1])
            b_old = float(bdf["close"].iloc[0])
            benchmark_1y_pct = round(((b_last - b_old) / b_old) * 100, 2) if b_old > 0 else None

    return {
        "available": True,
        "return_6m_pct": _abs_return_days(182),
        "return_1y_pct": _cagr(1),
        "return_3y_cagr_pct": _cagr(3),
        "return_5y_cagr_pct": _cagr(5),
        "std_dev_pct": _r(std_dev_pct),
        "sharpe_ratio": sharpe,
        "beta": beta,
        "max_drawdown_pct": _r(max_drawdown_pct),
        "consistency_positive_1y_pct": consistency_pct,
        "benchmark_1y_pct": benchmark_1y_pct,
        "risk_free_rate_assumed_pct": risk_free_rate_pct,
        "inception_date": df["date"].iloc[0],
        "data_points": len(df),
    }
