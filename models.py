from typing import Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class PredictionForm(BaseModel):
    google_id: str = Field(min_length=1, max_length=255)
    email: EmailStr
    name: str = Field(min_length=1, max_length=255)
    alamat: Optional[str] = Field(default=None, max_length=500)
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class AuthForm(BaseModel):
    google_id: str = Field(min_length=1, max_length=255)
    email: EmailStr
    name: str = Field(min_length=1, max_length=255)


class ProfileUpdateForm(BaseModel):
    google_id: str = Field(min_length=1, max_length=255)
    alamat: Optional[str] = Field(default=None, max_length=500)
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class PredictionResponse(BaseModel):
    predicted_class: str
    confidence: float
    all_probabilities: Dict[str, float]
    feedback: Optional[str] = None
    image_url: Optional[str] = None


class HistoryItem(BaseModel):
    id: int
    user_id: int
    user_name: str
    image_url: str
    predicted_class: str
    confidence: float
    feedback: str
    alamat: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    created_at: str


class ProfileResponse(BaseModel):
    id: int
    name: str
    email: str
    alamat: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class HealthResponse(BaseModel):
    status: str
    checks: Optional[Dict[str, bool]] = None
