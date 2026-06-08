# Intelligent Compliance Document Analyzer

An enterprise-grade, multi-agent AI system designed for compliance teams to upload policies, audit control parameters, identify security gaps, and compile regulatory reports.

The system utilizes a **Multi-Agent Architecture** with **Model Context Protocol (MCP)** integrations, running a complete **Retrieval-Augmented Generation (RAG)** pipeline.

---

## 🏗️ Multi-Agent Architecture

```mermaid
flowchart TD
    subgraph Frontend [Vite React Client]
        UI[UI Dashboard & Portals]
    end

    subgraph Backend [FastAPI Core Services]
        Coord[Agent Coordinator]
        DB[(SQLite Audit Store)]
    end

    subgraph MCP [Model Context Protocol Servers]
        PDF_MCP[PDF Reader MCP]
        VEC_MCP[Vector Database MCP]
        BQ_MCP[BigQuery Analytical MCP]
    end

    subgraph Agents [Generative AI Agents]
        ING_AG[Ingestion Agent]
        QA_AG[Compliance QA Agent]
        RSK_AG[Risk Assessment Agent]
        REP_AG[Report Generation Agent]
    end

    UI -->|1. Upload PDF & Framework| Coord
    Coord -->|2. Route Job| ING_AG
    ING_AG -->|Extract Text| PDF_MCP
    ING_AG -->|Vector Embeddings| VEC_MCP
    
    UI -->|3. Ask Question| QA_AG
    QA_AG -->|Retrieve Context Chunks| VEC_MCP
    QA_AG -->|Generate Cited Answers| QA_AG

    Coord -->|4. Audit Control Maturity| RSK_AG
    RSK_AG -->|Extract Framework Targets| VEC_MCP
    RSK_AG -->|Analyze Risks & Gaps| RSK_AG
    RSK_AG -->|Save Report Metrics| DB

    Coord -->|5. Compile Report| REP_AG
    REP_AG -->|Build PDF Layout| REP_AG
    REP_AG -->|Serve File| UI

    %% Audit logs tracking
    Agents -->|Log Activity| BQ_MCP
    BQ_MCP -->|Query Stats| UI
```

---

## 🛠️ Technology Stack

* **Frontend**: React SPA, Vite, Tailwind CSS (v3), Recharts (data visualizations), Lucide icons.
* **Backend**: FastAPI (Python), Uvicorn.
* **Database & Vector DB**: SQLite (persistent relational logs), ChromaDB (embeddings vector store) with a resilient JSON fallback search system.
* **AI Engine**: Gemini Generative API (`gemini-1.5-flash` for QA/risk scanning, `text-embedding-004` for vector embeddings). Supports mock fallbacks if an API key is not configured.
* **PDF Processing**: `pdfplumber` (native extractor) & `PyPDF2` fallback; `ReportLab` (premium PDF layout and drawing engine).

---

## 💡 Key Features

### 1. Retrieval-Augmented Generation (RAG) Pipeline
* **PDF Ingestion**: Chunks document text and attaches page numbers and sequence IDs.
* **Semantic Vectorizing**: Generates vector representations of document context.
* **Strict Citations**: Every QA response traces back to the specific context, returning clickable `[Page X, Chunk Y]` citation badges.

### 2. Compliance Framework Selector
* Supported standards: **GDPR**, **HIPAA**, **SOC2**, and **ISO27001**.
* Audits documents against selected standards, flagging present and missing controls.

### 3. Agent-to-Agent Timeline Tracker
* Coordinator log captures step-by-step handoffs between agents (e.g., `PDFIngestionAgent` ➜ `ComplianceAnalysisAgent` ➜ `RiskAssessmentAgent` ➜ `ReportGenerationAgent`).
* Logs are persistent and displayed in a vertical timeline in the UI.

### 4. Side-by-Side Policy Comparison
* Compares two uploaded documents for control overlap and missing guidelines, calculating a percentage compatibility alignment.

### 5. ReportLab PDF Compiler
* Creates multi-page compliance reports with summary headers, risk badges, control breakdowns, gap checklists, recommendations, and "Page X of Y" dynamic page numbering.

---

## 🚀 Quick Start Guide

### Prerequisites
* Python 3.11+
* Node.js 18+

### Setup Environment
1. Copy `.env.example` to `.env` in the root workspace folder:
   ```bash
   copy .env.example .env
   ```
2. (Optional) Insert your Gemini API key in `.env`:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```
   *Note: If no API key is specified, the backend runs in a resilient Mock Mode.*

### Start Backend
1. Install Python requirements:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the FastAPI server:
   ```bash
   python -m uvicorn compliance_analyzer.main:app --reload
   ```
   *The server runs on `http://127.0.0.1:8000`.*

### Start Frontend
1. Navigate to the `frontend` directory:
   ```bash
   cd frontend
   ```
2. Install npm packages:
   ```bash
   npm install
   ```
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
   *The client dashboard opens on `http://localhost:5173`.*

---

## 🧪 Verification & Auditing
To execute the automated end-to-end backend verification test suite (verifying DB, ingestion, embeddings, risk auditing, and report generation):
```bash
python .gemini/antigravity/brain/7c08d3ca-3aed-48c0-b547-3b9e166128f9/scratch/verify_backend.py
```
