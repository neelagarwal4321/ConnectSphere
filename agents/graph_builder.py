"""
Graph Builder Agent - Constructs knowledge graph from contacts
"""

import logging
from typing import List
from collections import defaultdict

from .models import Contact, AgentState

logger = logging.getLogger(__name__)


class GraphBuilderAgent:
    """
    Constructs knowledge graph from contacts.
    
    Builds graph with nodes (Person, Company, Skill) and 
    edges (KNOWS, WORKS_AT, HAS_SKILL).
    
    Note: This is a simplified implementation. In production, use Neo4j.
    """
    
    def __init__(self):
        self.graph = {
            'nodes': {},
            'edges': defaultdict(list)
        }
    
    def add_person_node(self, contact: Contact):
        """Add person node to graph"""
        self.graph['nodes'][contact.id] = {
            'type': 'Person',
            'name': contact.name,
            'email': contact.email,
            'company': contact.company,
            'strength': contact.strength_score
        }
    
    def add_company_node(self, company: str):
        """Add company node"""
        if company and company not in self.graph['nodes']:
            self.graph['nodes'][company] = {
                'type': 'Company',
                'name': company
            }
    
    def add_edge(self, from_id: str, to_id: str, edge_type: str, weight: float = 1.0):
        """Add directed edge"""
        self.graph['edges'][from_id].append({
            'to': to_id,
            'type': edge_type,
            'weight': weight
        })
    
    def compute_graph_distance(self, from_id: str, to_id: str) -> float:
        """
        Compute shortest path distance between two nodes.
        Simple BFS implementation. Returns 999 if no path.
        """
        if from_id == to_id:
            return 0.0
        
        visited = set()
        queue = [(from_id, 0)]
        
        while queue:
            current, dist = queue.pop(0)
            if current == to_id:
                return dist
            
            if current in visited:
                continue
            visited.add(current)
            
            for edge in self.graph['edges'].get(current, []):
                if edge['to'] not in visited:
                    queue.append((edge['to'], dist + 1))
        
        return 999.0  # No path found
    
    def __call__(self, state: AgentState) -> AgentState:
        """Build knowledge graph"""
        logger.info("🕸️  Graph Builder Agent: Starting...")
        
        try:
            contacts = state['contacts']
            user_id = state['user_id']
            
            # Add user node
            self.graph['nodes'][user_id] = {'type': 'User', 'name': 'User'}
            
            # Add contact nodes and relationships
            companies = set()
            for contact in contacts:
                # Add person node
                self.add_person_node(contact)
                
                # User knows contact
                self.add_edge(user_id, contact.id, 'KNOWS', weight=contact.strength_score)
                
                # Contact works at company
                if contact.company:
                    companies.add(contact.company)
                    self.add_company_node(contact.company)
                    self.add_edge(contact.id, contact.company, 'WORKS_AT')
                
                # Mutual connections
                for mutual_id in contact.mutual_connections:
                    if mutual_id in self.graph['nodes']:
                        self.add_edge(contact.id, mutual_id, 'KNOWS')
            
            logger.info(f"✅ Built graph: {len(self.graph['nodes'])} nodes, " +
                       f"{sum(len(e) for e in self.graph['edges'].values())} edges")
            logger.info(f"   Companies: {len(companies)}")
            
            return {
                **state,
                'graph_built': True,
                'retrieved_context': {
                    **state.get('retrieved_context', {}),
                    'graph': self.graph
                },
                'next_action': 'detect_opportunities'
            }
            
        except Exception as e:
            logger.error(f"❌ Graph Builder Agent failed: {e}")
            return {
                **state,
                'graph_built': False,
                'next_action': 'error',
                'errors': state.get('errors', []) + [f"GraphBuilderAgent: {str(e)}"]
            }