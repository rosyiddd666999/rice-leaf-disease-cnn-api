from typing import Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class PredictionForm(BaseModel):
    google_id: str = Field(min_length=1, max_length=255)
    email: EmailStr
    name: str = Field(min_length=1, max_length=255)
    alamat: Optional[str] = Field(default=None, max_length=500)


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
    created_at: str


class HealthResponse(BaseModel):
    status: str
    checks: Optional[Dict[str, bool]] = None
