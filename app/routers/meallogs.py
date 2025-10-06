from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..db import get_db
from ..models.meallog import MealLog
from ..models.user import User
from ..models.meal import Meal
from ..schemas.meallog import MealLogCreate, MealLogRead


router = APIRouter()


@router.post("/", response_model=MealLogRead, status_code=status.HTTP_201_CREATED)
def create_meallog(payload: MealLogCreate, db: Session = Depends(get_db)):
    user = db.get(User, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.meal_id is not None and not db.get(Meal, payload.meal_id):
        raise HTTPException(status_code=404, detail="Meal not found")
    meallog = MealLog(**payload.model_dump())
    db.add(meallog)
    db.commit()
    db.refresh(meallog)
    return meallog


@router.get("/", response_model=list[MealLogRead])
def list_meallogs(db: Session = Depends(get_db)):
    return db.query(MealLog).order_by(MealLog.created_at.desc()).all()


@router.get("/user/{user_id}", response_model=list[MealLogRead])
def list_user_meallogs(user_id: int, db: Session = Depends(get_db)):
    return (
        db.query(MealLog)
        .filter(MealLog.user_id == user_id)
        .order_by(MealLog.created_at.desc())
        .all()
    )


