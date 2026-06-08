import os
import shutil
from typing import List, Dict, Any
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# Import core models and logic
from compliance_analyzer.core.database import (
    get_all_documents, get_document, get_compliance_report_by_doc, get_agent_logs, get_document_comparisons
)
from compliance_analyzer.core.models import (
    QuestionRequest, QuestionResponse, RiskAnalysisRequest, RiskAnalysisResponse,
    CompareRequest, CompareResponse, DashboardStatsResponse, AgentLogResponse
)
from compliance_analyzer.core.agent_coordinator import run_compliance_pipeline
from compliance_analyzer.agents import compliance_analysis_agent, risk_assessment_agent, document_comparison_agent, report_generation_agent
from compliance_analyzer.mcp_servers import bigquery_mcp

app = FastAPI(
    title="Intelligent Compliance Document Analyzer API",
    description="Multi-agent compliance auditing, risk assessment, and document comparison engine",
    version="1.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend host
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directory paths
UPLOAD_DIR = "./uploads"
STATIC_DIR = "./compliance_analyzer/static"
REPORTS_DIR = os.path.join(STATIC_DIR, "reports")

# Ensure directories exist
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

# Mount static files to serve generated PDF reports
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "intelligent-compliance-analyzer"}

@app.post("/api/upload_document")
def upload_document(
    file: UploadFile = File(...),
    framework: str = Form("SOC2")
):
    """
    Uploads a compliance PDF, triggers the ingestion, chunking, embedding,
    and auditing pipeline automatically via the Agent Coordinator.
    """
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    
    # Save file locally
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {str(e)}")
        
    # Run multi-agent pipeline
    try:
        result = run_compliance_pipeline(file_path, framework)
        return result
    except Exception as e:
        # Cleanup file if pipeline fails
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Pipeline execution failed: {str(e)}")

@app.post("/api/ask_question", response_model=QuestionResponse)
def ask_question(request: QuestionRequest):
    """
    RAG-based Question Answering endpoint. Semantically searches the vector db
    for top 5 chunks and returns a cited response.
    """
    try:
        result = compliance_analysis_agent.ask_question(
            document_id=request.document_id,
            question=request.question
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Q&A search failed: {str(e)}")

@app.post("/api/analyze_risk", response_model=RiskAnalysisResponse)
def analyze_risk(request: RiskAnalysisRequest):
    """
    Triggers risk assessment for a specific document against a framework.
    """
    try:
        report = risk_assessment_agent.perform_risk_assessment(
            document_id=request.document_id,
            framework=request.framework
        )
        # Add document metadata back into response
        report["document_id"] = request.document_id
        report["framework"] = request.framework
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Risk audit failed: {str(e)}")

@app.post("/api/compare_documents", response_model=CompareResponse)
def compare_documents(request: CompareRequest):
    """
    Compares two uploaded documents and returns similarity mapping, missing controls,
    and compliance coverage score.
    """
    try:
        result = document_comparison_agent.compare_documents(
            doc_a_id=request.doc_a_id,
            doc_b_id=request.doc_b_id
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document comparison failed: {str(e)}")

@app.post("/api/generate_report")
def generate_report(document_id: int):
    """
    Generates and saves the PDF report for the given document, returning the download filename.
    """
    try:
        pdf_filename = report_generation_agent.generate_pdf_report(document_id)
        return {"status": "success", "pdf_path": f"/static/reports/{pdf_filename}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report PDF compilation failed: {str(e)}")

@app.get("/api/documents")
def get_documents():
    """
    Retrieves all uploaded documents with basic metadata.
    """
    try:
        docs = get_all_documents()
        # Enrich documents with risk scores if they exist
        enriched_docs = []
        for doc in docs:
            report = get_compliance_report_by_doc(doc["id"])
            doc_data = dict(doc)
            if report:
                doc_data["risk_score"] = report["risk_score"]
                doc_data["risk_level"] = report["risk_level"]
            else:
                doc_data["risk_score"] = None
                doc_data["risk_level"] = "Pending"
            enriched_docs.append(doc_data)
        return enriched_docs
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch documents: {str(e)}")

@app.get("/api/documents/{doc_id}/timeline", response_model=List[AgentLogResponse])
def get_document_timeline(doc_id: int):
    """
    Retrieves agent-to-agent communication logs for a specific document.
    """
    try:
        logs = get_agent_logs(doc_id)
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve timeline: {str(e)}")

@app.get("/api/dashboard", response_model=DashboardStatsResponse)
def get_dashboard():
    """
    Aggregates global compliance metrics, audit tallies, and recent activity.
    """
    try:
        stats = bigquery_mcp.generate_statistics()
        docs = get_documents()
        
        # Calculate coverage average
        coverage_total = 0.0
        comparisons = get_document_comparisons()
        if comparisons:
            coverage_total = sum(c["coverage_score"] for c in comparisons) / len(comparisons)
        else:
            # Fallback average if no comparisons but reports exist
            reports = []
            for d in docs:
                rep = get_compliance_report_by_doc(d["id"])
                if rep:
                    # Score breakdown average
                    bd = rep["score_breakdown"]
                    avg_score = sum(bd.values()) / len(bd) if bd else 0.0
                    reports.append(avg_score)
            coverage_total = sum(reports) / len(reports) if reports else 0.0

        # Compile recent activities from audit logs
        audit_history = bigquery_mcp.get_audit_history(limit=5)
        
        return {
            "total_documents": stats.get("total_documents", 0),
            "avg_risk_score": stats.get("avg_risk_score", 0.0),
            "critical_gaps_count": stats.get("total_gaps_identified", 0),
            "compliance_coverage": round(coverage_total, 2),
            "recent_activity": audit_history
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Dashboard aggregation failed: {str(e)}")

@app.get("/api/audit_logs", response_model=List[Dict[str, Any]])
def get_audit_trail(limit: int = 50):
    """
    Exposes raw audit logs (BigQuery MCP backed) to display in the UI.
    """
    try:
        return bigquery_mcp.get_audit_history(limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch audit logs: {str(e)}")
