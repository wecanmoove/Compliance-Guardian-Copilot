# Compliance Guardian Copilot

**AI-Powered Contract & Compliance Risk Intelligence** — an enterprise-ready Python web application that analyzes contracts, policies, and regulatory documents to identify risks, compliance gaps, and recommended remediation actions.

Built with Flask + SQLAlchemy + Tailwind CSS. **Zero dependencies on Node/npm.** Optional Claude AI integration for deep analysis.

---

## 🎯 Features

### Core Analysis
- **📄 Document Upload & Parsing** — Drag-and-drop support for PDF, DOCX, TXT, and Markdown files
- **🎯 Risk Scoring Engine** — Detects 30+ risky clauses and classifies findings as **Low / Medium / High / Critical** with an overall **0–100 risk score**
- **📋 Policy Comparison** — Checks each document against a 10-requirement organizational policy template and reports compliance gaps
- **📊 Executive Summaries** — Concise, business-focused reports with actionable recommendations. Uses Claude API when configured; falls back to rule-based templates offline
- **💾 Full Document History** — Track all analyzed contracts with timestamps and ownership

### Dashboard & Reporting
- **📈 Compliance Dashboard** — Real-time stats: total contracts, average risk, critical findings, recent uploads
- **📑 Interactive Detail View** — Color-coded risk levels, compliance gaps, recommended actions
- **📥 Report Export** — Download plain-text executive reports per document for stakeholders
- **🔍 Document Search & Filter** — Find contracts by risk level, business owner, or date

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **Backend** | Python 3.10+ · Flask 3.0+ · SQLAlchemy 2.0+ |
| **Database** | SQLite (embedded) |
| **Document Parsing** | pypdf · python-docx |
| **UI Framework** | Jinja2 templates · Tailwind CSS (CDN) |
| **Optional AI** | Anthropic Claude API |
| **Deployment** | Docker-ready (see Dockerfile) |

**Key advantage:** No build step, no Node/npm required. Single `python app.py` to run.

---

## ⚡ Quick Start

### Installation

```bash
# Clone or download the repository
cd compliance-guardian-copilot

# Create virtual environment
python -m venv .venv

# Activate venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

The app launches at **http://localhost:5000**

### First Run

1. **Upload a document** — Try `sample_contract.txt` (included)
2. **View findings** — See risk clauses, risk levels, and policy gaps
3. **Download report** — Export an executive summary

### Optional: Enable AI Analysis

To unlock Claude-powered deep analysis and summaries:

```bash
# Copy environment template
cp .env.example .env

# Edit .env and add your API key
ANTHROPIC_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-haiku-4-5-20251001  # or your preferred model
```

**Without a key:** The app runs fully offline using the built-in rule-based engine.

---

## 📁 Project Structure

```
compliance-guardian-copilot/
│
├── app.py                      # Flask app, routes, and startup logic
├── requirements.txt            # Python dependencies
├── .env.example                # Configuration template (copy to .env)
├── .gitignore                  # Git exclusions
├── Dockerfile                  # Container image (optional)
├── docker-compose.yml          # Docker Compose setup (optional)
│
├── compliance/                 # Core analysis package
│   ├── __init__.py
│   ├── parser.py              # PDF/DOCX/TXT text extraction
│   ├── analyzer.py            # Risk detection & scoring (0-100)
│   ├── policy.py              # Policy template & gap detection
│   ├── summary.py             # Executive summaries (Claude + fallback)
│   └── store.py               # SQLAlchemy models & persistence
│
├── templates/                  # Jinja2 HTML templates (Tailwind CSS)
│   ├── base.html              # Layout base
│   ├── dashboard.html         # Home page with stats
│   ├── upload.html            # Drag-drop upload form
│   ├── documents.html         # All contracts list
│   ├── detail.html            # Single contract: findings & gaps
│   └── _macros.html           # Reusable UI components
│
├── sample_contract.txt         # Example document for testing
├── LICENSE                     # MIT License
├── CONTRIBUTING.md            # Guidelines for contributors
└── README.md                   # This file
```

---

## 🚀 Usage

### Dashboard
View summary stats: total documents analyzed, average risk score, critical findings, recent uploads.

**URL:** `/`

### Upload Document
Drag-and-drop or select a contract for analysis.

**URL:** `/upload`
- Supported formats: PDF, DOCX, TXT, MD
- Max size: 20 MB (configurable in `app.py`)
- Processing: Real-time analysis using the compliance engine

### View Documents
Browse all uploaded contracts with their risk levels.

**URL:** `/documents`

### Detailed Analysis
View full findings, policy gaps, and recommendations for a single contract.

**URL:** `/documents/<contract_id>`

- **Risk Findings:** Each clause detected with explanation and remediation
- **Policy Gaps:** Which organizational requirements are missing
- **Executive Summary:** Business-focused overview
- **Export:** Download the summary as plain text

---

## 🔍 How It Works

### 1. Document Parsing
Extracts plain text from PDFs, Word docs, or text files using `pypdf` and `python-docx`. Preserves table content from DOCX files.

### 2. Risk Analysis
The analyzer scans text for 30+ known risk clauses:
- Unlimited liability
- Indemnification terms
- Perpetual licenses
- Auto-renewal clauses
- Data processing / GDPR
- ... and more

Each match is scored and classified by severity.

### 3. Policy Comparison
Compares the document against a default 10-requirement organizational policy:
- Liability caps
- Confidentiality
- Data protection
- Termination rights
- Insurance requirements
- ... and more

Missing requirements become "compliance gaps."

### 4. Executive Summary
- **With Claude API:** Calls Claude to generate a human-friendly summary of findings, gaps, and top actions
- **Without API key:** Uses a template-based summary generator

---

## ⚙️ Configuration

### Environment Variables (`.env`)

```bash
# Flask configuration
SECRET_KEY=<random-secret-for-sessions>
DEBUG=False

# AI/Analysis (optional)
ANTHROPIC_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-haiku-4-5-20251001

# Database
DATABASE_URL=sqlite:///compliance_guardian.db  # default

# Server
FLASK_ENV=production  # or development
PORT=5000
```

### Customize Risk Rules
Edit `compliance/analyzer.py` → `_RISK_RULES` dict to add or modify clause detection.

### Customize Policy Requirements
Edit `compliance/policy.py` → `DEFAULT_POLICY` list to update organizational requirements.

---

## 🧪 Testing

### Manual Test
```bash
# Upload sample_contract.txt and verify:
# - Risk score appears
# - Policy gaps are detected
# - Executive summary is generated
```

### Smoke Test
```bash
python -c "
from compliance.parser import extract_text
from compliance.analyzer import analyze
from compliance.policy import compare_to_policy

# Parse sample
with open('sample_contract.txt', 'rb') as f:
    text = f.read().decode('utf-8')

# Analyze
result = analyze(text)
print(f'Risk Score: {result.score}')
print(f'Findings: {len(result.findings)}')

# Check policy
gaps = compare_to_policy(text)
print(f'Compliance: {sum(1 for g in gaps if g.present)}/10 requirements met')
"
```

---

## 🐳 Docker

### Build
```bash
docker build -t compliance-guardian .
```

### Run
```bash
docker run -p 5000:5000 \
  -e ANTHROPIC_API_KEY=sk-ant-... \
  compliance-guardian
```

### Docker Compose
```bash
docker-compose up
```

See `docker-compose.yml` for full config.

---

## 📦 Dependencies

Core:
- Flask 3.0+
- SQLAlchemy 2.0+
- python-dotenv
- Werkzeug

Document Parsing:
- pypdf (PDF text extraction)
- python-docx (DOCX parsing)

Optional:
- anthropic (Claude API)

See `requirements.txt` for pinned versions.

---

## 🔐 Security

- **Input validation:** File upload size limits, extension checks, content type verification
- **Database:** SQLite with prepared statements (SQLAlchemy ORM)
- **Sessions:** Flask session signing with SECRET_KEY
- **No authentication by default** — deploy behind an auth proxy or add your own in production

---

## 📄 License

MIT License — see [LICENSE](./LICENSE) for details.

---

## 🤝 Contributing

Contributions welcome! See [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines.

---

## 📧 Support

For issues, feature requests, or questions:
- Open a GitHub issue
- Check existing documentation in this README
- Review `sample_contract.txt` for usage examples

---

## 🗺️ Roadmap

- [ ] User authentication & multi-tenant support
- [ ] Custom policy templates per organization
- [ ] Bulk upload & batch analysis
- [ ] Email alerts for critical findings
- [ ] Integration with SharePoint/OneDrive
- [ ] API endpoint for third-party integrations
- [ ] Advanced search & filtering

---

**Built with ❤️ using Python, Flask, and Claude AI**
