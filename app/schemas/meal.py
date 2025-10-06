from pydantic import BaseModel
from typing import Optional


class MealBase(BaseModel):
    name: str
    description: Optional[str] = None
    calories: Optional[float] = None
    sugar: Optional[float] = None
    sodium: Optional[float] = None
    protein: Optional[float] = None
    fat: Optional[float] = None
    carbs: Optional[float] = None
    fiber: Optional[float] = None
    cholesterol: Optional[float] = None


class MealCreate(MealBase):
    pass


class MealRead(MealBase):
    id: int

    class Config:
        from_attributes = True

