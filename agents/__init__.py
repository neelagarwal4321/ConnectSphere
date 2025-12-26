"""
ConnectSphere Agents Package
"""

from .models import Contact, OpportunityScore, OutreachDraft, AgentState
from .graph_builder import GraphBuilderAgent
from .opportunity_detection import OpportunityDetectionAgent
from .context_retrieval import ContextRetrievalAgent
from .outreach_generation import OutreachGenerationAgent

__all__ = [
    'Contact',
    'OpportunityScore',
    'OutreachDraft',
    'AgentState',
    'GraphBuilderAgent',
    'OpportunityDetectionAgent',
    'ContextRetrievalAgent',
    'OutreachGenerationAgent',
]

__version__ = '0.1.0'
