# Contributing to WebhookForge-CLI

Thank you for your interest in contributing! This guide outlines the process.

## 🛠️ Development Setup

```bash
git clone https://github.com/gitstq/WebhookForge-CLI.git
cd WebhookForge-CLI
pip install -e ".[dev]"
```

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=webhookforge --cov-report=term-missing
```

## 📝 Code Style

- Follow PEP 8
- Use `black` for formatting: `black src/ tests/`
- Use `flake8` for linting: `flake8 src/ tests/`
- Use type hints where possible

## 📋 Commit Convention

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
type(scope): description

feat(endpoint): add custom path prefix support
fix(router): resolve condition matching for empty headers
docs(readme): add Japanese translation
refactor(storage): optimize JSON serialization
test(forwarder): add retry logic tests
chore(deps): update flask to 3.1
```

## 🔀 Pull Request Process

1. Ensure all tests pass
2. Update documentation if needed
3. Keep PRs focused on a single concern
4. Add tests for new features
