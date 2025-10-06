from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ReportBase(BaseModel):
    user_id: int
    meal_id: Optional[int] = None
    blood_sugar: Optional[float] = None
    systolic_bp: Optional[float] = None
    diastolic_bp: Optional[float] = None
    weight: Optional[float] = None
    cholesterol_level: Optional[float] = None
    notes: Optional[str] = None
    on_target: Optional[bool] = None


class ReportCreate(ReportBase):
    pass


class ReportRead(ReportBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

