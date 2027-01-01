from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.data.universe import normalize_nse_symbol
from app.models.entities import AlertRule, Notification, User
from app.schemas.api_schemas import AlertRuleCreate
from app.services.alert_service import evaluate_user_alerts

router = APIRouter(prefix="/api/alerts", tags=["Alerts & Notifications"])
settings = get_settings()


@router.get("/rules")
def list_alert_rules(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rules = db.query(AlertRule).filter(AlertRule.user_id == user.id).order_by(AlertRule.created_at.desc()).all()
    return {
        "email_delivery_configured": settings.smtp_configured,
        "rules": [
            {
                "id": r.id,
                "asset_type": r.asset_type,
                "symbol": r.symbol,
                "rule_type": r.rule_type,
                "threshold_value": r.threshold_value,
                "channel": r.channel,
                "enabled": r.enabled,
                "last_triggered_at": r.last_triggered_at.isoformat() if r.last_triggered_at else None,
            }
            for r in rules
        ],
    }


@router.post("/rules")
def create_alert_rule(payload: AlertRuleCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sym = normalize_nse_symbol(payload.symbol) if payload.asset_type == "stock" else payload.symbol.strip()
    r = AlertRule(
        user_id=user.id,
        asset_type=payload.asset_type,
        symbol=sym,
        rule_type=payload.rule_type,
        threshold_value=payload.threshold_value,
        channel=payload.channel,
        enabled=True,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return {"id": r.id, "message": "Alert rule created."}


@router.delete("/rules/{rule_id}")
def delete_alert_rule(rule_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = db.query(AlertRule).filter(AlertRule.id == rule_id, AlertRule.user_id == user.id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Alert rule not found.")
    db.delete(r)
    db.commit()
    return {"message": "Alert rule deleted."}


@router.post("/evaluate")
def run_alert_evaluation(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    triggered = evaluate_user_alerts(db, user)
    return {"triggered_count": len(triggered), "notifications": triggered}


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(60)
        .all()
    )
    unread = sum(1 for n in items if not n.is_read)
    return {
        "unread_count": unread,
        "notifications": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "severity": n.severity,
                "category": n.category,
                "symbol": n.symbol,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in items
        ],
    }


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"message": "Marked as read."}


@router.post("/notifications/read-all")
def mark_all_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read.is_(False)).update({"is_read": True})
    db.commit()
    return {"message": "All notifications marked as read."}
