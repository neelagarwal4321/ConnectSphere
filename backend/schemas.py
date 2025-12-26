from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ContactIn(BaseModel):
    name: str
    email: Optional[str] = None
    headline: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    notes: Optional[str] = None


class ContactImportRequest(BaseModel):
    user_id: int
    contacts: List[ContactIn]


class CampaignCreate(BaseModel):
    user_id: int
    name: str
    goal_text: str


class CampaignOut(BaseModel):
    id: int
    user_id: int
    name: str
    goal_text: str
    created_at: datetime

    class Config:
        from_attributes = True


class OpportunityOut(BaseModel):
    contact_id: int
    contact_name: str
    score: float
    reasons: list[str]


class OutreachGenerateRequest(BaseModel):
    user_id: int
    contact_id: int
    campaign_id: int
    tone: Optional[str] = "friendly"


class OutreachVariantOut(BaseModel):
    subject: str
    body: str
    style: str


class OutreachPlanOut(BaseModel):
    primary_variant: OutreachVariantOut
    alternate_variant: OutreachVariantOut
    confidence: float


class EventRecommendRequest(BaseModel):
    user_id: int
    start: datetime
    end: datetime
    top_k: int = 5


class EventOut(BaseModel):
    id: str
    title: str
    description: str
    location: str
    expected_value: float
