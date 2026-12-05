#!/usr/bin/env python3
"""Hindsight Decision & Action Logger - simplified CLI."""

import json
import os
import sys
from datetime import datetime
from collections import defaultdict

# Paths
PROJECT_DIR = os.getcwd()
DECISIONS_PATH = os.path.join(PROJECT_DIR, '.hindsight', 'decisions.json')
ACTIONS_PATH = os.path.join(PROJECT_DIR, '.hindsight', 'actions.json')
KB_PATH = os.path.join(PROJECT_DIR, '.hindsight', 'knowledge_base.json')
CATS_PATH = os.path.join(PROJECT_DIR, '.hindsight', 'project_categories.json')


def load_json(path, default=None):
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return default if default is not None else {"entries": []}


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# --- Decisions ---
def record_decision(description, reason, project="general", tags=None):
    data = load_json(DECISIONS_PATH)
    entry = {"id": len(data["entries"]) + 1,
             "description": description, "reason": reason,
             "timestamp": datetime.now().isoformat(), "status": "recorded",
             "project": project}
    data["entries"].append(entry)
    save_json(DECISIONS_PATH, data)
    if tags:
        _register_tags(project, tags)
    print(f"✓ Decision: {description}")
    return entry


def _register_tags(project, tags):
    try:
        import importlib.util, sys
        sys.path.insert(0, PROJECT_DIR)
        spec = importlib.util.spec_from_file_location("cats", os.path.join(PROJECT_DIR, '.hindsight', 'project_categories.py'))
        cats_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cats_mod)
        cats_mod.register_project(project, tags=tags)
    except Exception as e:
        print(f"Warning: Tag registration failed for project '{project}': {e}")


# --- Actions ---
def record_action(description, details="", project="general", tags=None):
    data = load_json(ACTIONS_PATH)
    entry = {"id": len(data["entries"]) + 1,
             "description": description, "details": details,
             "timestamp": datetime.now().isoformat(), "status": "recorded",
             "project": project}
    data["entries"].append(entry)
    save_json(ACTIONS_PATH, data)
    if tags:
        _register_tags(project, tags)
    print(f"✓ Action: {description}")
    return entry


# --- Knowledge Base (keyword search) ---
def _get_kb():
    import importlib.util, sys
    sys.path.insert(0, PROJECT_DIR)
    spec = importlib.util.spec_from_file_location("kb", os.path.join(PROJECT_DIR, '.hindsight', 'knowledge_base.py'))
    kb_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kb_mod)
    return kb_mod.KnowledgeBase(os.path.join(PROJECT_DIR, '.hindsight', 'knowledge_base.json'))


def record_knowledge(title, content, project="general", tags=None, description=""):
    kb = _get_kb()
    kb.add_knowledge(project, title, content, tags, description)
    print(f"✓ Knowledge: {title}")


def search_knowledge(query, project=None, limit=10, by_tags=None):
    kb = _get_kb()
    return kb.search(query, project=project, limit=limit, by_tags=by_tags)


# --- Project Categories ---
def _get_cats():
    import importlib.util, sys
    sys.path.insert(0, PROJECT_DIR)
    spec = importlib.util.spec_from_file_location("cats", os.path.join(PROJECT_DIR, '.hindsight', 'project_categories.py'))
    cats_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cats_mod)
    return cats_mod.ProjectCategories(CATS_PATH)


def register_project_cmd(project, tags):
    cats = _get_cats()
    cats.add_project_tag(project, tags[0]) if tags else None
    # Register all tags
    for tag in tags or []:
        cats.add_project_tag(project, tag)
    print(f"✓ Project '{project}' registered with tags: {', '.join(tags or [])}")


def find_similar_projects_cmd(project, min_shared=1):
    cats = _get_cats()
    similar = cats.find_projects_with_shared_tag(project) if hasattr(cats, 'find_projects_with_shared_tag') else {}
    # Simple version: find projects sharing at least one tag
    target_tags = cats.get_project_tags(project) if hasattr(cats, 'get_project_tags') else set()
    results = []
    for p in cats.get_all_projects() if hasattr(cats, 'get_all_projects') else []:
        if p == project:
            continue
        other_tags = cats.get_project_tags(p) if hasattr(cats, 'get_project_tags') else set()
        shared = target_tags.intersection(other_tags)
        if shared:
            results.append({"project": p, "shared_tags": list(shared), "shared_count": len(shared)})
    results.sort(key=lambda x: x["shared_count"], reverse=True)
    if results:
        print(f"\nProjekty podobné '{project}':")
        for r in results:
            print(f"  - {r['project']}: {r['shared_count']} shared tags ({', '.join(r['shared_tags'])})")
    else:
        print(f"\nŽiadne projekty nie sú podobné '{project}'")


# --- CLI ---
def main():
    if len(sys.argv) < 2:
        print("Hindsight Logger")
        print("Usage: python3 .hindsight/log.py --decision|--action|--knowledge|--project-tags|--find-similar ...")
        return

    cmd = sys.argv[1]

    if cmd == "--decision":
        if len(sys.argv) < 4:
            print("Error: --decision requires --reason")
            sys.exit(1)
        desc = sys.argv[2]
        reason = sys.argv[3]
        project = sys.argv[5] if len(sys.argv) > 5 and sys.argv[4] == "--project" else "general"
        tags = sys.argv[7].split(',') if len(sys.argv) > 7 and sys.argv[6] == "--tags" else None
        record_decision(desc, reason, project, tags)

    elif cmd == "--action":
        desc = sys.argv[2]
        details = sys.argv[3] if len(sys.argv) > 3 else ""
        project = sys.argv[5] if len(sys.argv) > 5 and sys.argv[4] == "--project" else "general"
        tags = sys.argv[7].split(',') if len(sys.argv) > 7 and sys.argv[6] == "--tags" else None
        record_action(desc, details, project, tags)

    elif cmd == "--knowledge":
        # Parse "title: content" or use --title and --content
        if ": " in sys.argv[2]:
            title, content = sys.argv[2].split(": ", 1)
        else:
            title = sys.argv[2]
            content = sys.argv[3] if len(sys.argv) > 3 else ""
        project = sys.argv[4] if len(sys.argv) > 4 and sys.argv[3] == "--project" else "general"
        tags = sys.argv[5].split(',') if len(sys.argv) > 5 and sys.argv[4] == "--tags" else None
        description = sys.argv[6] if len(sys.argv) > 6 and sys.argv[5] == "--description" else ""
        record_knowledge(title, content, project, tags, description)

    elif cmd == "--project-tags":
        # Format: --project-tags [--project NAME] TAG1 TAG2 ...
        # If --project is given, first arg is project name, rest are tags
        # Otherwise, first arg is project name, rest are tags (project defaults to first arg)
        project = "general"
        tags = []
        i = 2
        if i < len(sys.argv) and sys.argv[i] == "--project":
            project = sys.argv[i + 1]
            i += 2
        else:
            project = sys.argv[i] if i < len(sys.argv) else "general"
            i += 1
        tags = sys.argv[i:] if i < len(sys.argv) else []
        register_project_cmd(project, tags)

    elif cmd == "--find-similar":
        project = sys.argv[2] if len(sys.argv) > 2 else "general"
        find_similar_projects_cmd(project)

    elif cmd == "--search-knowledge":
        query = sys.argv[2] if len(sys.argv) > 2 else ""
        project = sys.argv[3] if len(sys.argv) > 3 and sys.argv[2] == "--project" else None
        limit = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[3] == "--limit" else 10
        by_tags = sys.argv[5].split(",") if len(sys.argv) > 5 and sys.argv[4] == "--tags" else None
        results = search_knowledge(query, project=project, limit=limit, by_tags=by_tags)
        if results:
            print(f"\nVýsledky hledání pro '{query}':")
            for r in results:
                print(f"  - {r['title']} ({r['project']}) - tagy: {r['tags']}")
        else:
            print(f"\nŽádné výsledky pro '{query}'")

    else:
        print(f"Unknown command: {cmd}")
        print("Available: --decision, --action, --knowledge, --project-tags, --find-similar")


if __name__ == "__main__":
    main()