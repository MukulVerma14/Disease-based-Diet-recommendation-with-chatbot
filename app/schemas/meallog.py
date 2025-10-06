from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class MealLogBase(BaseModel):
    user_id: int
    meal_id: Optional[int] = None
    portion_size: Optional[float] = None
    notes: Optional[str] = None


class MealLogCreate(MealLogBase):
    pass


class MealLogRead(MealLogBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


