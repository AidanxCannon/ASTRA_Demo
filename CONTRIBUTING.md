# Contributing to ASTRA

Thank you for your interest in contributing to ASTRA! This document provides guidelines for contributing to the project.

## Getting Started

1. **Fork and Clone**
   ```bash
   git clone https://github.com/yourusername/ASTRA.git
   cd ASTRA
   ```

2. **Set up development environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .\venv\Scripts\activate
   pip install -r requirements.txt
   pip install -r requirements-dev.txt  # Development dependencies
   pytest tests/ -v
   ```

## Development Workflow

### Code Style

- **Language:** Python 3.11+
- **Style Guide:** PEP 8 with Black formatter
- **Type Hints:** Required for new code
- **Docstrings:** Google-style docstrings for all functions/classes

### Running Tests

```bash
# All tests
pytest tests/ -v

# Specific test file
pytest tests/test_planner.py -v

# With coverage
pytest tests/ --cov=core --cov=tools --cov=ui

# End-to-end dry-run
pytest tests/test_end_to_end_dryrun.py -v
```

### Commit Guidelines

- Use clear, descriptive commit messages
- Reference issue numbers: `Fix #123: Description of fix`
- Keep commits atomic and focused
- Example:
  ```
  Add semantic search to adaptive memory
  
  - Implement similarity scoring with embeddings
  - Add ChromaDB integration
  - Add unit tests for search functionality
  
  Fixes #456
  ```

## Areas for Contribution

### 1. Core Features
- Enhanced planning algorithms
- Better error recovery
- Improved reasoning traces
- New memory optimization techniques

### 2. Tools & Integrations
- New tool modules (Git, Docker, etc.)
- Additional agent types
- Better sandbox isolation
- Extended platform support

### 3. User Interfaces
- PyQt6 desktop app enhancements
- Flask UI improvements
- Mobile interface (future)
- Advanced dashboards

### 4. Documentation
- API documentation improvements
- Architecture diagrams
- Tutorial videos
- Example scripts

### 5. Testing
- Additional test coverage
- Performance benchmarks
- Integration tests
- Platform compatibility tests

## Pull Request Process

1. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make changes and commit**
   ```bash
   git add .
   git commit -m "Your commit message"
   ```

3. **Run tests and linting**
   ```bash
   pytest tests/ -v
   black core/ tools/ ui/
   flake8 core/ tools/ ui/
   ```

4. **Push and create PR**
   ```bash
   git push origin feature/your-feature-name
   ```

5. **PR Checklist**
   - [ ] Code follows style guide (PEP 8, Black)
   - [ ] New code has tests
   - [ ] Tests pass locally
   - [ ] Documentation is updated
   - [ ] No breaking changes (or clearly documented)
   - [ ] PR description is clear

## Code Review Process

- At least one maintainer review required
- Address feedback promptly
- Keep commits clean and organized
- Update PR description if scope changes

## Reporting Issues

### Bug Reports
Include:
- ASTRA version
- Python version
- OS and hardware specs
- Reproduction steps
- Expected vs actual behavior
- Error messages/logs

### Feature Requests
Include:
- Clear description of desired feature
- Motivation/use case
- Proposed implementation (if any)
- Examples of similar features

## Documentation

### Adding Documentation

1. **Code Documentation**
   ```python
   def function_name(param1: str, param2: int) -> bool:
       """
       Short description of what the function does.
       
       Args:
           param1: Description of param1
           param2: Description of param2
           
       Returns:
           Description of return value
           
       Raises:
           ValueError: When param1 is empty
       """
   ```

2. **Module Documentation**
   Add module-level docstring at top of each Python file explaining its purpose

3. **User-facing Documentation**
   Update docs/ with any new features or changes to usage

### Documentation Standards

- Use Markdown for docs/
- Include code examples where helpful
- Link to related documentation
- Keep examples runnable

## Development Tips

### Local Testing

```bash
# Test a specific module
pytest tests/test_controller.py::test_run_task -v

# Debug with print statements
pytest -s tests/test_controller.py::test_run_task

# Run with pytest fixtures
pytest tests/ -k "memory" -v
```

### Quick Testing with Dry-Run

```bash
# Generates reports in data/reports/
pytest tests/test_end_to_end_dryrun.py -v
```

### Performance Profiling

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Your code here
result = controller.run_task("goal")

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumtime')
stats.print_stats(20)  # Top 20 functions
```

## Project Structure

Key directories for contributions:

```
core/               # Main logic (planning, execution, memory)
tools/              # System interfaces (shell, fs, browser, vision)
ui/                 # User interfaces (PyQt6, Flask)
tests/              # Test suite
docs/               # Documentation
examples/           # Example scripts
data/               # Data templates and configs
```

## Communication

- **Issues:** For bugs and feature requests
- **Discussions:** For questions and ideas
- **Email:** For sensitive issues
- **Slack/Discord:** (if available) For real-time discussion

## Code of Conduct

- Be respectful and inclusive
- Assume good intentions
- Give constructive feedback
- Welcome diverse perspectives
- Report harassment promptly

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Becoming a Maintainer

Regular, high-quality contributors may be invited to become maintainers. Requirements:

- 10+ merged PRs
- 3+ months of consistent contribution
- Deep understanding of project architecture
- Demonstrated commitment to code quality
- Active community engagement

## Questions?

Don't hesitate to ask! Open a discussion or issue.

---

**Thank you for contributing to ASTRA!** 🚀
