from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models.entities import InvestorProfile, User
from app.schemas.api_schemas import InvestorProfileUpdate, UserLogin, UserRegister

router = APIRouter(prefix="/api/auth", tags=["Auth & Profile"])


def _serialize_user(user: User) -> dict:
    p = user.profile
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "profile": {
            "available_balance": p.available_balance if p else 0.0,
            "monthly_income": p.monthly_income if p else 0.0,
            "monthly_expenses": p.monthly_expenses if p else 0.0,
            "emergency_savings": p.emergency_savings if p else 0.0,
            "risk_tolerance": p.risk_tolerance if p else "moderate",
            "investment_horizon_years": p.investment_horizon_years if p else 5,
            "investment_objective": p.investment_objective if p else "wealth_creation",
            "max_single_stock_pct": p.max_single_stock_pct if p else 15.0,
            "max_sector_pct": p.max_sector_pct if p else 30.0,
        },
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.flush()
    profile = InvestorProfile(user_id=user.id)
    db.add(profile)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/login")
def login(payload: UserLogin, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = create_access_token(user.id, user.email)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return _serialize_user(user)


@router.put("/profile")
def update_profile(
    payload: InvestorProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = user.profile
    if profile is None:
        profile = InvestorProfile(user_id=user.id)
        db.add(profile)
        db.flush()
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(user)
    return _serialize_user(user)
