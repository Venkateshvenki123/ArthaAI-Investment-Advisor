from datetime import date, datetime
from typing import Any, List, Optional
from pydantic import BaseModel, Field


# --- Auth & Profile ---
class UserRegister(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: str
    password: str


class InvestorProfileUpdate(BaseModel):
    available_balance: Optional[float] = Field(None, ge=0)
    monthly_income: Optional[float] = Field(None, ge=0)
    monthly_expenses: Optional[float] = Field(None, ge=0)
    emergency_savings: Optional[float] = Field(None, ge=0)
    risk_tolerance: Optional[str] = Field(None, pattern="^(conservative|moderate|aggressive)$")
    investment_horizon_years: Optional[int] = Field(None, ge=1, le=50)
    investment_objective: Optional[str] = None
    max_single_stock_pct: Optional[float] = Field(None, ge=2, le=50)
    max_sector_pct: Optional[float] = Field(None, ge=10, le=80)


# --- Portfolio ---
class StockHoldingCreate(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=32)
    company_name: Optional[str] = None
    exchange: str = "NSE"
    sector: Optional[str] = None
    quantity: float = Field(..., gt=0)
    avg_buy_price: float = Field(..., gt=0)
    purchase_date: date
    stop_loss: Optional[float] = Field(None, gt=0)
    target_price: Optional[float] = Field(None, gt=0)
    brokerage_paid: float = Field(0.0, ge=0)
    notes: str = ""


class StockHoldingUpdate(BaseModel):
    quantity: Optional[float] = Field(None, gt=0)
    avg_buy_price: Optional[float] = Field(None, gt=0)
    stop_loss: Optional[float] = Field(None, gt=0)
    target_price: Optional[float] = Field(None, gt=0)
    brokerage_paid: Optional[float] = Field(None, ge=0)
    notes: Optional[str] = None


class MFHoldingCreate(BaseModel):
    scheme_code: str = Field(..., min_length=1, max_length=32)
    scheme_name: Optional[str] = None
    category: Optional[str] = None
    units: float = Field(..., gt=0)
    avg_nav: float = Field(..., gt=0)
    purchase_date: date
    investment_type: str = Field("lumpsum", pattern="^(lumpsum|sip)$")
    notes: str = ""


class DividendCreate(BaseModel):
    symbol: str
    amount: float = Field(..., gt=0)
    ex_date: date
    notes: str = ""


class SIPPlanCreate(BaseModel):
    scheme_code: str
    scheme_name: Optional[str] = None
    monthly_amount: float = Field(..., gt=0)
    sip_day: int = Field(5, ge=1, le=28)
    start_date: date


class WatchlistCreate(BaseModel):
    asset_type: str = Field("stock", pattern="^(stock|mf)$")
    symbol: str
    name: str
    target_buy_price: Optional[float] = Field(None, gt=0)
    notes: str = ""


class AlertRuleCreate(BaseModel):
    asset_type: str = Field("stock", pattern="^(stock|mf|portfolio)$")
    symbol: str
    rule_type: str = Field(
        ...,
        pattern="^(price_below|price_above|stop_loss|target_hit|sip_reminder|risk_breach)$",
    )
    threshold_value: Optional[float] = None
    channel: str = Field("in_app", pattern="^(in_app|email|both)$")


# --- Calculators ---
class InvestmentCalculatorRequest(BaseModel):
    available_capital: float = Field(..., ge=0)
    monthly_income: float = Field(..., ge=0)
    monthly_expenses: float = Field(..., ge=0)
    existing_investments: float = Field(0, ge=0)
    emergency_savings: float = Field(0, ge=0)
    investment_duration_years: int = Field(..., ge=1, le=50)
    risk_tolerance: str = Field(..., pattern="^(conservative|moderate|aggressive)$")
    investment_objective: str = Field(
        "wealth_creation",
        pattern="^(capital_preservation|income|balanced_growth|wealth_creation|retirement|tax_saving)$",
    )
    includes_borrowed_money: bool = False


class SIPCalculatorRequest(BaseModel):
    monthly_sip: float = Field(..., gt=0)
    expected_annual_return_pct: float = Field(..., ge=1, le=30)
    duration_years: int = Field(..., ge=1, le=50)
    step_up_pct: float = Field(0.0, ge=0, le=25)
    # Optional user budget fields for personalized SIP recommendation
    monthly_income: Optional[float] = Field(None, ge=0)
    monthly_expenses: Optional[float] = Field(None, ge=0)
    risk_tolerance: Optional[str] = Field(None, pattern="^(conservative|moderate|aggressive)$")


class CompareStocksRequest(BaseModel):
    symbols: List[str] = Field(..., min_length=2, max_length=5)


class CompareFundsRequest(BaseModel):
    scheme_codes: List[str] = Field(..., min_length=2, max_length=4)


class AIQuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
    symbol: Optional[str] = None
    context: Optional[dict[str, Any]] = None
