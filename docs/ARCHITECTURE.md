# ASTRA Architecture

A comprehensive guide to ASTRA's modular design, key components, and how they interact.

## System Overview

ASTRA implements an autonomous cognitive loop inspired by human reasoning:

```
┌─────────────────────────────────────────────────────────┐
│                    ASTRA MAIN LOOP                      │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  INPUT (Goal/Task)                                     │
│         ↓                                              │
│  ┌─────────────────────────────────────────────────┐  │
│  │ 1. PLANNING - Decompose goal into steps         │  │
│  │    Module: core/planner.py                      │  │
│  │    Output: Structured task plan                 │  │
│  └─────────────────────────────────────────────────┘  │
│         ↓                                              │
│  ┌─────────────────────────────────────────────────┐  │
│  │ 2. EXECUTION - Run planned steps                │  │
│  │    Module: core/executor.py                     │  │
│  │    Tools: shell, filesystem, browser, etc.      │  │
│  │    Output: Action results                       │  │
│  └─────────────────────────────────────────────────┘  │
│         ↓                                              │
│  ┌─────────────────────────────────────────────────┐  │
│  │ 3. OBSERVATION - Validate outcomes              │  │
│  │    Module: core/observer.py                     │  │
│  │    Output: Success/failure assessment           │  │
│  └─────────────────────────────────────────────────┘  │
│         ↓                                              │
│  ┌─────────────────────────────────────────────────┐  │
│  │ 4. MEMORY - Learn from experience               │  │
│  │    Module: core/memory.py                       │  │
│  │    Stores: Context, embeddings, reflections     │  │
│  └─────────────────────────────────────────────────┘  │
│         ↓                                              │
│  FEEDBACK LOOP (Adapt or continue)                    │
│                                                        │
└─────────────────────────────────────────────────────────┘
```

## Directory Structure

```
ASTRA/
├── core/                       # Brain and orchestration
│   ├── controller.py          # Main loop orchestrator
│   ├── planner.py             # Task decomposition
│   ├── executor.py            # Action execution
│   ├── observer.py            # Outcome validation
│   ├── brain.py               # Core reasoning
│   ├── memory.py              # Context management
│   ├── adaptive_memory.py      # ChromaDB embeddings
│   ├── audit_logger.py         # Safety audit trail
│   ├── sandbox.py             # Execution sandbox
│   └── ...                     # 40+ additional modules
│
├── tools/                      # System interfaces
│   ├── shell.py               # Command execution
│   ├── fs.py                  # File operations
│   ├── browser.py             # Web navigation
│   ├── vision.py              # Image/OCR analysis
│   ├── unity.py               # Game engine integration
│   └── ...                     # Agent bridges
│
├── ui/                         # User interfaces
│   ├── astra_launcher.py       # PyQt6 desktop app
│   ├── app.py                 # Flask web server
│   ├── oversight_dashboard.py  # Control dashboard
│   ├── live_log_viewer.py      # Real-time logs
│   ├── chat_window.py          # Chat UI
│   ├── static/                 # Web assets
│   └── ...                     # Additional UI components
│
├── data/                       # Persistent storage
│   ├── chats/                 # Chat histories
│   ├── memory.json            # Context memory
│   ├── sessions.db            # Session data
│   ├── logs/                  # Application logs
│   └── config/                # Configuration files
│
├── tests/                      # Test suite
│   ├── test_end_to_end_dryrun.py
│   └── ...
│
├── main.py                     # CLI entry point
├── build_app.py               # PyInstaller script
├── requirements.txt           # Dependencies
└── .env.template              # Configuration template
```

## Core Modules

### 1. Controller (core/controller.py)

**Purpose:** Orchestrates the entire autonomous loop.

**Responsibilities:**
- Initialize components
- Manage task queue
- Enforce safety policies
- Handle interrupts and rollbacks
- Execute the main loop

**Key Methods:**
```python
controller.run_task(goal)        # Execute a goal
controller.pause(task_id)        # Pause execution
controller.resume(task_id)       # Resume execution
controller.inject_instruction()  # Redirect execution
```

### 2. Planner (core/planner.py)

**Purpose:** Decomposes high-level goals into actionable steps.

**Algorithm:**
1. Analyze goal complexity
2. Break into sub-goals
3. Determine dependencies
4. Create execution plan with estimated effort

**Output Example:**
```json
{
  "goal": "Create a Python CLI app",
  "steps": [
    {"id": 1, "task": "Create project directory structure"},
    {"id": 2, "task": "Write main.py with argument parsing"},
    {"id": 3, "task": "Write unit tests"},
    {"id": 4, "task": "Create README documentation"}
  ]
}
```

### 3. Executor (core/executor.py)

**Purpose:** Executes planned actions safely and efficiently.

**Supported Operations:**
- Shell commands (sandboxed)
- File system operations (CRUD)
- Browser automation (Playwright)
- Vision tasks (OCR, image analysis)
- Code execution (isolated environments)

**Execution Modes:**
- **Simulation:** Mock execution (no side effects)
- **Sandboxed:** Real execution in isolated workspace
- **Approval Queue:** Wait for human approval before execution

### 4. Observer (core/observer.py)

**Purpose:** Monitors task progress and validates outcomes.

**Validation Checks:**
- Command exit codes
- Expected file creation/modification
- Output content matching expectations
- State consistency

**Feedback:**
- Success: Continue to next step
- Partial success: Retry with modifications
- Failure: Escalate or request intervention

### 5. Memory Layer (core/memory.py + core/adaptive_memory.py)

**Purpose:** Maintains context and learns from experience.

**Memory Types:**

| Type | Storage | Purpose |
|------|---------|---------|
| **Session Memory** | RAM | Current task context |
| **Persistent Memory** | JSON files | Long-term knowledge |
| **Adaptive Memory** | ChromaDB embeddings | Semantic search & learning |
| **Audit Log** | append-only file | Security & compliance |

**Memory Operations:**
```python
memory.store_context(key, value)     # Save information
memory.retrieve_context(key)         # Access information
memory.semantic_search(query)        # Find related context
memory.reflect_on_task(task_id)     # Learn from experience
```

### 6. Brain (core/brain.py)

**Purpose:** Core reasoning and decision-making.

**Features:**
- Prompt engineering with persona
- Multi-model reasoning
- Thought tracing (optional secondary model)
- Error recovery strategies

### 7. Safety & Governance

#### Audit Logger (core/audit_logger.py)
- Immutable append-only log
- SHA256 verification chain
- Compliance tracking

#### Sandbox (core/sandbox.py)
- Isolated workspace for file operations
- Snapshot/rollback capability
- Access control enforcement

#### Network Guard (core/network_guard.py)
- Whitelist-based outbound access
- Approvals for new destinations
- Rate limiting

## Tool Modules

### Shell Interface (tools/shell.py)

Executes shell commands with safety guards.

```python
result = shell.execute_command(
    "ls -la",
    cwd="/sandbox/workspace",
    timeout=30,
    capture_output=True
)
# Returns: (exit_code, stdout, stderr)
```

### Filesystem Interface (tools/fs.py)

File operations within sandbox.

```python
fs.create_file(path, content)
fs.read_file(path)
fs.delete_file(path)
fs.list_directory(path)
```

### Browser Interface (tools/browser.py)

Web automation via Playwright.

```python
browser.navigate(url)
browser.click(selector)
browser.fill_form(data)
browser.take_screenshot()
browser.extract_text()
```

### Vision Pipeline (tools/vision.py)

Image analysis and OCR.

```python
vision.ocr(image_path)              # Extract text
vision.analyze_image(image_path)    # Describe image
vision.find_ui_elements(image_path) # Locate buttons, etc.
```

## UI Components

### Desktop Console (ui/astra_launcher.py)

PyQt6-based GUI with:
- **Chat Window:** Interact with ASTRA
- **Oversight Dashboard:** Monitor execution in real-time
- **Sandbox Monitor:** View file operations
- **Performance Monitor:** CPU/RAM/Ollama metrics
- **Live Log Viewer:** Searchable log stream

### Web Interface (ui/app.py + Flask)

Browser-based interface with:
- Chat interface
- Research integration
- Task history
- Settings panel

## Data Flow Example

### Scenario: "Build a Python package"

```
1. USER INPUT
   └─ Goal: "Create a Python package called 'myapp'"

2. PLANNER
   └─ Steps:
      - Create directory structure
      - Write setup.py
      - Write __init__.py
      - Create tests/
      - Generate README.md

3. EXECUTOR
   └─ Run shell commands:
      - mkdir -p myapp/tests
      - Create setup.py file
      - Create __init__.py file
      - etc.

4. OBSERVER
   └─ Validate:
      - ✓ Directory structure created
      - ✓ All files present
      - ✓ Python syntax valid

5. MEMORY
   └─ Learn:
      - Store "Python package structure" pattern
      - Remember setup.py format
      - Tag for future similar tasks

6. OUTPUT
   └─ Report:
      - Summary of actions
      - Created file locations
      - Success confirmation
```

## Execution Modes

### Simulation Mode
- Commands execute but with mocked results
- No actual file/system changes
- Good for testing and dry-runs
- Setting: `SIMULATION_MODE=True` in controller

### Sandboxed Mode (Default)
- Real execution in `sandbox_workspace/`
- File operations isolated
- Shell commands restricted
- Network access whitelisted
- Can rollback snapshots

### Approval Mode
- Sensitive operations require human approval
- Oversight Dashboard shows pending approvals
- Execution pauses until decision made

## Extension Points

### Custom Skills

Add new capabilities by extending `core/skills.py`:

```python
from core.skills import register_skill

@register_skill("analyze_code")
def analyze_code(filepath):
    """Custom skill for code analysis"""
    with open(filepath) as f:
        code = f.read()
    # ... analysis logic ...
    return analysis_result
```

### Custom Tools

Add tool interfaces by extending `tools/`:

```python
# tools/custom_tool.py
class CustomTool:
    def operation(self, params):
        # Implement operation
        pass
```

### Agents

Specialized autonomous agents in `core/agent/`:
- Research Agent: Web exploration
- Code Agent: Programming tasks
- Vision Agent: Image understanding
- Browser Agent: Web automation

## Performance Considerations

### Memory Optimization

1. **Disable adaptive memory** for faster responses:
   ```
   ASTRA_ADAPTIVE_MEMORY=0
   ```

2. **Disable reasoning traces**:
   ```
   ASTRA_REASONING=0
   ```

3. **Clear old memory**:
   ```python
   memory.prune_old_entries(days=30)
   ```

### Model Selection

| Model | Size | Speed | Quality | Use Case |
|-------|------|-------|---------|----------|
| phi3:3.8b | 2.3GB | ⚡⚡⚡ | Good | Light tasks, limited hardware |
| llama3:8b | 4.7GB | ⚡⚡ | Excellent | Balanced (recommended) |
| codellama:7b | 3.9GB | ⚡⚡ | Best | Code generation |

### Worker Pools

Heavy operations run asynchronously:
- Vision processing: Background worker
- Research tasks: Async browser automation
- Memory embeddings: Batch processing

## Testing Strategy

### Unit Tests
```bash
pytest tests/unit/ -v
```

### Integration Tests
```bash
pytest tests/integration/ -v
```

### End-to-End Dry-Run
```bash
pytest tests/test_end_to_end_dryrun.py -v
# Generates: data/reports/dryrun_<timestamp>.html
```

## Security Architecture

```
┌─────────────────────────────────────────┐
│        USER INTERACTION LAYER           │
├─────────────────────────────────────────┤
│        APPROVAL/CLARIFICATION            │
├─────────────────────────────────────────┤
│        SAFETY GATES & VALIDATORS         │
│  - Input sanitization                   │
│  - Permission checks                    │
│  - Rate limiting                        │
├─────────────────────────────────────────┤
│        SANDBOX EXECUTION                 │
│  - Isolated workspace                   │
│  - Network guard                        │
│  - Resource limits                      │
├─────────────────────────────────────────┤
│        AUDIT & COMPLIANCE                │
│  - Immutable logs                       │
│  - Tamper verification                  │
│  - Compliance reports                   │
└─────────────────────────────────────────┘
```

## Deployment

### Development
```bash
python ui/astra_launcher.py  # Desktop
# or
flask --app ui.app run --debug  # Web
```

### Production
```bash
python build_app.py  # Creates dist/ASTRA.exe
```

### Docker (Optional)
See `docker/` for containerized deployment.

## References

- [Getting Started Guide](./GETTING_STARTED.md)
- [API Reference](./API_REFERENCE.md)
- Source code: See `core/`, `tools/`, `ui/`

For detailed information on specific modules, see inline documentation in source files.
