# Development Guide

## Setting Up Your Dev Environment

### Prerequisites
- Python 3.10+
- Git
- Text editor or IDE (VS Code, PyCharm, etc.)

### Installation

```bash
# Clone the repo
git clone https://github.com/wecanmoove/compliance-guardian-copilot.git
cd compliance-guardian-copilot

# Create virtual environment
python -m venv .venv

# Activate venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

# Install dependencies (including dev tools)
pip install -r requirements.txt
```

### Running Locally

```bash
# Start the app
python app.py

# App is now at http://localhost:5000
```

The app reloads on code changes (Flask debug mode is on by default).

---

## Project Architecture

### Request Flow

```
User Browser
    ↓
Flask Routes (app.py)
    ↓
Business Logic (compliance/*.py)
    ├─ Parser (extract text from document)
    ├─ Analyzer (risk detection + scoring)
    ├─ Policy (gap detection)
    ├─ Summary (executive report)
    └─ Store (save to database)
    ↓
Jinja2 Templates (templates/*.html)
    ↓
HTML → Browser (Tailwind CSS)
```

### Key Modules

| Module | Purpose |
|--------|---------|
| `app.py` | Flask routes, request handlers, app initialization |
| `compliance/parser.py` | Extract text from PDF/DOCX/TXT |
| `compliance/analyzer.py` | Detect risk clauses, compute 0-100 score |
| `compliance/policy.py` | 10-requirement org policy, gap detection |
| `compliance/summary.py` | Executive summary generation (Claude + fallback) |
| `compliance/store.py` | SQLAlchemy models, database operations |

---

## Common Development Tasks

### Add a New Risk Rule

1. Open `compliance/analyzer.py`
2. Find the `_RISK_RULES` dictionary
3. Add a new entry:
   ```python
   "your keywords here": (
       RiskLevel.high,
       "Category",
       "Description of the risk",
       "How to fix it",
   ),
   ```
4. Save and test by uploading a contract with those keywords

### Add a Policy Requirement

1. Open `compliance/policy.py`
2. Find `DEFAULT_POLICY` list
3. Add a new `PolicyRequirement`:
   ```python
   PolicyRequirement(
       key="unique_identifier",
       title="Requirement Name",
       expected_phrases=["phrase1", "phrase2"],
       severity_if_missing=RiskLevel.high,
       guidance="Explanation",
   ),
   ```
4. Test by uploading a document missing the requirement

### Test the Parser

```bash
python -c "
from compliance.parser import extract_text

# Test PDF
with open('sample_contract.txt', 'rb') as f:
    text = extract_text('sample_contract.txt', f.read())
    print(f'Extracted {len(text)} characters')
    print(text[:200])
"
```

### Test the Analyzer

```bash
python -c "
from compliance.analyzer import analyze

text = 'This contract contains unlimited liability and data processing.'
result = analyze(text)
print(f'Score: {result.score}')
print(f'Level: {result.overall_level}')
print(f'Findings: {len(result.findings)}')
for f in result.findings:
    print(f'  - {f.keyword}: {f.level}')
"
```

---

## Database

### View the Database

The database is `compliance_guardian.db` (SQLite). You can inspect it:

```bash
# Using sqlite3 CLI
sqlite3 compliance_guardian.db

# List tables
.tables

# Query contracts
SELECT id, file_name, highest_risk_level FROM portal_contract;

# Exit
.quit
```

### Reset the Database

```bash
# Delete the database file
rm compliance_guardian.db

# Restart the app — it will recreate it
python app.py
```

---

## Environment Variables

Create a `.env` file (from `.env.example`) to override defaults:

```bash
# Flask
SECRET_KEY=your-secret-key-here
FLASK_ENV=development
DEBUG=True

# AI Analysis (optional)
ANTHROPIC_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-haiku-4-5-20251001

# Database
DATABASE_URL=sqlite:///compliance_guardian.db

# Server
PORT=5000
```

Changes to `.env` require restarting the app.

---

## Testing

### Manual End-to-End Test

1. Start the app: `python app.py`
2. Open http://localhost:5000
3. Upload `sample_contract.txt`
4. Verify:
   - Risk score appears (should be ~92)
   - At least 11 findings detected
   - Policy gaps shown
   - Executive summary generated
5. Click "Download Report" and check the output

### Python Unit Test

```python
from compliance.analyzer import analyze
from compliance.policy import compare_to_policy, gap_summary

# Test risk analysis
result = analyze("unlimited liability and personal data processing")
assert result.score > 70
assert len(result.findings) >= 2

# Test policy comparison
gaps = compare_to_policy("governing law and limitation of liability")
summary = gap_summary(gaps)
assert summary["met"] == 2
assert summary["missing"] == 8
```

---

## Debugging

### Enable Verbose Logging

In `app.py`, add:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Inspect Request Data

```python
# In a route handler
from flask import request
print(f"Method: {request.method}")
print(f"Form data: {request.form}")
print(f"Files: {request.files}")
```

### Check Database State

```python
from compliance.store import get_db
db = get_db()
from compliance.models import PortalContractEntity
contracts = db.query(PortalContractEntity).all()
for c in contracts:
    print(f"{c.id}: {c.file_name} → {c.highest_risk_level}")
```

---

## Performance Tips

- **Caching:** Policy template is loaded once per app start
- **Database:** SQLite is fine for single-instance; use PostgreSQL for scaling
- **PDF parsing:** Large PDFs (100+ pages) may take a few seconds
- **Claude API:** Summaries with Claude add ~1–2 seconds (network latency)

---

## Deployment

### Local Deployment

```bash
python app.py --host 0.0.0.0 --port 5000
```

### Docker

```bash
docker build -t compliance-guardian .
docker run -p 5000:5000 compliance-guardian
```

### Production Checklist

- [ ] Set `SECRET_KEY` to a random value
- [ ] Set `FLASK_ENV=production`
- [ ] Use a production WSGI server (Gunicorn, uWSGI)
- [ ] Use PostgreSQL instead of SQLite for concurrency
- [ ] Enable HTTPS/TLS
- [ ] Add authentication (e.g., OAuth2, LDAP)
- [ ] Configure backups for the database
- [ ] Set up monitoring and logging
- [ ] Consider a CDN for static assets

---

## Troubleshooting

### ImportError: No module named 'anthropic'

The Claude API is optional. Either:
- Install it: `pip install anthropic`
- Or leave `ANTHROPIC_API_KEY` empty (uses fallback)

### PDF text extraction returns empty string

Some PDFs are image-based or encrypted. The parser uses `pypdf`, which may not handle these. Consider:
- Converting to text first (OCR or copy-paste)
- Supporting additional formats in `parser.py`

### Database locked error

SQLite has limited concurrency. For production with multiple users:
- Upgrade to PostgreSQL
- Or implement connection pooling

### App hangs on startup

If the database is corrupted:
- Delete `compliance_guardian.db`
- Restart the app

---

## Resources

- Flask docs: https://flask.palletsprojects.com/
- SQLAlchemy: https://www.sqlalchemy.org/
- Jinja2 templates: https://jinja.palletsprojects.com/
- Tailwind CSS: https://tailwindcss.com/
- Claude API: https://docs.anthropic.com/

---

Happy coding! 🚀
