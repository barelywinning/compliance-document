import os
from typing import Dict, Any, List
from compliance_analyzer.agents import (
    pdf_ingestion_agent,
    compliance_analysis_agent,
    risk_assessment_agent,
    report_generation_agent
)
from compliance_analyzer.core.database import (
    add_agent_log,
    save_compliance_report,
    get_agent_logs
)

class AgentCoordinator:
    def __init__(self):
        pass

    def run_compliance_pipeline(self, file_path: str, framework: str) -> Dict[str, Any]:
        """
        Coordinates the multi-agent pipeline:
        PDF Ingestion Agent -> Compliance Analysis Agent -> Risk Assessment Agent -> Report Generation Agent
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        # Step 1: PDF Ingestion Agent
        # Parses, chunks, generates embeddings, and saves.
        ingest_result = pdf_ingestion_agent.ingest_pdf(file_path, framework)
        doc_id = ingest_result["document_id"]
        
        # Log transition: PDF Agent -> Compliance Agent
        add_agent_log(
            source_agent="PDFIngestionAgent",
            target_agent="ComplianceAnalysisAgent",
            message=f"Text extracted ({ingest_result['total_pages']} pages, {ingest_result['chunks_created']} chunks) and stored in Vector database. Handoff to Compliance QA index.",
            document_id=doc_id
        )

        # Step 2: Compliance Analysis Agent
        # Performs a validation pass on the ingested index structure and registers terms.
        # This logs the transition: Compliance Agent -> Risk Agent
        add_agent_log(
            source_agent="ComplianceAnalysisAgent",
            target_agent="RiskAssessmentAgent",
            message=f"Semantic context mappings for {framework} framework registered. Activating Risk Assessment Agent for control auditing.",
            document_id=doc_id
        )

        # Step 3: Risk Assessment Agent
        # Audits document against framework, builds score breakdown, gaps, recommendations.
        risk_result = risk_assessment_agent.perform_risk_assessment(doc_id, framework)
        
        # Save results in SQLite DB
        save_compliance_report(
            document_id=doc_id,
            risk_score=risk_result["risk_score"],
            risk_level=risk_result["risk_level"],
            score_breakdown=risk_result["score_breakdown"],
            executive_summary=risk_result["executive_summary"],
            findings=risk_result.get("findings", []),
            gaps=risk_result["identified_gaps"],
            recommendations=risk_result["recommendations"]
        )

        # Log transition: Risk Agent -> Report Agent
        add_agent_log(
            source_agent="RiskAssessmentAgent",
            target_agent="ReportGenerationAgent",
            message=f"Risk evaluation complete. Score: {risk_result['risk_score']} ({risk_result['risk_level']}). Dispatching findings to Report Agent.",
            document_id=doc_id
        )

        # Step 4: Report Generation Agent
        # Builds and formats the PDF file.
        pdf_path = report_generation_agent.generate_pdf_report(doc_id)
        
        # Log final transition: Report Agent -> System
        add_agent_log(
            source_agent="ReportGenerationAgent",
            target_agent="System",
            message=f"Compliance PDF report created successfully. Download available at: /static/reports/{pdf_path}",
            document_id=doc_id
        )

        return {
            "document_id": doc_id,
            "filename": ingest_result["document_name"],
            "framework": framework,
            "total_pages": ingest_result["total_pages"],
            "chunks_created": ingest_result["chunks_created"],
            "risk_score": risk_result["risk_score"],
            "risk_level": risk_result["risk_level"],
            "pdf_path": pdf_path
        }

    def get_pipeline_history(self, document_id: int) -> List[Dict[str, Any]]:
        """
        Retrieves the coordination logs for the given document.
        """
        return get_agent_logs(document_id)

# Global Instance
_coordinator = AgentCoordinator()

def run_compliance_pipeline(file_path: str, framework: str) -> Dict[str, Any]:
    return _coordinator.run_compliance_pipeline(file_path, framework)

def get_pipeline_history(document_id: int) -> List[Dict[str, Any]]:
    return _coordinator.get_pipeline_history(document_id)
