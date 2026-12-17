from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class LoginRequest(BaseModel):
    username: str
    password: str


class DepartmentOut(BaseModel):
    id: int
    name: str
    code: str
    description: Optional[str] = None
    sla_hours: int

    class Config:
        from_attributes = True


class DuplicateMatchOut(BaseModel):
    id: int
    petition_id: int
    matched_petition_id: int
    matched_petition_code: Optional[str] = None
    matched_petition_title: Optional[str] = None
    matched_petition_location: Optional[str] = None
    matched_petition_summary: Optional[str] = None
    similarity_score: float
    match_type: str
    reason: str
    status: str
    reviewed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ClassificationOut(BaseModel):
    detected_language: str
    language_confidence: float
    normalized_text: Optional[str] = None
    translated_text: Optional[str] = None
    predicted_department: str
    department_confidence: float
    predicted_urgency: str
    urgency_confidence: float
    urgency_explanation: str
    summary: str
    recommended_action: str
    ai_mode: str
    model_details: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class StatusHistoryOut(BaseModel):
    id: int
    old_status: Optional[str] = None
    new_status: str
    changed_by_user_id: Optional[int] = None
    reason: Optional[str] = None
    changed_at: datetime

    class Config:
        from_attributes = True


class ClerkRemarkOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    action_type: str
    remark: str
    created_at: datetime

    class Config:
        from_attributes = True


class PetitionCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    citizen_name: Optional[str] = Field(default=None, max_length=120)
    description: str = Field(..., min_length=10, max_length=10000)
    language: Optional[str] = Field(default="Auto")
    location: Optional[str] = Field(default=None, max_length=160)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    submitted_at: Optional[datetime] = None


class GroupedPetitionItem(BaseModel):
    id: int
    petition_code: str
    title: str
    citizen_name: Optional[str] = None
    original_language: str
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    distance_meters: Optional[float] = None
    submitted_at: datetime
    status: str
    urgency_level: str

    class Config:
        from_attributes = True


class PetitionListItem(BaseModel):
    id: int
    petition_code: str
    title: str
    citizen_name: Optional[str] = None
    description: str
    original_language: str
    translated_text: Optional[str] = None
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    master_ticket_id: Optional[int] = None
    total_count: int = 1
    submitted_at: datetime
    status: str
    urgency_level: str
    duplicate_status: str
    assigned_department_id: Optional[int] = None
    assigned_department_name: Optional[str] = None
    summary: Optional[str] = None
    department_confidence: Optional[float] = None
    ai_mode: Optional[str] = None
    duplicate_count: int = 0
    grouped_petitions: List[GroupedPetitionItem] = []

    class Config:
        from_attributes = True


class PetitionDetailOut(PetitionListItem):
    source_filename: Optional[str] = None
    is_synthetic: bool = False
    dataset_split: str = "live"
    classification: Optional[ClassificationOut] = None
    duplicate_matches: List[DuplicateMatchOut] = []
    status_history: List[StatusHistoryOut] = []
    remarks: List[ClerkRemarkOut] = []


class StatusUpdateRequest(BaseModel):
    status: str
    reason: Optional[str] = None


class DepartmentUpdateRequest(BaseModel):
    department_id: int
    notes: Optional[str] = None


class UrgencyUpdateRequest(BaseModel):
    urgency_level: str
    reason: Optional[str] = None


class RemarkCreateRequest(BaseModel):
    remark: str = Field(..., min_length=2, max_length=2000)
    action_type: str = "remark"


class DuplicateReviewRequest(BaseModel):
    status: str  # confirmed | rejected
    notes: Optional[str] = None


class AnalyzeRequest(BaseModel):
    similarity_threshold: Optional[float] = Field(default=None, ge=0.3, le=0.99)
