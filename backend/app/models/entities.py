from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    password_hash = Column(String(512), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    profile = relationship("InvestorProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    stock_holdings = relationship("StockHolding", back_populates="user", cascade="all, delete-orphan")
    mf_holdings = relationship("MutualFundHolding", back_populates="user", cascade="all, delete-orphan")
    watchlist = relationship("WatchlistItem", back_populates="user", cascade="all, delete-orphan")
    dividends = relationship("DividendRecord", back_populates="user", cascade="all, delete-orphan")
    sips = relationship("SIPPlan", back_populates="user", cascade="all, delete-orphan")
    alerts = relationship("AlertRule", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class InvestorProfile(Base):
    __tablename__ = "investor_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    available_balance = Column(Float, default=0.0)
    monthly_income = Column(Float, default=0.0)
    monthly_expenses = Column(Float, default=0.0)
    emergency_savings = Column(Float, default=0.0)
    risk_tolerance = Column(String(32), default="moderate")  # conservative | moderate | aggressive
    investment_horizon_years = Column(Integer, default=5)
    investment_objective = Column(String(64), default="wealth_creation")
    max_single_stock_pct = Column(Float, default=15.0)
    max_sector_pct = Column(Float, default=30.0)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="profile")


class StockHolding(Base):
    __tablename__ = "stock_holdings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    symbol = Column(String(32), index=True, nullable=False)  # e.g., RELIANCE.NS
    company_name = Column(String(255), nullable=False)
    exchange = Column(String(16), default="NSE")
    sector = Column(String(128), default="Diversified")
    quantity = Column(Float, nullable=False)
    avg_buy_price = Column(Float, nullable=False)
    purchase_date = Column(Date, nullable=False)
    stop_loss = Column(Float, nullable=True)
    target_price = Column(Float, nullable=True)
    brokerage_paid = Column(Float, default=0.0)
    notes = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="stock_holdings")


class MutualFundHolding(Base):
    __tablename__ = "mutual_fund_holdings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    scheme_code = Column(String(32), index=True, nullable=False)  # AMFI scheme code
    scheme_name = Column(String(512), nullable=False)
    category = Column(String(128), default="Equity")
    units = Column(Float, nullable=False)
    avg_nav = Column(Float, nullable=False)
    purchase_date = Column(Date, nullable=False)
    investment_type = Column(String(16), default="lumpsum")  # lumpsum | sip
    notes = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="mf_holdings")


class DividendRecord(Base):
    __tablename__ = "dividend_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    symbol = Column(String(32), nullable=False)
    amount = Column(Float, nullable=False)
    ex_date = Column(Date, nullable=False)
    notes = Column(String(255), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="dividends")


class SIPPlan(Base):
    __tablename__ = "sip_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    scheme_code = Column(String(32), nullable=False)
    scheme_name = Column(String(512), nullable=False)
    monthly_amount = Column(Float, nullable=False)
    sip_day = Column(Integer, default=5)  # 1-28
    start_date = Column(Date, nullable=False)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="sips")


class WatchlistItem(Base):
    __tablename__ = "watchlist_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    asset_type = Column(String(16), default="stock")  # stock | mf
    symbol = Column(String(64), nullable=False)
    name = Column(String(255), nullable=False)
    target_buy_price = Column(Float, nullable=True)
    notes = Column(String(255), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="watchlist")


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    asset_type = Column(String(16), default="stock")  # stock | mf | portfolio
    symbol = Column(String(64), nullable=False)
    rule_type = Column(String(32), nullable=False)  # price_below | price_above | stop_loss | target_hit | sip_reminder | risk_breach
    threshold_value = Column(Float, nullable=True)
    channel = Column(String(16), default="in_app")  # in_app | email | both
    enabled = Column(Boolean, default=True)
    last_triggered_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="alerts")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(16), default="info")  # info | success | warning | danger
    category = Column(String(32), default="market")  # buy_signal | sell_signal | stop_loss | target | market | mf | risk | sip
    symbol = Column(String(64), nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="notifications")


class RecommendationAudit(Base):
    """Immutable audit trail of every recommendation and the exact data snapshot used."""
    __tablename__ = "recommendation_audit"

    id = Column(Integer, primary_key=True, index=True)
    asset_type = Column(String(16), nullable=False)  # stock | mf | portfolio
    symbol = Column(String(64), index=True, nullable=False)
    recommendation = Column(String(32), nullable=False)
    confidence_level = Column(String(16), nullable=False)
    reference_price = Column(Float, nullable=True)
    data_source = Column(String(128), nullable=False)
    data_status = Column(String(32), nullable=False)
    data_timestamp = Column(String(64), nullable=True)
    evidence_json = Column(JSON, nullable=False, default=dict)
    risk_summary = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class DailyReport(Base):
    __tablename__ = "daily_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    report_date = Column(String(32), index=True, nullable=False)
    payload_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
