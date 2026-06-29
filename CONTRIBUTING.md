# Contributing to Compliance Guardian Copilot

Thank you for your interest in contributing! This document outlines guidelines and workflows.

## Code of Conduct

- Be respectful and inclusive
- Assume good intent
- Welcome feedback and different perspectives

## How to Contribute

### Reporting Bugs

1. **Search existing issues** to avoid duplicates
2. **Create a GitHub issue** with:
   - Clear title (e.g., "PDF parsing fails on encrypted documents")
   - Steps to reproduce
   - Expected vs. actual behavior
   - Python version, OS, relevant versions

### Feature Requests

1. **Search existing issues** for similar ideas
2. **Open a GitHub discussion** or issue with:
   - Clear use case and motivation
   - Proposed solution (if you have one)
   - Alternatives considered

### Code Changes

#### Setup
```bash
git clone https://github.com/wecanmoove/compliance-guardian-copilot.git
cd compliance-guardian-copilot
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\Activate.ps1 on Windows
pip install -r requirements.txt
```

#### Making Changes
1. **Create a feature branch** from `main`
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Write code** following these guidelines:
   - Keep functions small and focused
   - Add docstrings for modules and functions
   - Use type hints where possible
   - Follow PEP 8 style (use `black` or `autopep8` if you want)

3. **Test manually**
   ```bash
   python app.py
   # Upload a test document, verify behavior
   ```

4. **Commit with clear messages**
   ```bash
   git commit -m "Add feature: custom policy templates"
   ```

5. **Push and open a PR**
   ```bash
   git push origin feature/your-feature-name
   ```

#### PR Guidelines
- Describe what problem you're solving
- Reference related issues (e.g., "Fixes #42")
- Include test results or screenshots if applicable
- Keep commits clean and squash if needed

### Code Style

- **Python:** PEP 8 (4-space indentation, snake_case for functions/variables)
- **HTML/Jinja2:** 2-space indentation
- **Comments:** Explain WHY, not WHAT (code speaks for itself)

### Areas to Contribute

**Good for beginners:**
- Documentation improvements
- Sample contracts / test data
- Bug fixes in templates
- Error message clarity

**Intermediate:**
- New risk clause detection rules
- Policy requirement additions
- UI/UX improvements
- Parser enhancements

**Advanced:**
- Authentication & multi-tenancy
- API endpoints
- Database optimizations
- Integration with external services

---

## Development Notes

### Adding a New Risk Clause

1. **Edit** `compliance/analyzer.py` → `_RISK_RULES`
2. **Add entry:**
   ```python
   "your clause keywords": (
       RiskLevel.high,           # severity
       "Category Name",          # clause category
       "What this risk means",   # description
       "How to mitigate it",     # recommendation
   ),
   ```
3. **Test:** Upload a contract containing those keywords
4. **Verify:** Risk score and findings appear correctly

### Adding a Policy Requirement

1. **Edit** `compliance/policy.py` → `DEFAULT_POLICY`
2. **Add PolicyRequirement:**
   ```python
   PolicyRequirement(
       key="unique_key",
       title="Requirement Title",
       expected_phrases=["phrase 1", "phrase 2"],
       severity_if_missing=RiskLevel.high,
       guidance="What to do if missing",
   ),
   ```
3. **Test:** Upload a doc missing this requirement, verify gap is detected

### Database Schema Changes

- Edit `compliance/store.py` to modify SQLAlchemy models
- Delete `compliance_guardian.db` (it will be recreated)
- Test upload and retrieval

---

## License

By contributing, you agree your code will be licensed under the MIT License.

---

## Questions?

- Open a GitHub Discussion
- Check existing issues and PRs for context
- Email or tag maintainers in issues

Thank you for making Compliance Guardian better! 🙏
