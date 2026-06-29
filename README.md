# Compliance Guardian Copilot

AI-Powered Contract & Compliance Risk Intelligence built with Microsoft Copilot Studio.

[![CI](https://github.com/wecanmoove/Compliance-Guardian-Copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/wecanmoove/Compliance-Guardian-Copilot/actions/workflows/ci.yml)

## Overview

Compliance Guardian Copilot helps organizations analyze contracts, policies, and regulatory documents to identify risks, compliance gaps, and recommended remediation actions.

This repository contains:

| Component | Path | Description |
|-----------|------|-------------|
| **Portal** | [`portal/`](portal/) | React + .NET 8 web app for contract upload and review |
| **Core Engine** | [`src/ComplianceGuardian/`](src/ComplianceGuardian/) | Contract analysis API used by the portal |
| **Architecture** | [`architecture/`](architecture/) | Solution design documentation |
| **Demo** | [`demo/`](demo/) | Demo video and walkthrough links |

## Quick Start

### Prerequisites

- [.NET 8 SDK](https://dotnet.microsoft.com/download)
- [Node.js 20+](https://nodejs.org/)

### Run locally (Windows)

```powershell
.\portal\start.ps1
```

### Run locally (Linux / Mac)

```bash
bash portal/start.sh
```

| Service | URL |
|---------|-----|
| Portal UI | http://localhost:3000 |
| Portal API | http://localhost:5000/swagger |
| Core Engine | http://localhost:5005/swagger |

In development mode, the portal uses SQLite (no SQL Server required) and bypasses Entra ID authentication automatically.

### Try it

1. Open http://localhost:3000
2. Upload a `.txt` contract containing phrases like `unlimited liability` or `automatic renewal`
3. Review the risk findings and executive summary
4. Switch to **View Contracts** to see persisted results

## Key Features

- **Contract Analysis** — Extracts obligations, liabilities, dates, and termination clauses
- **Compliance Gap Detection** — Compares agreements against organizational policies
- **Risk Assessment** — Classifies findings as Low, Medium, High, or Critical
- **Executive Summaries** — Generates concise business-focused reports
- **Enterprise Knowledge Integration** — Designed for Microsoft Work IQ and Copilot Studio

## Microsoft Technologies

- Microsoft Copilot Studio
- Microsoft Work IQ
- Microsoft 365 / Entra ID
- SharePoint, Outlook, Teams
- Power Platform
- Azure Document Intelligence (optional)

## Project Structure

```
Compliance-Guardian-Copilot/
├── portal/                 # Reference implementation (React + .NET 8)
├── src/ComplianceGuardian/ # Core analysis API
├── architecture/           # Architecture documentation
├── docs/                   # Feature and testing documentation
└── demo/                   # Demo video
```

See [`portal/README.md`](portal/README.md) for detailed portal setup, Docker deployment, and production configuration.

## Hackathon Track

Enterprise Agents

## Author

Aditya Waingankar — maintained by [wecanmoove](https://github.com/wecanmoove)
