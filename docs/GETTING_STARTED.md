# Getting Started with ASTRA

This guide walks you through setting up and running ASTRA for the first time. Whether you want to try the desktop console, CLI, or web interface, this guide covers all scenarios.

## Table of Contents

1. [System Requirements](#system-requirements)
2. [Ollama Setup](#ollama-setup)
3. [Python Environment Setup](#python-environment-setup)
4. [First Run](#first-run)
5. [Troubleshooting](#troubleshooting)
6. [Next Steps](#next-steps)

## System Requirements

### Hardware
- **CPU:** Intel i5/i7 or AMD equivalent (8+ cores recommended)
- **RAM:** 24GB minimum (32GB+ recommended for smooth multi-model operation)
- **GPU:** Optional but highly recommended
  - NVIDIA: GTX 1650 or better with CUDA support
  - AMD: Recent Radeon GPU with ROCm
- **Disk Space:** 20GB free (for models and workspace)

### Software
- **OS:** Windows 10/11, macOS 11+, or Linux (Ubuntu 20.04+)
- **Python:** 3.11 or 3.12
- **Ollama:** Latest version

## Ollama Setup

Ollama runs the AI models locally. This is essential for ASTRA to function offline.

### Step 1: Install Ollama

1. Visit [https://ollama.ai](https://ollama.ai)
2. Download and install for your OS
3. Open a terminal and verify installation:
   ```bash
   ollama --version
   ```

### Step 2: Pull Models

Ollama needs to download AI models before ASTRA can use them. This may take 10-30 minutes depending on internet speed and disk performance.

```bash
# Core reasoning model (recommended)
ollama pull llama3:8b

# Code generation model
ollama pull codellama:7b

# Lightweight alternative
ollama pull phi3:3.8b
```

### Step 3: Verify Ollama is Running

By default, Ollama listens on `http://localhost:11434`. You can verify it's running:

```bash
curl http://localhost:11434
```

You should see a response (not a "connection refused" error).

### Step 4: Keep Ollama Running

ASTRA requires Ollama to be running. You can:
- **Windows:** Ollama runs as a system service automatically
- **macOS:** Keep the Ollama app running in the background
- **Linux:** Run as a service: `systemctl enable ollama` and `systemctl start ollama`

## Python Environment Setup

### Step 1: Clone or Download ASTRA

```bash
# Using Git (recommended)
git clone https://github.com/yourusername/ASTRA.git
cd ASTRA

# Or extract from ZIP
unzip ASTRA-main.zip
cd ASTRA-main
```

### Step 2: Create Virtual Environment

A virtual environment isolates Python packages for this project.

```bash
# Create environment
python -m venv .venv

# Activate it
# Windows:
.\venv\Scripts\activate

# macOS/Linux:
source .venv/bin/activate
```

You should see `(.venv)` at the beginning of your terminal prompt.

### Step 3: Install Dependencies

```bash
# Upgrade pip first
pip install --upgrade pip

# Install all requirements
pip install -r requirements.txt

# Install Playwright browser drivers
playwright install
```

This may take 2-5 minutes.

### Step 4: Create Environment Configuration

ASTRA uses `.env` file for configuration:

```bash
# Copy template
cp .env.template .env

# Edit .env with your preferred editor
# Change these key settings:
# - DEFAULT_MODEL=llama3:8b    (or another model you pulled)
# - WORKSPACE=./sandbox_workspace
```

## First Run

### Option 1: Desktop App (Recommended for Demo)

This launches an interactive PyQt console with full control over ASTRA.

```bash
python ui/astra_launcher.py
```

On Windows, you can also double-click `launch_astra_console.bat`

**What to expect:**
- A desktop window with ASTRA Console
- Menu bar with options (Vision, Research, Insights, etc.)
- Chat area for interacting with ASTRA
- Status indicators showing Ollama connection and execution mode

**First Task:**
Try giving ASTRA a simple goal like:
```
Help me create a Python script that counts the number of files in a directory
```

### Option 2: CLI Autonomous Loop

Run ASTRA in the terminal for autonomous task execution:

```bash
python main.py
```

**Prompt:** Enter a goal like:
```
Build a simple todo list CLI app
```

ASTRA will:
1. Break it into steps
2. Show you the plan
3. Execute each step
4. Observe results
5. Adapt if needed

### Option 3: Web Interface (Flask)

For a web-based chat interface:

```bash
# Still need Ollama running in another terminal
flask --app ui.app run --debug
```

Then open [http://localhost:5000](http://localhost:5000) in your browser.

## Troubleshooting

### Problem: "Connection refused to Ollama"

**Solution:**
1. Verify Ollama is running:
   ```bash
   curl http://localhost:11434
   ```
2. If not running, start Ollama:
   - **Windows:** Check System Tray or run Ollama app
   - **macOS:** Open Ollama application
   - **Linux:** `systemctl start ollama`

### Problem: "Model not found"

**Solution:**
1. List available models:
   ```bash
   ollama list
   ```
2. Pull the missing model:
   ```bash
   ollama pull llama3:8b
   ```
3. Update `.env` if using a different model name

### Problem: "Out of memory" errors

**Solutions:**
- Reduce model size: Use `phi3:3.8b` instead of `llama3:8b`
- Reduce memory usage in `.env`:
  ```
  ASTRA_ADAPTIVE_MEMORY=0
  ASTRA_REASONING=0
  ```
- Close other applications
- Increase available disk space for swap

### Problem: Python dependencies fail to install

**Solution:**
1. Ensure you have Python 3.11+:
   ```bash
   python --version
   ```
2. Upgrade pip:
   ```bash
   python -m pip install --upgrade pip setuptools wheel
   ```
3. Try installing again:
   ```bash
   pip install -r requirements.txt
   ```

### Problem: "PyQt6 not found" (on Linux)

**Solution:**
```bash
# On Ubuntu/Debian
sudo apt-get install python3-pyqt6

# Or reinstall via pip
pip install --upgrade PyQt6
```

## Next Steps

Once ASTRA is running:

1. **Read the Documentation:**
   - [ARCHITECTURE.md](./ARCHITECTURE.md) – Deep dive into system design
   - [API_REFERENCE.md](./API_REFERENCE.md) – Module documentation

2. **Explore Examples:**
   - See [examples/](../examples/) for sample scripts and tasks

3. **Configure Advanced Features:**
   - Vision capabilities for OCR and image analysis
   - Web research for accessing information
   - Voice input/output support

4. **Build Custom Skills:**
   - Extend ASTRA with custom tools and agents
   - See `core/skills.py` for the skill system

5. **Run Tests:**
   ```bash
   pytest tests/ -v
   pytest tests/test_end_to_end_dryrun.py -v
   ```

## Getting Help

- **Issues?** Check the Troubleshooting section above
- **Questions?** Open an issue on GitHub
- **Contributing?** See CONTRIBUTING.md for guidelines

## Performance Optimization

If ASTRA is running slowly:

1. **Disable adaptive memory:**
   ```
   ASTRA_ADAPTIVE_MEMORY=0
   ```

2. **Disable reasoning traces:**
   ```
   ASTRA_REASONING=0
   ```

3. **Switch to a lighter model:**
   ```
   DEFAULT_MODEL=phi3:3.8b
   ```

4. **Monitor resources:**
   - In desktop app: Menu → Insights → Performance Monitor
   - In terminal: Run your OS's system monitor

Enjoy using ASTRA! 🚀
