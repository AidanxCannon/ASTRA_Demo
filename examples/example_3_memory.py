#!/usr/bin/env python
"""
Example 3: Using Memory and Learning

Demonstrates how ASTRA learns from past experiences
and uses semantic memory for similar tasks.
"""

from core.memory import Memory
from core.adaptive_memory import AdaptiveMemory
from datetime import datetime


def main():
    """Demonstrate memory and learning capabilities."""
    
    memory = Memory()
    adaptive = AdaptiveMemory()
    
    print("💭 MEMORY & LEARNING EXAMPLE")
    print("=" * 50)
    
    # Store task information
    print("\n1️⃣  Storing task context...")
    
    memory.store_context("current_project", "ASTRA", {
        "type": "ai_system",
        "language": "Python",
        "modules": ["planning", "execution", "memory"]
    })
    
    memory.store_context("user_preferences", {
        "preferred_language": "Python",
        "verbose_output": True,
        "auto_approve": False
    })
    
    print("✓ Context stored")
    
    # Add experiences to semantic memory
    print("\n2️⃣  Adding learning experiences...")
    
    experiences = [
        "Successfully created a Python package structure with setup.py",
        "Generated unit tests using pytest for a Flask API",
        "Built a CLI tool using argparse for command-line arguments",
        "Implemented a web scraper using Playwright for browser automation",
        "Wrote documentation in Markdown for GitHub repositories"
    ]
    
    for i, exp in enumerate(experiences):
        adaptive.add_to_collection(
            exp,
            {"type": "success", "index": i}
        )
        print(f"  ✓ Added experience {i+1}/5")
    
    # Retrieve stored context
    print("\n3️⃣  Retrieving stored context...")
    
    project = memory.retrieve_context("current_project")
    preferences = memory.retrieve_context("user_preferences")
    
    print(f"  Project: {project['current_project']}")
    print(f"  Language: {preferences['user_preferences']['preferred_language']}")
    
    # Search semantic memory
    print("\n4️⃣  Semantic search for similar tasks...")
    
    queries = [
        "How do I create a Python package?",
        "Building web automation scripts",
        "Command-line tool development"
    ]
    
    for query in queries:
        print(f"\n  Query: '{query}'")
        results = adaptive.semantic_search(query, top_k=2)
        
        for j, result in enumerate(results, 1):
            print(f"    Result {j} (similarity: {result.similarity_score:.2f})")
            print(f"    - {result.content}")
    
    # Learn from a completed task
    print("\n5️⃣  Learning from task experience...")
    
    # Simulate a completed task
    task_reflection = {
        "goal": "Create a Python CLI tool",
        "steps_taken": [
            "Created project structure",
            "Wrote argument parsing code",
            "Added help documentation",
            "Created unit tests"
        ],
        "outcome": "success",
        "duration": 1200,
        "lessons": [
            "argparse is more flexible than click for simple CLIs",
            "Writing tests first helps catch issues early",
            "Good documentation is essential for usability"
        ]
    }
    
    print("  Completed task:")
    print(f"    Goal: {task_reflection['goal']}")
    print(f"    Outcome: {task_reflection['outcome']}")
    print(f"    Duration: {task_reflection['duration']}s")
    print(f"  Lessons learned:")
    for lesson in task_reflection['lessons']:
        print(f"    - {lesson}")
    
    # Store the learning
    memory.store_context(
        f"task_{datetime.now().isoformat()}",
        task_reflection
    )
    
    print("\n✅ Memory and learning demonstration complete!")
    print("\nKey takeaways:")
    print("  • ASTRA stores context for future reference")
    print("  • Semantic memory finds similar past experiences")
    print("  • Lessons from completed tasks improve future performance")
    print("  • Learning is persistent and can be queried at any time")


if __name__ == "__main__":
    main()
