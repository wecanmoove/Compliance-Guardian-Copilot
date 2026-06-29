# Changelog

All notable changes to this project will be documented in this file.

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

### [1.1.0] — Planned
- [ ] User authentication
- [ ] Multi-tenant support (per-organization policies)
- [ ] Bulk upload and batch analysis
- [ ] Advanced search and filtering

### [1.2.0] — Planned
- [ ] Email alerts for critical findings
- [ ] Integration with SharePoint/OneDrive
- [ ] REST API for third-party integrations
- [ ] Custom workflow automation

### [2.0.0] — Long-term
- [ ] PostgreSQL support
- [ ] Kubernetes deployment examples
- [ ] Advanced ML-based risk detection
- [ ] Integration with legal document management systems
