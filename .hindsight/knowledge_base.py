#!/usr/bin/env python3
"""
Hindsight Knowledge Base - Keyword-Based Search

A lightweight knowledge base system that stores knowledge items
associated with projects and enables searching by keywords and tags.
Uses only built-in Python modules - no external dependencies required.
"""

import json
import os
import math
from datetime import datetime
from collections import defaultdict


class KnowledgeBase:
    """
    Lightweight knowledge base storing items with tags and full-text search.
    No vector dependencies needed - uses keyword matching.
    """
    
    def __init__(self, kb_path=None):
        self.kb_path = kb_path or os.path.join(os.getcwd(), '.hindsight', 'knowledge_base.json')
        self.items = []
        self.tag_index = defaultdict(list)  # tag -> [item_ids]
        self.load()
    
    def load(self):
        """Load knowledge base from disk."""
        if os.path.exists(self.kb_path):
            try:
                with open(self.kb_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.items = data.get('items', [])
                # Build tag index
                self.tag_index = defaultdict(list)
                for item in self.items:
                    for tag in item.get('tags', []):
                        self.tag_index[tag].append(item['id'])
            except (json.JSONDecodeError, KeyError, TypeError):
                self.items = []
                self.tag_index = defaultdict(list)
        else:
            self.items = []
            self.tag_index = defaultdict(list)
    
    def save(self):
        """Save knowledge base to disk."""
        os.makedirs(os.path.dirname(self.kb_path), exist_ok=True)
        with open(self.kb_path, 'w', encoding='utf-8') as f:
            json.dump({'items': self.items}, f, indent=2, ensure_ascii=False)
    
    def add_knowledge(self, project_name, title, content, tags=None, description=""):
        """Add a knowledge item associated with a project."""
        item_id = len(self.items)
        
        item = {
            'id': item_id,
            'project': project_name,
            'title': title,
            'content': content,
            'description': description,
            'tags': tags if tags else [],
            'created': datetime.now().isoformat(),
            'status': 'active'
        }
        
        self.items.append(item)
        
        # Update tag index
        if tags:
            for tag in tags:
                self.tag_index[tag].append(item_id)
        
        self.save()
        return item_id
    
    def search_by_keywords(self, query, min_matches=1, limit=10):
        """
        Search knowledge items by keyword matching against title and content.
        Returns items ranked by number of matching keywords.
        """
        if not self.items:
            return []
        
        query_words = set(query.lower().split())
        if not query_words:
            return []
        
        scores = []
        for item in self.items:
            if item['status'] != 'active':
                continue
            
            # Score against title
            title_words = set(item['title'].lower().split())
            # Score against content/description
            content_words = set((item.get('description', '') + ' ' + item.get('content', '')).lower().split())
            
            title_matches = len(query_words & title_words)
            content_matches = len(query_words & content_words)
            
            if title_matches == 0 and content_matches == 0:
                continue
            
            # Combined score: title matches weighted higher
            score = title_matches * 2 + content_matches
            scores.append((score, item))
        
        # Sort by score (descending), then by id (for stability)
        scores.sort(key=lambda x: (-x[0], x[1]['id']))
        
        return [item for _, item in scores[:limit]]
    
    def search_by_tags(self, tags):
        """Search for knowledge items by tags - returns items matching ALL tags."""
        if not tags:
            return []
        
        # Start with items matching the first tag
        if tags[0] not in self.tag_index:
            return []
        
        matching_ids = set(self.tag_index[tags[0]])
        
        # Intersect with items matching each subsequent tag
        for tag in tags[1:]:
            if tag not in self.tag_index:
                return []
            matching_ids &= set(self.tag_index[tag])
        
        # Return matching items
        return [item for item in self.items if item['id'] in matching_ids and item['status'] == 'active']
    
    def search_by_project(self, project_name):
        """Search for knowledge items by project name."""
        return [item for item in self.items 
                if item['project'] == project_name and item['status'] == 'active']
    
    def search(self, query, project=None, min_matches=1, limit=10, by_tags=None):
        """
        Main search function - flexible search options.
        """
        # Search by tags first if specified
        if by_tags:
            results = self.search_by_tags(by_tags)
            # Filter by minimum matches if needed
            return results[:limit]
        
        # Search by keywords
        results = self.search_by_keywords(query, min_matches, limit)
        
        # If project specified, also include project items
        if project:
            project_items = self.search_by_project(project)
            # Combine and deduplicate
            seen_ids = {item['id'] for item in results}
            for item in project_items:
                if item['id'] not in seen_ids:
                    results.append(item)
        
        # Deduplicate by ID
        seen = set()
        unique = []
        for item in results:
            if item['id'] not in seen:
                seen.add(item['id'])
                unique.append(item)
        
        return unique[:limit]


# Convenience function - get standalone instance
def get_kb(kb_path=None):
    """Get a KnowledgeBase instance."""
    return KnowledgeBase(kb_path)


# Example usage
if __name__ == "__main__":
    print("Hindsight Knowledge Base")
    print("=" * 40)
    
    kb = KnowledgeBase()
    
    # Add knowledge items
    kb.add_knowledge("security", "Authentication Best Practices", 
                     "Use bcrypt for password hashing, implement rate limiting, enable MFA",
                     tags=["auth", "security", "best-practices"],
                     description="Core security authentication guidelines")
    
    kb.add_knowledge("security", "Network Security Fundamentals", 
                     "Configure firewalls, use VPN for remote access, monitor traffic",
                     tags=["network", "security", "infrastructure"],
                     description="Basic network security measures")
    
    kb.add_knowledge("playwright", "Test Automation Setup", 
                     "Install browsers, configure test fixtures, use Page Object Model",
                     tags=["testing", "playwright", "automation"],
                     description="Playwright test automation setup guide")
    
    kb.add_knowledge("playwright", "Browser Selection", 
                     "Chrome for speed, Firefox for compatibility, WebKit for lightweight",
                     tags=["browser", "playwright", "configuration"],
                     description="Choosing the right browser for your tests")
    
    kb.add_knowledge("devops", "CI/CD Pipeline", 
                     "Use GitHub Actions, cache dependencies, run security scans",
                     tags=["ci-cd", "devops", "automation"],
                     description="Continuous integration and deployment pipeline")
    
    # Search examples
    print("\n--- Search: security ---")
    results = kb.search_by_keywords("security", limit=5)
    for r in results:
        print(f"  {r['title']} ({r['project']}) - tags: {r['tags']}")
    
    print("\n--- Search: authentication ---")
    results = kb.search_by_keywords("authentication", limit=5)
    for r in results:
        print(f"  {r['title']} ({r['project']}) - tags: {r['tags']}")
    
    print("\n--- Search: browser ---")
    results = kb.search_by_keywords("browser", limit=5)
    for r in results:
        print(f"  {r['title']} ({r['project']}) - tags: {r['tags']}")
    
    print("\n--- Search by tags: [security] ---")
    results = kb.search_by_tags(["security"])
    for r in results:
        print(f"  {r['title']} ({r['project']}) - tags: {r['tags']}")
    
    print("\n--- Search by tags: [auth, security] ---")
    results = kb.search_by_tags(["auth", "security"])
    for r in results:
        print(f"  {r['title']} ({r['project']}) - tags: {r['tags']}")
    
    print("\n--- Search: n8n-automation project ---")
    results = kb.search_by_project("n8n-automation")
    for r in results:
        print(f"  {r['title']} ({r['project']}) - tags: {r['tags']}")
    
    print("\n--- Search: CI/CD ---")
    results = kb.search_by_keywords("CI/CD", limit=5)
    for r in results:
        print(f"  {r['title']} ({r['project']}) - tags: {r['tags']}")
    
    print("\n" + "=" * 40)
    print("Knowledge base ready for use!")