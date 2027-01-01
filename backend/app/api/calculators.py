from fastapi import APIRouter
from app.schemas.api_schemas import InvestmentCalculatorRequest, SIPCalculatorRequest
from app.services.calculator_engine import calculate_investment_budget, calculate_sip

router = APIRouter(prefix="/api/calculators", tags=["Calculators"])


@router.post("/investment-amount")
def investment_amount_calculator(payload: InvestmentCalculatorRequest):
    return calculate_investment_budget(payload)


@router.post("/sip")
def sip_calculator(payload: SIPCalculatorRequest):
    return calculate_sip(payload)
