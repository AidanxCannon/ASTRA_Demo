# ASTRA – Artificial Self-Thinking and Reasoning Assistant

An autonomous AI system designed for interviews and live demos, showcasing advanced software engineering capabilities including self-planning, execution, observation, and continuous learning—all running entirely offline.

## Overview

ASTRA is a sophisticated, locally-running AI assistant that integrates planning, execution, observation, and adaptive memory. It can autonomously tackle goals, build and test code, interact with browsers and systems, and learn from its own experiences.

**Key Highlights:**
- **Fully Offline** – Runs entirely locally using Ollama models; no cloud dependencies
- **Autonomous Planning** – Plans multi-step tasks, breaks them into sub-goals, and adapts on the fly
- **Sandboxed Execution** – Safely executes shell commands and filesystem operations in a controlled workspace
- **Rich UI** – Desktop console built with PyQt6; includes dashboards for oversight and control
- **Adaptive Memory** – Uses ChromaDB embeddings to learn context from past interactions
- **Vision & Research** – Integrated vision pipeline and web research capabilities
- **Auditing & Governance** – Comprehensive audit trails and approval workflows for safety

## Quick Start

### Prerequisites
- **Python 3.11+**
- **Ollama** running locally on `http://localhost:11434` ([Install Ollama](https://ollama.ai))
- **Hardware** – GPU (GTX 1650+) and 24GB RAM recommended for smooth multi-model sessions
- **System** – Windows, macOS, or Linux

### Installation

1. **Clone and setup:**
   ```bash
   git clone https://github.com/yourusername/ASTRA.git
   cd ASTRA
   python -m venv .venv
   # Windows: .\venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   playwright install
   ```

2. **Pull Ollama models:**
   ```bash
   ollama pull llama3:8b          # Core reasoning model
   ollama pull codellama:7b       # Code-specific model
   ollama pull phi3:3.8b          # Lightweight alternative
   ```

3. **Configure environment:**
   ```bash
   cp .env.template .env
   # Edit .env to set: WORKSPACE, DEFAULT_MODEL, etc.
   ```

### Usage

**Desktop App (Recommended for demos):**
```bash
python launch_astra_console.bat     # Windows
# or
python ui/astra_launcher.py         # Cross-platform
```

**CLI Autonomous Loop:**
```bash
python main.py
# Enter your goal and watch ASTRA plan and execute autonomously
```

**Flask Web UI:**
```bash
flask --app ui.app run --debug
# Visit http://localhost:5000
```

## Architecture

ASTRA's modular architecture separates concerns across several layers:

| Module | Purpose |
|--------|---------|
| `core/` | Brain, planning, execution, observation, memory modules |
| `tools/` | Interfaces for shell, filesystem, browser, vision, Unity |
| `ui/` | PyQt6 desktop console and Flask web interface |
| `data/` | Persistent storage: logs, memory, configurations |
| `tests/` | Unit and integration tests |

**Key Components:**
- **Planner** – Decomposes goals into actionable steps
- **Executor** – Runs shell commands, file ops, and agent tasks
- **Observer** – Monitors task progress and validates outcomes
- **Memory Layer** – Maintains context using adaptive embeddings
- **Controller** – Orchestrates the full loop and enforces safety policies

See [ARCHITECTURE.md](./docs/ARCHITECTURE.md) for detailed design documentation.

## Features

### 🎯 Autonomous Reasoning
- Multi-step planning with self-correction
- Adaptive context awareness using ChromaDB
- Continuous improvement through reflection

### 🔒 Safety & Governance
- Sandboxed execution in isolated workspace
- Approval workflows for sensitive operations
- Audit trails and verification chains
- Network guard limiting outbound access

### 🎨 Rich Interfaces
- **Desktop Console** – Oversight dashboard, live logs, sandbox monitor
- **Web UI** – Chat interface with research integration
- **Performance Monitor** – Real-time CPU/RAM/Ollama metrics

### 🔬 Advanced Capabilities
- Vision pipeline (OCR and image analysis)
- Web research via browser automation
- Code generation and testing
- Voice input/output support

## Interview-Ready Features

Perfect for technical interviews:
- **Clean Code** – Well-structured Python with comprehensive modules
- **Scalable Design** – Modular architecture supporting extensions
- **Safety First** – Sandboxing and approval workflows demonstrate responsibility
- **Documentation** – Extensive code comments and design docs
- **Testing** – pytest suite with dry-run validation
- **Performance Awareness** – Built-in monitoring and optimization

## Development

### Running Tests
```bash
pytest tests/ -v
pytest tests/test_end_to_end_dryrun.py -v  # Dry-run demo
```

### Building Standalone Executable
```bash
python build_app.py            # Produces dist/ASTRA.exe
```

## Configuration

Key environment variables (see `.env.template`):
- `DEFAULT_MODEL` – Primary Ollama model (default: `llama3:8b`)
- `REASONING_MODEL` – Model for reasoning traces (default: `llama3:8b`)
- `WORKSPACE` – Sandbox directory for operations
- `ASTRA_REASONING` – Enable reasoning traces (1/0)
- `ASTRA_ADAPTIVE_MEMORY` – Enable ChromaDB memory (1/0)
- `CHROMA_TELEMETRY` – Disable telemetry (set to 0)

## Learning Resources

- [Getting Started Guide](./docs/GETTING_STARTED.md) – Step-by-step setup and first run
- [Architecture Deep Dive](./docs/ARCHITECTURE.md) – System design and module details
- [API Reference](./docs/API_REFERENCE.md) – Core module documentation
- [Examples](./examples/) – Sample scripts and usage patterns

## License

MIT License – See LICENSE file for details

## Support

For questions, issues, or contributions, please open an issue on GitHub.
