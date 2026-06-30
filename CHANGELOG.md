# Changelog

All notable changes to this project will be documented in this file.

## [1.3.1] — 2026-06-30

### Added
- **Policy Library** page — a catalogue of 10 major regulatory & control
  frameworks (GDPR, CCPA/CPRA, HIPAA, SOC 2, ISO 27001, PCI DSS, NIST CSF,
  ISO 22301, NIST SP 800-34, SOX) with category/region/authority metadata,
  core control domains, a mandatory-vs-voluntary split, category filtering, and
  a mapping showing which internal policy clauses reinforce each framework.
- **Risk Exposure Index** on the Risk Analytics page — a severity-weighted 0-100
  score (critical×10, high×6, medium×3, low×1) with an SVG gauge and band
  (Low / Moderate / Elevated / Critical).

### Changed
- Renamed sidebar entries for clarity: **Risk Findings**, **Risk Analytics**,
  **Policy Coverage**, plus the new **Policy Library**.
- Mirrored the Policy Library in the backend API (`GET /policy-library`,
  `GET /policy-library/stats`).
- Bumped application version to 1.3.1.

---

## [1.3.0] — 2026-06-30

### Added
- **Multi-dashboard architecture**: dedicated Risk Management, Compliance, and
  Resilience dashboards alongside the Executive Overview.
- **Business Impact Analysis (BIA, ISO 22301)** — process register with
  RTO/RPO/MTPD, financial exposure, and MTPD-breach detection.
- **Disaster Recovery (DRP, NIST SP 800-34)** — five DR strategies, an RTO/RPO
  gap matrix, actual-vs-target meters, and test-result tracking.
- **Six-domain resilience scoring** (adds BIA Coverage and DR Readiness).
- **AI Copilot** page and optional **authentication** (login, register,
  forgot/reset password).

### Changed
- Bumped application version to 1.3.0.

---

## [1.2.0] — 2026-06-30

### Added
- **Full left-menu navigation** mirroring the Compliance DataGuard app, grouped
  into Overview, Documents, Governance, and Resilience sections.
- **Copilot** page — interactive AI chat assistant (Claude API, with a rule-based
  fallback) that can be grounded in a selected document's analysis.
- **Findings** page — every risk finding aggregated across all documents, with
  severity filters and a category breakdown.
- **Analytics** page — risk distribution, findings by category, documents by
  type, and a monthly volume/average-risk timeline.
- **Policies** page — the organizational policy framework with per-requirement
  coverage across analyzed documents.
- **Resilience Scoring** page — composite 0-100 resilience score across four
  domains (Regulatory Compliance, Risk Exposure, Incident Response, Operational
  Continuity) with an SVG gauge.
- **Incident Tracking** page — log, list, and delete compliance/operational
  incidents with severity and status.
- **Business Continuity** page — manage continuity plans with RTO/RPO targets,
  criticality, status, and "mark tested" tracking.
- New `Incident` and `ContinuityPlan` models plus analytics/resilience
  aggregation functions in the data store, with seed data on first run.

### Changed
- Sidebar now shows the running app version and AI-mode status.
- Bumped application version to 1.2.0.

---

## [1.0.0] — 2026-06-29

### Added
- Initial release of Compliance Guardian Copilot
- Document upload and parsing (PDF, DOCX, TXT, MD)
- Risk scoring engine with 30+ detectable clauses
- Policy template and compliance gap detection
- Executive summary generation (Claude API + fallback)
- Web UI with dashboard, upload form, document list, and detail view
- Report export functionality
- SQLite persistence
- Docker and Docker Compose support
- GitHub Actions CI/CD workflows
- Comprehensive documentation

### Features
- Drag-and-drop file upload
- Real-time risk analysis
- 0-100 risk scoring system
- Low / Medium / High / Critical classification
- Organizational policy comparison
- Business-focused executive summaries
- Report download as plain text

### Tech Stack
- Python 3.10+ with Flask
- SQLAlchemy + SQLite
- Tailwind CSS (CDN)
- Optional Claude API integration

---

## Future Versions

### [1.3.0] — Planned
- [ ] User authentication and multi-tenant (per-organization) policies
- [ ] Bulk upload and batch analysis
- [ ] Email alerts for critical findings
- [ ] SharePoint/OneDrive integration

### [2.0.0] — Long-term
- [ ] PostgreSQL support
- [ ] Kubernetes deployment examples
- [ ] Advanced ML-based risk detection
- [ ] Integration with legal document management systems
