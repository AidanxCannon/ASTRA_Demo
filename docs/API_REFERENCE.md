# ASTRA API Reference

Quick reference for core ASTRA modules and their public APIs.

## Core Modules

### controller.py

Main orchestrator for ASTRA's autonomous loop.

**Key Classes:**
```python
class Controller:
    """Orchestrates planning, execution, observation, and memory."""
    
    def run_task(self, goal: str, context: dict = None) -> TaskResult:
        """Execute a goal autonomously."""
        
    def pause(self, task_id: str) -> None:
        """Pause current execution gracefully."""
        
    def resume(self, task_id: str) -> None:
        """Resume paused execution."""
        
    def inject_instruction(self, task_id: str, instruction: str) -> None:
        """Redirect current task execution."""
        
    def get_task_status(self, task_id: str) -> TaskStatus:
        """Get current execution status."""
```

**Usage:**
```python
from core import controller

result = controller.run_task("Create a Python script that lists files")
print(result.success)
print(result.summary)
```

---

### planner.py

Decomposes goals into actionable steps.

**Key Classes:**
```python
class Planner:
    """Decomposes high-level goals into step-by-step plans."""
    
    def plan_goal(self, goal: str, context: dict = None) -> Plan:
        """Generate execution plan from goal."""
        
    def estimate_effort(self, steps: List[str]) -> Dict[str, int]:
        """Estimate time/resource requirements."""
```

**Data Structures:**
```python
@dataclass
class Step:
    """Single step in an execution plan."""
    id: int
    task: str
    expected_duration: int  # seconds
    dependencies: List[int]
    success_criteria: str

@dataclass
class Plan:
    """Complete execution plan."""
    goal: str
    steps: List[Step]
    total_duration_estimate: int
    reasoning: str
```

**Usage:**
```python
from core.planner import Planner

planner = Planner()
plan = planner.plan_goal("Build a web scraper")
for step in plan.steps:
    print(f"Step {step.id}: {step.task}")
```

---

### executor.py

Executes planned actions safely.

**Key Classes:**
```python
class Executor:
    """Executes actions with safety constraints."""
    
    def execute_step(self, step: Step, context: dict) -> ExecutionResult:
        """Execute a single step."""
        
    def execute_batch(self, steps: List[Step], context: dict) -> List[ExecutionResult]:
        """Execute multiple steps sequentially."""
        
    def set_execution_mode(self, mode: str) -> None:
        """Set mode: 'simulation', 'sandboxed', or 'approval'."""
```

**Data Structures:**
```python
@dataclass
class ExecutionResult:
    """Result of executing a step."""
    step_id: int
    success: bool
    output: str
    error: Optional[str]
    duration: float  # seconds
    action_count: int
```

**Usage:**
```python
from core.executor import Executor

executor = Executor()
executor.set_execution_mode("sandboxed")
result = executor.execute_step(step, context)
```

---

### observer.py

Validates outcomes and provides feedback.

**Key Classes:**
```python
class Observer:
    """Monitors execution and validates outcomes."""
    
    def validate_step(self, step: Step, result: ExecutionResult) -> Validation:
        """Validate step execution."""
        
    def assess_progress(self, plan: Plan, results: List[ExecutionResult]) -> Assessment:
        """Assess overall progress toward goal."""
        
    def detect_issues(self, context: dict) -> List[Issue]:
        """Identify problems that need addressing."""
```

**Data Structures:**
```python
@dataclass
class Validation:
    """Validation result for a step."""
    step_id: int
    valid: bool
    issues: List[str]
    confidence: float  # 0.0-1.0
    recommendations: List[str]

@dataclass
class Assessment:
    """Progress assessment."""
    overall_success_rate: float
    completed_steps: int
    remaining_steps: int
    issues: List[str]
    next_actions: List[str]
```

---

### memory.py

Context management and learning.

**Key Classes:**
```python
class Memory:
    """Maintains context and learns from experience."""
    
    def store_context(self, key: str, value: Any, metadata: dict = None) -> None:
        """Store contextual information."""
        
    def retrieve_context(self, key: str, default: Any = None) -> Any:
        """Retrieve stored information."""
        
    def get_all_context(self) -> dict:
        """Get entire context snapshot."""
        
    def clear_context(self) -> None:
        """Clear all stored context."""
        
    def reflect_on_task(self, task_id: str) -> Reflection:
        """Learn from completed task."""
```

**Usage:**
```python
from core.memory import Memory

memory = Memory()
memory.store_context("preferred_language", "Python")
memory.store_context("current_task", "Build CLI app")

lang = memory.retrieve_context("preferred_language")
```

---

### adaptive_memory.py

Semantic search with ChromaDB embeddings.

**Key Classes:**
```python
class AdaptiveMemory:
    """Semantic search and learning with embeddings."""
    
    def add_to_collection(self, text: str, metadata: dict = None) -> str:
        """Add text to semantic memory collection."""
        
    def semantic_search(self, query: str, top_k: int = 5) -> List[MemoryItem]:
        """Search memory semantically."""
        
    def get_similar_tasks(self, task_description: str, threshold: float = 0.7) -> List[Task]:
        """Find similar tasks from history."""
```

**Data Structures:**
```python
@dataclass
class MemoryItem:
    """Item in semantic memory."""
    id: str
    content: str
    metadata: dict
    similarity_score: float
    created_at: datetime

@dataclass
class Task:
    """Historical task for learning."""
    id: str
    goal: str
    steps_taken: List[str]
    outcome: str
    duration: float
    lessons_learned: List[str]
```

---

### audit_logger.py

Safety and compliance auditing.

**Key Classes:**
```python
class AuditLogger:
    """Immutable append-only audit log."""
    
    def log_action(self, action: str, details: dict) -> None:
        """Log an action."""
        
    def log_approval(self, approval: Approval) -> None:
        """Log approval decision."""
        
    def log_error(self, error: Exception, context: dict) -> None:
        """Log error with context."""
        
    def verify_chain(self) -> bool:
        """Verify tamper-proof chain integrity."""
        
    def get_audit_trail(self, filters: dict = None) -> List[AuditEntry]:
        """Retrieve audit entries."""
```

---

### sandbox.py

Execution sandboxing and isolation.

**Key Classes:**
```python
class Sandbox:
    """Isolated execution environment."""
    
    def create_snapshot(self, name: str = None) -> Snapshot:
        """Create environment snapshot."""
        
    def rollback_to_snapshot(self, snapshot_id: str) -> None:
        """Restore from snapshot."""
        
    def get_workspace_path(self) -> Path:
        """Get sandbox workspace path."""
        
    def list_snapshots(self) -> List[Snapshot]:
        """List available snapshots."""
```

**Data Structures:**
```python
@dataclass
class Snapshot:
    """Sandbox state snapshot."""
    id: str
    timestamp: datetime
    description: str
    size_bytes: int
    file_count: int
```

---

## Tool Modules

### tools.shell

Execute shell commands safely.

```python
from tools.shell import execute_command

# Execute command
exit_code, stdout, stderr = execute_command(
    "python --version",
    cwd="/sandbox",
    timeout=30
)

# Execute with approval requirement
exit_code, stdout, stderr = execute_command(
    "rm -rf /sandbox/*",
    require_approval=True,
    reason="Cleanup old files"
)
```

**Function Signature:**
```python
def execute_command(
    command: str,
    cwd: str = None,
    timeout: int = 300,
    capture_output: bool = True,
    require_approval: bool = False,
    reason: str = None
) -> Tuple[int, str, str]:
    """Execute shell command safely."""
```

---

### tools.fs

File system operations in sandbox.

```python
from tools import fs

# File operations
fs.create_file("/sandbox/test.txt", "content")
content = fs.read_file("/sandbox/test.txt")
fs.delete_file("/sandbox/test.txt")

# Directory operations
fs.create_directory("/sandbox/newdir")
files = fs.list_directory("/sandbox")
fs.delete_directory("/sandbox/olddir", recursive=True)

# File info
exists = fs.file_exists("/sandbox/test.txt")
is_dir = fs.is_directory("/sandbox")
size = fs.get_file_size("/sandbox/test.txt")
```

---

### tools.browser

Web automation via Playwright.

```python
from tools.browser import Browser

browser = Browser()

# Navigation
browser.navigate("https://example.com")
browser.wait_for_load()

# Interaction
browser.click("button#submit")
browser.fill_form({"email": "test@example.com", "password": "secret"})
browser.type_text("#search", "query")

# Extraction
text = browser.extract_text()
html = browser.get_html()
screenshot = browser.take_screenshot("/path/to/save.png")

# Waiting
browser.wait_for_element("#loading", timeout=10)
browser.wait_for_condition(lambda: "success" in browser.get_text())
```

---

### tools.vision

Image analysis and OCR.

```python
from tools.vision import Vision

vision = Vision()

# OCR
text = vision.ocr("/path/to/image.png")

# Image analysis
description = vision.analyze_image("/path/to/image.png")
objects = vision.detect_objects("/path/to/image.png")

# UI element detection
buttons = vision.find_ui_elements(
    "/path/to/screenshot.png",
    element_type="button"
)

# Screenshot description
screenshot = vision.capture_screenshot()
description = vision.describe_screenshot(screenshot)
```

---

## UI Modules

### ui.astra_launcher

PyQt6 desktop console.

```python
from ui.astra_launcher import ASTRAConsole

# Create and show console
console = ASTRAConsole()
console.show()

# Send input
console.send_input("your task here")

# Get status
status = console.get_status()
print(f"Running: {status.is_running}")
print(f"Mode: {status.mode}")
```

---

### ui.app

Flask web server.

```python
from ui.app import create_app

app = create_app()
# Run: flask --app ui.app run
```

**Endpoints:**
- `GET /` – Chat interface
- `POST /api/chat` – Send message
- `GET /api/status` – Get ASTRA status
- `POST /api/command` – Send command
- `GET /api/logs` – Get recent logs

---

## Common Patterns

### Running a Task

```python
from core import controller

# Simple task
result = controller.run_task("Create a README file")
if result.success:
    print("Task completed!")
else:
    print(f"Task failed: {result.error}")
```

### Executing Steps

```python
from core.planner import Planner
from core.executor import Executor
from core.observer import Observer

planner = Planner()
executor = Executor()
observer = Observer()

# Plan
plan = planner.plan_goal("Build web scraper")

# Execute
results = []
for step in plan.steps:
    result = executor.execute_step(step, {})
    results.append(result)
    
    # Validate
    validation = observer.validate_step(step, result)
    if not validation.valid:
        print(f"Step {step.id} failed: {validation.issues}")

# Assess
assessment = observer.assess_progress(plan, results)
print(f"Success rate: {assessment.overall_success_rate:.2%}")
```

### Custom Skills

```python
from core.skills import register_skill

@register_skill("count_lines")
def count_lines(filepath):
    """Count lines in a file."""
    with open(filepath) as f:
        return sum(1 for line in f)

# Use skill
count = count_lines("/path/to/file.py")
```

### Memory Management

```python
from core.memory import Memory
from core.adaptive_memory import AdaptiveMemory

memory = Memory()
adaptive = AdaptiveMemory()

# Store context
memory.store_context("project", "WebScraper", {"type": "project"})

# Add to semantic memory
adaptive.add_to_collection(
    "Built a web scraper using Playwright",
    {"task_type": "web_scraping", "tool": "Playwright"}
)

# Search similar
similar = adaptive.semantic_search("scrape website")
for item in similar:
    print(f"Found: {item.content} (similarity: {item.similarity_score})")
```

---

## Error Handling

```python
from core.exceptions import ASTRAException, ExecutionError, MemoryError

try:
    result = controller.run_task("some goal")
except ExecutionError as e:
    print(f"Execution failed: {e}")
except MemoryError as e:
    print(f"Memory operation failed: {e}")
except ASTRAException as e:
    print(f"ASTRA error: {e}")
```

---

## Configuration

Access configuration via environment variables:

```python
import os

model = os.getenv("DEFAULT_MODEL", "llama3:8b")
workspace = os.getenv("WORKSPACE", "./sandbox_workspace")
enable_reasoning = os.getenv("ASTRA_REASONING", "1") == "1"
enable_memory = os.getenv("ASTRA_ADAPTIVE_MEMORY", "1") == "1"
```

---

## See Also

- [Getting Started Guide](./GETTING_STARTED.md)
- [Architecture Documentation](./ARCHITECTURE.md)
- Source code: `core/`, `tools/`, `ui/`
