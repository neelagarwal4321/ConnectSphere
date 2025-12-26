"""
Profile Parsing Agent - Cleans and enriches raw contact data
"""

import logging
from typing import List, Dict
from datetime import datetime
import Levenshtein

from .models import Contact, AgentState

logger = logging.getLogger(__name__)


class ProfileParsingAgent:
    """
    Parses raw contact data into structured profiles.
    
    Responsibilities:
    - Normalize names, emails, companies
    - Deduplicate contacts using fuzzy matching
    - Extract skills from headlines/descriptions
    - Compute initial strength scores
    """
    
    def __init__(self):
        self.skill_keywords = self._load_skill_keywords()
    
    def _load_skill_keywords(self) -> Dict[str, List[str]]:
        """Load skill taxonomy for extraction"""
        return {
            'ml_ai': ['machine learning', 'deep learning', 'nlp', 'computer vision', 
                      'ai', 'pytorch', 'tensorflow', 'llm', 'gpt', 'transformers'],
            'engineering': ['python', 'java', 'javascript', 'react', 'backend', 
                           'frontend', 'devops', 'kubernetes', 'docker', 'aws'],
            'data': ['data science', 'analytics', 'sql', 'spark', 'data engineering', 
                    'etl', 'pandas', 'numpy'],
            'product': ['product management', 'product manager', 'pm', 'strategy', 
                       'roadmap', 'agile'],
            'research': ['research', 'phd', 'publications', 'papers', 'researcher', 
                        'professor']
        }
    
    def normalize_name(self, name: str) -> str:
        """Normalize name for deduplication"""
        return ' '.join(name.lower().strip().split())
    
    def normalize_email(self, email: str) -> str:
        """Normalize email"""
        return email.lower().strip()
    
    def deduplicate_contacts(self, contacts: List[Dict]) -> List[Dict]:
        """Remove duplicate contacts using fuzzy matching"""
        unique_contacts = []
        seen_emails = set()
        seen_names = []
        
        for contact in contacts:
            email = self.normalize_email(contact.get('email', ''))
            name = self.normalize_name(contact.get('name', ''))
            
            # Check email exact match
            if email and email in seen_emails:
                logger.info(f"Duplicate email found: {email}")
                continue
            
            # Check fuzzy name match (Levenshtein distance)
            is_duplicate = False
            for seen_name in seen_names:
                distance = Levenshtein.distance(name, seen_name)
                similarity = 1 - (distance / max(len(name), len(seen_name)))
                if similarity > 0.85:  # 85% similarity threshold
                    logger.info(f"Fuzzy duplicate: {name} ≈ {seen_name}")
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_contacts.append(contact)
                if email:
                    seen_emails.add(email)
                seen_names.append(name)
        
        logger.info(f"Deduplicated: {len(contacts)} → {len(unique_contacts)} contacts")
        return unique_contacts
    
    def extract_skills(self, text: str) -> List[str]:
        """Extract skills from headline/bio text"""
        if not text:
            return []
        
        text_lower = text.lower()
        extracted_skills = []
        
        for category, keywords in self.skill_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    extracted_skills.append(keyword)
        
        return list(set(extracted_skills))  # Remove duplicates
    
    def compute_strength_score(self, contact_data: Dict) -> float:
        """
        Compute initial relationship strength score (0-1).
        
        Factors:
        - Has mutual connections: +0.3
        - Recent interaction: +0.3
        - Multiple data sources: +0.2
        - Complete profile: +0.2
        """
        score = 0.0
        
        # Mutual connections boost
        mutuals = contact_data.get('mutual_connections', [])
        if mutuals:
            score += min(0.3, len(mutuals) * 0.05)
        
        # Recency boost
        last_interaction = contact_data.get('last_interaction')
        if last_interaction:
            days_ago = (datetime.now() - last_interaction).days
            if days_ago < 30:
                score += 0.3
            elif days_ago < 90:
                score += 0.2
            elif days_ago < 180:
                score += 0.1
        
        # Multiple sources boost
        sources = contact_data.get('sources', [])
        if len(sources) > 1:
            score += 0.2
        
        # Profile completeness boost
        completeness = sum([
            bool(contact_data.get('company')),
            bool(contact_data.get('headline')),
            bool(contact_data.get('location')),
            bool(contact_data.get('skills'))
        ]) / 4
        score += completeness * 0.2
        
        return min(score, 1.0)
    
    def __call__(self, state: AgentState) -> AgentState:
        """Execute profile parsing"""
        logger.info("🔍 Profile Parsing Agent: Starting...")
        
        try:
            raw_contacts = state['raw_contacts']
            
            # Step 1: Deduplicate
            unique_raw = self.deduplicate_contacts(raw_contacts)
            
            # Step 2: Parse and enrich each contact
            contacts = []
            for idx, raw in enumerate(unique_raw):
                # Extract skills
                headline = raw.get('headline', '')
                notes = raw.get('notes', '')
                text = f"{headline} {notes}"
                skills = self.extract_skills(text)
                
                # Compute strength
                strength = self.compute_strength_score(raw)
                
                # Create Contact object
                contact = Contact(
                    id=raw.get('id', f"contact_{idx}"),
                    user_id=state['user_id'],
                    name=raw['name'],
                    email=self.normalize_email(raw.get('email', '')),
                    headline=headline,
                    company=raw.get('company'),
                    location=raw.get('location'),
                    skills=skills,
                    strength_score=strength,
                    last_interaction=raw.get('last_interaction'),
                    mutual_connections=raw.get('mutual_connections', []),
                    notes=notes,
                    sources=raw.get('sources', ['manual']),
                    raw_data=raw
                )
                contacts.append(contact)
            
            logger.info(f"✅ Parsed {len(contacts)} contacts successfully")
            
            return {
                **state,
                'contacts': contacts,
                'next_action': 'generate_embeddings',
                'errors': []
            }
            
        except Exception as e:
            logger.error(f"❌ Profile Parsing Agent failed: {e}")
            return {
                **state,
                'contacts': [],
                'next_action': 'error',
                'errors': state.get('errors', []) + [f"ProfileParsingAgent: {str(e)}"]
            }