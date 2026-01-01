#!/usr/bin/env python
"""
Example 2: Planning and Step-by-Step Execution

Demonstrates how ASTRA breaks down a complex goal into steps,
executes them, and validates outcomes.
"""

from core.planner import Planner
from core.executor import Executor
from core.observer import Observer


def main():
    """Demonstrate planning and execution workflow."""
    
    # Initialize components
    planner = Planner()
    executor = Executor()
    observer = Observer()
    
    # Complex goal
    goal = "Create a Todo List CLI application in Python"
    
    print(f"🎯 Goal: {goal}\n")
    
    # Step 1: Plan the task
    print("📋 PLANNING PHASE")
    print("=" * 50)
    plan = planner.plan_goal(goal)
    
    print(f"Generated {len(plan.steps)} steps:")
    for step in plan.steps:
        print(f"  {step.id}. {step.task}")
        print(f"     Est. duration: {step.expected_duration}s")
    print(f"\nTotal estimated duration: {plan.total_duration_estimate}s\n")
    
    # Step 2: Execute each step
    print("⚙️  EXECUTION PHASE")
    print("=" * 50)
    
    results = []
    for step in plan.steps:
        print(f"\nExecuting step {step.id}: {step.task}")
        
        # Set sandboxed mode for safety
        executor.set_execution_mode("sandboxed")
        
        # Execute step
        result = executor.execute_step(step, {})
        results.append(result)
        
        print(f"  Status: {'✅ Success' if result.success else '❌ Failed'}")
        print(f"  Duration: {result.duration}s")
        if result.error:
            print(f"  Error: {result.error}")
    
    # Step 3: Observe and validate
    print("\n🔍 VALIDATION PHASE")
    print("=" * 50)
    
    assessment = observer.assess_progress(plan, results)
    
    print(f"Overall success rate: {assessment.overall_success_rate:.1%}")
    print(f"Completed steps: {assessment.completed_steps}/{len(plan.steps)}")
    
    if assessment.issues:
        print("\n⚠️  Issues found:")
        for issue in assessment.issues:
            print(f"  - {issue}")
    
    if assessment.next_actions:
        print("\n📝 Next actions:")
        for action in assessment.next_actions:
            print(f"  - {action}")


if __name__ == "__main__":
    main()
