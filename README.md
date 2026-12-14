# LoanVerify RAG

> **AI-Assisted NBFC Commercial Loan Document Verification & Underwriting Policy Engine**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com)
[![React 18](https://img.shields.io/badge/React-18.3+-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-5.3+-646cff.svg)](https://vitejs.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.4+-3178c6.svg)](https://www.typescriptlang.org/)
[![RBI / NBFC Compliant](https://img.shields.io/badge/RBI-Dual--Key%20Compliance-10b981.svg)](#)

---

## 🏛️ Executive Summary

**LoanVerify RAG** is an enterprise-grade commercial loan verification and automated decision-support system engineered specifically for Non-Banking Financial Companies (NBFCs) and corporate lenders.

It combines **deterministic regulatory compliance checks** (MCA identity validation, PAN/GSTIN concordance, CIBIL commercial DPD delinquency checks, operational vintage) with a **Vector RAG (Retrieval-Augmented Generation) policy engine** to evaluate complex credit norms, financial ratios (DSCR, turnover limits), and regulatory circulars with sub-1.5 second latency.

> [!IMPORTANT]
> **Non-Negotiable Hard Architectural Boundary:**
> LoanVerify RAG has zero autonomous disbursement authorization capability. All AI outputs are advisory recommendations. Every approval and sanction decision strictly mandates dual-authorized human credit underwriting sign-off (Credit Officer recommendation + Chief Compliance Officer cryptographic four-eyes authorization).

---

## ⚡ Key Capabilities

1. **Deterministic Rule Engine (Precedence over AI)**
   - **KYC & MCA Concordance:** Cross-matches Ministry of Corporate Affairs records with entity PAN and GSTIN.
   - **GST Integrity Check:** Validates 15-character GSTIN structure, state codes, and checksums.
   - **Commercial Credit Bureau (CIBIL):** Automated checks for DPD (Days Past Due), active credit facilities, and non-fatal delinquencies.
   - **Vintage Verification:** Verifies 3+ years of continuous operating track record.

2. **Hybrid RAG Underwriting & Vector Knowledge Base**
   - Ingests and vector-indexes RBI Master Directions, MSME Priority Sector Guidelines, and NBFC Credit Manuals.
   - Generates grounded, cited conclusions linked to exact policy chunks (e.g., `KB-POL-CREDIT-09`).
   - Coerces uncited conclusions into `NEEDS_REVIEW` via automated output guardrails.

3. **Executive AI Underwriting Copilot & Audio Briefing**
   - Natural language Q&A against loan files, tax filings, and credit policies.
   - 45-second automated executive audio debrief with synthesized voice debriefs.
   - Automated mailback clarification drafting for missing or deficient documentation.

4. **Prompt Injection & Adversarial Defense**
   - Pre-ingestion sanitizer that strips adversarial prompt injections, system-prompt override attempts, and instruction hijackings.
   - Delimited XML block encapsulation of untrusted document evidence.

5. **Immutable Forensic Audit Trail**
   - Append-only cryptographic ledger tracking every system action, user role, IP address, verification run, field override, and decision timestamp.

---

## 👥 Preset Demonstration Personas

Switch between personas in real time directly from the application header dropdown:

| Role | Name | Email | Password | Scope of Authority |
| :--- | :--- | :--- | :--- | :--- |
| **OFFICER** *(Default)* | Vikram Mehta | `officer@loanverify.nbfe.org` | `OfficerPassword@123` | Scrutinize documents, trigger verification scans, override fields, recommend approval / request changes |
| **COMPLIANCE** | Pooja Sharma | `compliance@loanverify.nbfe.org` | `CompliancePassword@123` | Review hard stops, sign off on dual-authorization sanctions, verify RBI KYC compliance |
| **ADMIN** | Admin Director | `admin@loanverify.nbfe.org` | `AdminPassword@123` | Inspect microservices health, audit trails, SLA compliance telemetry, ingest new policies |
| **CUSTOMER** | Rajesh Singhania | `customer@apextech.com` | `CustomerPassword@123` | Submit commercial loan applications, track review status, upload clarifications |

---

## 🚀 Quickstart & Local Development

### Prerequisites
- **Python 3.10+** (tested on Python 3.10 - 3.14)
- **Node.js 18+** & **npm 9+**

### 1. Database Initialization & Seeding
From the repository root:
```bash
# Seed users, corporate entities, mock CIBIL facilities, and regulatory KB policies
python apps/api/app/seed/seed_data.py
```

### 2. Run the Backend API (FastAPI)
```bash
cd apps/api
python -m uvicorn app.main:app --reload --port 8000
```
- API Base URL: `http://localhost:8000`
- Interactive OpenAPI Docs: `http://localhost:8000/docs`

### 3. Run the Frontend Web Application (React + Vite)
```bash
cd apps/web
npm run dev
```
- Web Application URL: `http://localhost:5173`

*(The Vite development server is pre-configured to reverse-proxy `/api` requests to `http://127.0.0.1:8000`.)*

---

## 🧪 Testing

### Backend Test Suite (Pytest)
Run the 22 comprehensive backend tests covering security, JWT tokens, deterministic rules, API endpoints, and guardrails:
```bash
cd apps/api
python -m pytest tests/ -v
```

### Frontend Type-Check & Build
```bash
cd apps/web
npm run test
npm run build
```

---

## 📂 Repository Structure

```
RAG/
├── Makefile                      # Make targets (dev, test, seed, lint)
├── package.json                  # Root npm workspace configuration
├── .env                          # Local environment variables & secrets
├── README.md                     # Architecture and documentation
│
├── apps/
│   ├── api/                      # FastAPI Python Backend
│   │   ├── app/
│   │   │   ├── api/v1/           # REST endpoints (auth, apps, kb, audit, admin, etc.)
│   │   │   ├── core/             # Security, JWT, TOTP, encryption, database
│   │   │   ├── interfaces/       # Pluggable vector, storage, OCR, LLM interfaces
│   │   │   ├── models/           # SQLAlchemy ORM models
│   │   │   ├── pipeline/         # Document scanning and OCR extraction pipeline
│   │   │   ├── rag/              # Vector KB service, chunker, guardrails, verifier
│   │   │   ├── rules/            # Deterministic financial rules engine
│   │   │   ├── schemas/          # Pydantic request/response schemas
│   │   │   └── seed/             # Database initialization script
│   │   ├── tests/                # Pytest automated test suites
│   │   └── requirements.txt      # Python dependencies
│   │
│   └── web/                      # React 18 + TypeScript + Vite Frontend
│       ├── src/
│       │   ├── api/              # API client and local mock fallbacks
│       │   ├── components/       # Navbar, ApplicationDetailModal, NewApplicationModal, Icons
│       │   ├── pages/            # ApplicationsPage, KnowledgeBasePage, AuditPage, MetricsPage
│       │   ├── types/            # TypeScript interfaces and domain models
│       │   ├── App.tsx           # Main application state and tab switching
│       │   ├── main.tsx          # Vite React mounting entry
│       │   └── index.css         # Dark-mode glassmorphic design system
│       ├── package.json
│       ├── tsconfig.json
│       └── vite.config.ts
│
└── infra/
    └── docker-compose.yml        # Multi-container orchestration (FastAPI + Vite + Postgres + Redis + Qdrant)
```

---

## 🛡️ License & Regulatory Notice

This software is designed to comply with Reserve Bank of India (RBI) Master Directions for NBFC commercial credit appraisal. All commercial entity and financial data in default seed files is synthetic.
