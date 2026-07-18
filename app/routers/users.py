"""User registration and lookup endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Policy, User
from app.schemas import PolicyOut, UserCreate, UserOut

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserOut, status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db)) -> User:
    """Registers a new policyholder."""
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(name=payload.name, email=payload.email, phone=payload.phone)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)) -> User:
    """Fetches a single user by id."""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/{user_id}/policies", response_model=list[PolicyOut])
def list_policies(user_id: int, db: Session = Depends(get_db)) -> list[Policy]:
    """Lists the policies on file for a user."""
    if not db.get(User, user_id):
        raise HTTPException(status_code=404, detail="User not found")
    return db.query(Policy).filter(Policy.user_id == user_id).all()
