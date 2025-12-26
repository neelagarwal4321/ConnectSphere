from sqlmodel import SQLModel, Field, create_engine, Session
from typing import Optional
from datetime import datetime

sqlite_file_name = "connectsphere.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"
engine = create_engine(sqlite_url, echo=False, connect_args={"check_same_thread": False})


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: str
    headline: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Contact(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    name: str
    email: Optional[str] = None
    headline: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    strength_score: float = 0.0
    last_interaction: Optional[datetime] = None
    notes: Optional[str] = None


class Campaign(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    name: str
    goal_text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class OutreachDraft(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    contact_id: int = Field(index=True)
    campaign_id: int = Field(index=True)
    variant: str  # "short" or "long"
    subject: str
    body: str
    status: str = "draft"
    scheduled_time: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
