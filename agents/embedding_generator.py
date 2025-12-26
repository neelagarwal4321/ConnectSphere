"""
Embedding Generator Agent - Creates semantic vectors for contacts
"""

import logging
from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer

from .models import Contact, AgentState

logger = logging.getLogger(__name__)


class EmbeddingGeneratorAgent:
    """
    Generates semantic embeddings for contacts and user goals.
    
    Uses sentence-transformers to create dense vector representations
    for semantic search and similarity matching.
    """
    
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.dimension = 384  # Model output dimension
    
    def create_contact_text(self, contact: Contact) -> str:
        """Create rich text representation of contact for embedding"""
        parts = [
            contact.name,
            contact.headline or '',
            contact.company or '',
            ', '.join(contact.skills),
            contact.notes or ''
        ]
        return ' '.join([p for p in parts if p]).strip()
    
    def generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for list of texts"""
        return self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
    
    def __call__(self, state: AgentState) -> AgentState:
        """Generate embeddings for all contacts and campaign goal"""
        logger.info("🧠 Embedding Generator Agent: Starting...")
        
        try:
            contacts = state['contacts']
            
            # Generate contact texts
            contact_texts = [self.create_contact_text(c) for c in contacts]
            
            # Generate embeddings
            logger.info(f"Generating embeddings for {len(contacts)} contacts...")
            contact_embeddings = self.generate_embeddings(contact_texts)
            
            # Attach embeddings to contacts
            for contact, embedding in zip(contacts, contact_embeddings):
                contact.embedding = embedding
            
            # Generate goal embedding if present
            goal_embedding = None
            if state.get('campaign_goal'):
                goal_embedding = self.generate_embeddings([state['campaign_goal']])[0]
            
            logger.info(f"✅ Generated {len(contact_embeddings)} embeddings")
            
            return {
                **state,
                'contacts': contacts,
                'embeddings_computed': True,
                'retrieved_context': {
                    **state.get('retrieved_context', {}),
                    'goal_embedding': goal_embedding
                },
                'next_action': 'build_graph'
            }
            
        except Exception as e:
            logger.error(f"❌ Embedding Generator Agent failed: {e}")
            return {
                **state,
                'embeddings_computed': False,
                'next_action': 'error',
                'errors': state.get('errors', []) + [f"EmbeddingGeneratorAgent: {str(e)}"]
            }