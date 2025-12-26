"""
Unit tests for Profile Parsing Agent
"""

import pytest
from datetime import datetime, timedelta
from agents.profile_parsing import ProfileParsingAgent
from agents.models import AgentState


class TestProfileParsingAgent:
    
    @pytest.fixture
    def agent(self):
        return ProfileParsingAgent()
    
    @pytest.fixture
    def sample_contacts(self):
        return [
            {
                'id': 'c1',
                'name': 'John Doe',
                'email': 'john@example.com',
                'headline': 'Senior Software Engineer with expertise in Python and Machine Learning',
                'company': 'Tech Corp',
                'location': 'San Francisco',
                'mutual_connections': ['m1', 'm2'],
                'last_interaction': datetime.now() - timedelta(days=15),
                'sources': ['linkedin', 'email']
            },
            {
                'id': 'c2',
                'name': 'Jane Smith',
                'email': 'jane@example.com',
                'headline': 'Product Manager at Startup Inc',
                'company': 'Startup Inc',
                'mutual_connections': [],
                'sources': ['manual']
            }
        ]
    
    def test_normalize_name(self, agent):
        assert agent.normalize_name("  John  Doe  ") == "john doe"
        assert agent.normalize_name("JANE SMITH") == "jane smith"
    
    def test_normalize_email(self, agent):
        assert agent.normalize_email("  John@Example.COM  ") == "john@example.com"
    
    def test_deduplicate_exact_email(self, agent):
        contacts = [
            {'name': 'John Doe', 'email': 'john@example.com'},
            {'name': 'J. Doe', 'email': 'john@example.com'}  # Duplicate
        ]
        unique = agent.deduplicate_contacts(contacts)
        assert len(unique) == 1
    
    def test_deduplicate_fuzzy_name(self, agent):
        contacts = [
            {'name': 'John Doe', 'email': 'john1@example.com'},
            {'name': 'John  Doe', 'email': 'john2@example.com'},  # Same name, different email
        ]
        unique = agent.deduplicate_contacts(contacts)
        assert len(unique) == 1  # Should catch fuzzy match
    
    def test_extract_skills_from_headline(self, agent):
        headline = "Software Engineer skilled in Python, Machine Learning, and React"
        skills = agent.extract_skills(headline)
        
        assert 'python' in skills
        assert 'machine learning' in skills
        assert 'react' in skills
    
    def test_compute_strength_score(self, agent):
        # Contact with many positive signals
        strong_contact = {
            'mutual_connections': ['m1', 'm2', 'm3'],
            'last_interaction': datetime.now() - timedelta(days=10),
            'sources': ['linkedin', 'github'],
            'company': 'Tech Corp',
            'headline': 'Engineer',
            'location': 'SF',
            'skills': ['python']
        }
        score = agent.compute_strength_score(strong_contact)
        assert score > 0.6
        
        # Contact with weak signals
        weak_contact = {
            'mutual_connections': [],
            'sources': ['manual']
        }
        score = agent.compute_strength_score(weak_contact)
        assert score < 0.3
    
    def test_agent_execution(self, agent, sample_contacts):
        state = AgentState(
            user_id='u1',
            campaign_id=None,
            campaign_goal=None,
            raw_contacts=sample_contacts,
            contacts=[],
            embeddings_computed=False,
            graph_built=False,
            ranked_opportunities=[],
            selected_contact_id=None,
            retrieved_context={},
            outreach_drafts=[],
            next_action='parse_profiles',
            errors=[],
            timestamp=datetime.now()
        )
        
        result = agent(state)
        
        # Check results
        assert len(result['contacts']) == 2
        assert result['next_action'] == 'generate_embeddings'
        assert len(result['errors']) == 0
        
        # Check first contact
        contact1 = result['contacts'][0]
        assert contact1.name == 'John Doe'
        assert len(contact1.skills) > 0
        assert contact1.strength_score > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])