"""
Data models for ConnectSphere agents
"""

from typing import TypedDict, List, Dict, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import numpy as np


@dataclass
class Contact:
    """Enriched contact profile"""
    id: str
    user_id: str
    name: str
    email: str
    headline: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    skills: List[str] = field(default_factory=list)
    strength_score: float = 0.0
    last_interaction: Optional[datetime] = None
    mutual_connections: List[str] = field(default_factory=list)
    notes: Optional[str] = None
    sources: List[str] = field(default_factory=list)
    embedding: Optional[np.ndarray] = None
    raw_data: Optional[Dict] = None


@dataclass
class OpportunityScore:
    """Scored contact opportunity"""
    contact_id: str
    contact_name: str
    total_score: float
    semantic_score: float
    strength_score: float
    graph_score: float
    recency_score: float
    explanation: str
    evidence: List[str]


@dataclass
class OutreachDraft:
    """Generated outreach message"""
    contact_id: str
    variant: str  # 'short' or 'long'
    subject: str
    message: str
    evidence_snippets: List[str]
    confidence: float
    suggested_send_time: Optional[datetime] = None


class AgentState(TypedDict):
    """Shared state across all agents"""
    # Input data
    user_id: str
    campaign_id: Optional[str]
    campaign_goal: Optional[str]
    raw_contacts: List[Dict]
    
    # Processed data
    contacts: List[Contact]
    embeddings_computed: bool
    graph_built: bool
    
    # Opportunity detection
    ranked_opportunities: List[OpportunityScore]
    selected_contact_id: Optional[str]
    
    # Context & drafts
    retrieved_context: Dict[str, Any]
    outreach_drafts: List[OutreachDraft]
    
    # Control flow
    next_action: str
    errors: List[str]
    
    # Metadata
    timestamp: datetime