#!/usr/bin/env python
"""
Example 1: Simple Task Execution

Demonstrates how to use ASTRA to execute a simple autonomous task.
This example creates a Python script that lists all Python files in a directory.
"""

from core import controller


def main():
    """Run ASTRA with a simple goal."""
    
    # Define the task
    goal = """
    Create a Python script called 'file_counter.py' that:
    1. Lists all Python files (.py) in the current directory
    2. Counts total lines of code
    3. Shows file names and line counts
    4. Displays a summary
    """
    
    print("🤖 ASTRA: Starting autonomous task execution...")
    print(f"📋 Goal: {goal}\n")
    
    # Execute task
    result = controller.run_task(goal)
    
    # Display results
    if result.success:
        print("✅ Task completed successfully!")
        print(f"\n📊 Summary:\n{result.summary}")
    else:
        print(f"❌ Task failed: {result.error}")


if __name__ == "__main__":
    main()
