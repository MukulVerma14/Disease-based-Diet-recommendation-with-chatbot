from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models.user import User
from ..schemas.meal import MealRead
from ..services.recommender import recommend_next_meals
from ..utils.scheduling import next_report_interval_minutes


router = APIRouter()


@router.get("/next/{user_id}", response_model=list[MealRead])
def next_recommendations(user_id: int, limit: int = 10, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    meals = recommend_next_meals(db, user, limit=limit)
    return meals


@router.get("/schedule/{user_id}")
def schedule_hint(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    minutes = next_report_interval_minutes(user.disease)
    return {"user_id": user.id, "disease": user.disease, "next_report_in_minutes": minutes}

