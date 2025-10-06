from pydantic import BaseModel, EmailStr
from typing import Optional


class UserBase(BaseModel):
    name: str
    disease: str
    goal: Optional[str] = None
    email: Optional[EmailStr] = None
    preferences: Optional[dict] = None


class UserCreate(UserBase):
    pass


class UserRead(UserBase):
    id: int

    class Config:
        from_attributes = True

