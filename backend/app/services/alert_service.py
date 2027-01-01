"""
Alert evaluation & notification delivery service.
Supports in-app notifications always, and optional SMTP email delivery when configured in .env.
"""

from __future__ import annotations

import logging
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import AlertRule, Notification, SIPPlan, StockHolding, User
from app.services.stock_provider import get_stock_history

logger = logging.getLogger(__name__)
settings = get_settings()


def _send_email_if_configured(to_email: str, subject: str, body: str) -> bool:
    if not settings.smtp_configured or not to_email:
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = f"[ArthaAI Alert] {subject}"
        msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=8) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("SMTP send failed: %s", exc)
        return False


def evaluate_user_alerts(db: Session, user: User) -> list[dict]:
    """Evaluate active alert rules, holding stop-loss/targets, and upcoming SIP reminders."""
    created: list[dict] = []
    now = datetime.now(timezone.utc)
    today_day = now.day

    def _emit(title: str, message: str, severity: str, category: str, symbol: str | None = None, email: bool = False):
        notif = Notification(
            user_id=user.id,
            title=title,
            message=message,
            severity=severity,
            category=category,
            symbol=symbol,
        )
        db.add(notif)
        if email:
            _send_email_if_configured(user.email, title, message)
        created.append({"title": title, "message": message, "severity": severity, "category": category, "symbol": symbol})

    # 1. Custom alert rules
    rules = db.query(AlertRule).filter(AlertRule.user_id == user.id, AlertRule.enabled.is_(True)).all()
    for rule in rules:
        if rule.asset_type == "stock" and rule.rule_type in ("price_below", "price_above", "stop_loss", "target_hit"):
            hist = get_stock_history(rule.symbol, range_str="1mo")
            price = hist.get("current_price")
            if price is None or rule.threshold_value is None:
                continue
            triggered = False
            if rule.rule_type in ("price_below", "stop_loss") and price <= rule.threshold_value:
                triggered = True
                _emit(
                    title=f"{rule.symbol} {'Stop-Loss' if rule.rule_type == 'stop_loss' else 'Price Below'} Alert",
                    message=f"{rule.symbol} is at ₹{price:,.2f} (threshold ₹{rule.threshold_value:,.2f}). Source: {hist.get('data_source')}.",
                    severity="danger" if rule.rule_type == "stop_loss" else "success",
                    category="stop_loss" if rule.rule_type == "stop_loss" else "buy_signal",
                    symbol=rule.symbol,
                    email=rule.channel in ("email", "both"),
                )
            elif rule.rule_type in ("price_above", "target_hit") and price >= rule.threshold_value:
                triggered = True
                _emit(
                    title=f"{rule.symbol} {'Target Hit' if rule.rule_type == 'target_hit' else 'Price Above'} Alert",
                    message=f"{rule.symbol} reached ₹{price:,.2f} (threshold ₹{rule.threshold_value:,.2f}).",
                    severity="success",
                    category="target" if rule.rule_type == "target_hit" else "sell_signal",
                    symbol=rule.symbol,
                    email=rule.channel in ("email", "both"),
                )
            if triggered:
                rule.last_triggered_at = now

    # 2. Holdings automatic stop-loss / target check
    holdings = db.query(StockHolding).filter(StockHolding.user_id == user.id).all()
    for h in holdings:
        if not h.stop_loss and not h.target_price:
            continue
        hist = get_stock_history(h.symbol, range_str="1mo")
        price = hist.get("current_price")
        if price is None:
            continue
        if h.stop_loss and price <= h.stop_loss:
            _emit(
                title=f"Stop-Loss Triggered: {h.symbol}",
                message=f"Last price ₹{price:,.2f} crossed your stop-loss of ₹{h.stop_loss:,.2f}. Review position immediately.",
                severity="danger",
                category="stop_loss",
                symbol=h.symbol,
            )
        if h.target_price and price >= h.target_price:
            _emit(
                title=f"Target Price Achieved: {h.symbol}",
                message=f"Last price ₹{price:,.2f} reached your target of ₹{h.target_price:,.2f}. Consider partial profit-booking.",
                severity="success",
                category="target",
                symbol=h.symbol,
            )

    # 3. SIP reminders within 2 days
    sips = db.query(SIPPlan).filter(SIPPlan.user_id == user.id, SIPPlan.active.is_(True)).all()
    for s in sips:
        days_until = (s.sip_day - today_day) % 30
        if days_until <= 2:
            _emit(
                title=f"Upcoming SIP Reminder: ₹{s.monthly_amount:,.0f}",
                message=f"{s.scheme_name} SIP due on day {s.sip_day}. Ensure bank mandate balance is funded.",
                severity="info",
                category="sip",
                symbol=s.scheme_code,
            )

    db.commit()
    return created
