#!/usr/bin/env python3
"""
Hindsight Project Categories & Tags Management

Manages project categories and shared characteristics.
Allows projects to have common traits (like security technologies) while
maintaining their individual identities.
"""

import json
import os
from datetime import datetime
from collections import defaultdict


class ProjectCategories:
    """
    Manages project categories and shared characteristics.
    Tracks which projects share which tags/categories.
    """
    
    def __init__(self, cat_path=None):
        self.cat_path = cat_path or os.path.join(os.getcwd(), '.hindsight', 'project_categories.json')
        self.categories = {}  # category_id -> {name, description, projects}
        self.tag_to_categories = defaultdict(set)  # tag -> {category_ids}
        self.project_tags = defaultdict(set)  # project_name -> {tag_ids}
        self.load()
    
    def load(self):
        """Load categories from disk."""
        if os.path.exists(self.cat_path):
            try:
                with open(self.cat_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.categories = data.get('categories', {})
                # Tags are stored as lists - keep them as sets of strings
                self.tag_to_categories = defaultdict(set,
                    {(k): set(v) if v else set() 
                     for k, v in data.get('tag_to_categories', {}).items()}
                )
                self.project_tags = defaultdict(set,
                    {(k): set(v) if v else set() 
                     for k, v in data.get('project_tags', {}).items()}
                )
            except Exception:
                self.categories = {}
                self.tag_to_categories = defaultdict(set)
                self.project_tags = defaultdict(set)
        else:
            self.categories = {}
            self.tag_to_categories = defaultdict(set)
            self.project_tags = defaultdict(set)
    
    def save(self):
        """Save categories to disk."""
        # Convert sets to lists for JSON serialization
        tag_to_cats = {k: list(v) for k, v in self.tag_to_categories.items()}
        project_tgs = {k: list(v) for k, v in self.project_tags.items()}
        
        data = {
            'categories': self.categories,
            'tag_to_categories': tag_to_cats,
            'project_tags': project_tgs
        }
        os.makedirs(os.path.dirname(self.cat_path), exist_ok=True)
        with open(self.cat_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def add_category(self, category_name, description=""):
        """Add a new project category."""
        category_id = str(len(self.categories))
        self.categories[category_id] = {
            'id': category_id,
            'name': category_name,
            'description': description,
            'projects': [],
            'created': datetime.now().isoformat()
        }
        self.save()
        return category_id
    
    def assign_project_to_category(self, project_name, category_id):
        """Assign a project to a category."""
        if category_id in self.categories:
            self.categories[category_id]['projects'].append(project_name)
            self.project_tags[project_name].add(category_id)
            self.save()
            return True
        return False
    
    def add_project_tag(self, project_name, tag):
        """Add a tag to a project (free-form, not necessarily a category)."""
        self.project_tags[project_name].add(tag)
        self.save()
    
    def remove_project_tag(self, project_name, tag):
        """Remove a tag from a project."""
        if project_name in self.project_tags and tag in self.project_tags[project_name]:
            self.project_tags[project_name].discard(tag)
            self.save()
    
    def get_project_tags(self, project_name):
        """Get all tags/categories for a project."""
        return self.project_tags.get(project_name, set())
    
    def get_category_projects(self, category_id):
        """Get all projects in a category."""
        if category_id in self.categories:
            return self.categories[category_id]['projects']
        return []
    
    def get_categories_by_tag(self, tag):
        """Get all categories associated with a tag."""
        return self.tag_to_categories.get(tag, set())
    
    def find_projects_with_shared_tag(self, tag):
        """Find all projects that have a specific tag."""
        return {pid: list(tags) for pid, tags in self.project_tags.items() 
                if tag in tags}
    
    def get_shared_characteristics(self, project_name1, project_name2):
        """Find shared tags/categories between two projects."""
        tags1 = self.project_tags.get(project_name1, set())
        tags2 = self.project_tags.get(project_name2, set())
        shared = tags1.intersection(tags2)
        return shared
    
    def get_all_projects(self):
        """Get all registered project names."""
        return list(self.project_tags.keys())


# Convenience functions
def get_categories():
    """Get the global categories instance."""
    return ProjectCategories()


def register_project(project_name, tags=None, categories=None):
    """Register a new project with tags and categories."""
    db = get_categories()
    
    # Add project tags
    if tags:
        for tag in tags:
            db.add_project_tag(project_name, tag)
    
    # Assign to categories
    if categories:
        for cat_id in categories:
            db.assign_project_to_category(project_name, cat_id)
    
    db.save()
    return True


def find_similar_projects(project_name, min_shared=1):
    """Find projects that share tags with the given project."""
    categories = get_categories()
    target_tags = categories.get_project_tags(project_name)
    
    if not target_tags:
        return []
    
    similar = []
    for other_project in categories.get_all_projects():
        if other_project == project_name:
            continue
        other_tags = categories.get_project_tags(other_project)
        shared = target_tags.intersection(other_tags)
        if len(shared) >= min_shared:
            similar.append({
                'project': other_project,
                'shared_tags': list(shared),
                'shared_count': len(shared)
            })
    
    # Sort by number of shared tags (descending)
    similar.sort(key=lambda x: x['shared_count'], reverse=True)
    return similar


# Example usage
if __name__ == "__main__":
    print("Hindsight Project Categories")
    print("=" * 40)
    
    # Initialize
    cats = ProjectCategories()
    
    # Add categories
    security_id = cats.add_category("security", "Security and protection systems")
    devops_id = cats.add_category("devops", "Development and operations automation")
    testing_id = cats.add_category("testing", "Software testing and quality assurance")
    
    # Register projects with tags and categories
    register_project("n8n-automation", 
                     tags=["workflow", "automation", "n8n"],
                     categories=[security_id])  # n8n has security aspects
    
    register_project("playwright-tests",
                     tags=["testing", "browser-automation", "playwright"],
                     categories=[testing_id])
    
    register_project("security-scanning",
                     tags=["security", "vulnerability", "scanning"],
                     categories=[security_id, devops_id])  # Shares security with n8n
    
    # Display results
    print("\n--- All Projects ---")
    for project in cats.get_all_projects():
        tags = cats.get_project_tags(project)
        print(f"  {project}: {len(tags)} tags - {list(tags)[:3]}...")
    
    print("\n--- Projects with 'security' tag ---")
    security_projects = cats.find_projects_with_shared_tag("security")
    for project, tags in security_projects.items():
        print(f"  {project}: {tags}")
    
    print("\n--- Shared characteristics between projects ---")
    # n8n-automation and security-scanning both have security
    shared = cats.get_shared_characteristics("n8n-automation", "security-scanning")
    if shared:
        print(f"  n8n-automation & security-scanning share: {shared}")
    else:
        print("  No shared characteristics")
    
    print("\n--- Similar projects to 'playwright-tests' ---")
    similar = cats.find_similar_projects("playwright-tests")
    for s in similar:
        print(f"  {s['project']} - {s['shared_count']} shared tags: {s['shared_tags']}")
    
    print("\n" + "=" * 40)
    print("Project categories system ready!")