# Contributing to AdFusion

Thank you for your interest in contributing to AdFusion! This guide will help you get started with the development workflow.

---

## Development Setup

### Prerequisites

- Python 3.11 or higher
- Git
- pip or Poetry

### Local Development

```bash
# 1. Fork and clone the repository
git clone https://github.com/your-username/adfusion.git
cd adfusion

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Development dependencies

# 4. Install pre-commit hooks
pre-commit install

# 5. Set up environment variables
cp .env.example .env
# Edit .env with your local settings

# 6. Run the application
streamlit run frontend/app.py
```

---

## Code Style

We use strict code quality tools to maintain consistency:

### Linting with ruff

```bash
# Check for linting issues
ruff check .

# Auto-fix issues
ruff check --fix .

# Format code
ruff format .
```

### Formatting with black

```bash
# Check formatting
black --check .

# Format code
black .
```

### Type Checking with mypy

```bash
# Run type checker
mypy backend/

# Check specific file
mypy backend/pipeline/engine.py
```

### Code Style Rules

- **Line length**: 88 characters (black default)
- **Quotes**: Double quotes for strings
- **Imports**: Sorted by ruff (isort compatible)
- **Type hints**: Required for all public functions
- **Docstrings**: Google style for all public APIs

---

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=backend --cov-report=html

# Run specific test file
pytest tests/test_pipeline.py

# Run with verbose output
pytest -v

# Run tests matching a pattern
pytest -k "test_slm"
```

### Writing Tests

```python
import pytest
from backend.slm.filter_engine import SLMFilterEngine
from backend.models.schemas import CandidateAd, UserProfile

@pytest.fixture
def slm_engine():
    return SLMFilterEngine()

@pytest.fixture
def sample_candidate():
    return CandidateAd(
        ad_id="test-ad-1",
        campaign_id="camp-1",
        campaign_name="Test Campaign",
        bid_amount=500.0,
        predicted_ctr=0.05,
        category="tech",
        target_audience={"interests": ["technology"]},
        budget_remaining=1000.0,
        creative_text="Test ad creative",
        creative_url="https://example.com",
        quality_score=0.8,
        advertiser_id="adv-1",
        campaign_objective="conversion",
        status="active",
    )

@pytest.mark.asyncio
async def test_slm_filter_returns_rankings(slm_engine, sample_candidate, sample_user):
    results = await slm_engine.filter([sample_candidate], sample_user, top_k=5)
    assert len(results) == 1
    assert results[0].ad_id == "test-ad-1"
    assert 0 <= results[0].slm_score <= 1
```

### Test Coverage Requirements

- **Minimum coverage**: 80%
- **Critical paths**: 95% (pipeline, SLM, LLM, rules)
- **New features**: Must include tests

---

## Pull Request Process

### 1. Create a Feature Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

### 2. Make Your Changes

- Write code following the style guide
- Add tests for new functionality
- Update documentation if needed

### 3. Run Quality Checks

```bash
# Run all checks
ruff check .
black --check .
mypy backend/
pytest --cov=backend

# Or run all at once
make lint  # if Makefile exists
```

### 4. Commit Your Changes

```bash
git add .
git commit -m "feat: add new business rule for geo-targeting"
```

### 5. Push and Create PR

```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub with:

- **Title**: Clear, concise description
- **Description**: What changed and why
- **Testing**: How you tested the changes
- **Screenshots**: If UI changes (for dashboard)

---

## Commit Conventions

We follow [Conventional Commits](https://www.conventionalcommits.org/):

### Format

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### Types

| Type | Description |
|------|-------------|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation changes |
| `style` | Code style changes (formatting, etc.) |
| `refactor` | Code refactoring |
| `test` | Adding or updating tests |
| `chore` | Maintenance tasks |
| `perf` | Performance improvements |

### Examples

```bash
feat(pipeline): add parallel stage execution
fix(slm): correct sigmoid calculation for edge cases
docs(readme): update architecture diagram
test(business_rules): add competitor exclusion tests
refactor(llm): extract sub-scorers into separate module
```

---

## Project Structure

When adding new features, follow the existing structure:

```
backend/
├── new_module/
│   ├── __init__.py
│   ├── engine.py          # Main logic
│   ├── schemas.py         # Data models (if needed)
│   └── tests/
│       └── test_engine.py # Tests
```

### Naming Conventions

- **Files**: `snake_case.py`
- **Classes**: `PascalCase`
- **Functions**: `snake_case`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private**: Prefix with `_`

---

## Adding a Business Rule

1. Create a new method in `BusinessRuleEngine`:

```python
def _rule_my_custom(self, ad: CandidateAd, user: UserProfile) -> BusinessRuleResult:
    """Description of what this rule checks."""
    passed = some_condition(ad, user)
    return BusinessRuleResult(
        rule_name="my_custom",
        passed=passed,
        reason="Explanation of the result",
        severity=RuleSeverity.WARNING.value,
    )
```

2. Register it in `_register_builtin_rules()`:

```python
("my_custom", self._rule_my_custom, RuleSeverity.WARNING),
```

3. Add tests in `tests/test_business_rules.py`

---

## Adding a Dashboard Page

1. Create a new file in `frontend/pages/`:

```python
"""My New Page - Description."""

import streamlit as st

def render():
    st.title("My New Page")
    # Your page content
```

2. Add navigation in `frontend/app.py`:

```python
elif page == "📊 My New Page":
    from frontend.pages import my_new_page
    my_new_page.render()
```

---

## Reporting Issues

### Bug Reports

Use the GitHub issue template and include:

1. **Description**: What happened vs. what you expected
2. **Steps to reproduce**: Minimal code to trigger the issue
3. **Environment**: Python version, OS, dependencies
4. **Logs**: Error messages or stack traces

### Feature Requests

Use the GitHub issue template and include:

1. **Problem**: What problem are you trying to solve?
2. **Solution**: Describe your ideal solution
3. **Alternatives**: Other solutions you considered
4. **Use case**: Real-world scenario where this helps

---

## Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help others learn and grow
- Celebrate contributions of all sizes

---

## Questions?

- Open a GitHub Discussion
- Check existing issues and docs
- Reach out to maintainers

Thank you for contributing to AdFusion! 🚀
