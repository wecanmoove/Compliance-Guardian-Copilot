# Compliance Guardian Copilot

**AI-Powered Contract & Compliance Risk Intelligence** — a self-contained Python
web application that analyzes contracts, policies, and regulatory documents to
identify risks, compliance gaps, and recommended remediation actions.

## Features

- **Document upload & parsing** — PDF, DOCX, TXT, and Markdown (drag-and-drop).
- **Risk scoring engine** — detects risky clauses and classifies findings as
  **Low / Medium / High / Critical**, with an overall 0–100 risk score.
- **Policy comparison** — checks each document against an organizational policy
  template and reports compliance gaps.
- **Executive summaries** — concise, business-focused reports with the top
  actions to address. Uses Claude when an API key is configured; otherwise a
  built-in rule-based summary.
- **Dashboard** — totals, average risk score, critical findings, and recent
  documents.
- **Report export** — download a plain-text executive report per document.

## Tech stack

- **Python 3.10+** with **Flask** (server-rendered Jinja2 templates)
- **SQLAlchemy** + **SQLite** for storage
- **pypdf** / **python-docx** for document parsing
- **Tailwind CSS** (CDN) for the UI — no Node/npm build step
- Optional **Claude API** (`anthropic`) for AI-generated executive summaries

## Quick start

```bash
cd compliance-guardian-app
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Then open <http://localhost:5000>.

## Optional: enable AI analysis

Copy `.env.example` to `.env` and set your key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Without a key the app runs fully offline using the rule-based engine.

## Project layout

```
compliance-guardian-app/
├── app.py                  # Flask app + routes
├── requirements.txt
├── compliance/
│   ├── parser.py           # PDF/DOCX/TXT text extraction
│   ├── analyzer.py         # risk scoring engine
│   ├── policy.py           # policy template + gap comparison
│   ├── summary.py          # executive summary (Claude + fallback)
│   └── store.py            # SQLite persistence
├── templates/              # Jinja2 UI (dashboard, upload, documents, detail)
└── sample_contract.txt     # example document to try
```

## Try it

Upload `sample_contract.txt` to see risk findings, policy gaps, and an
executive summary in action.
