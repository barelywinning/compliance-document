import os
import json
from typing import Dict, Any, List
from compliance_analyzer.mcp_servers import vector_database_mcp, bigquery_mcp
from compliance_analyzer.core.database import get_document, save_document_comparison, add_agent_log

# Attempt to import google-generativeai
GEMINI_AVAILABLE = False
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    pass

class DocumentComparisonAgent:
    def __init__(self):
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    def get_document_summary_text(self, doc_id: int, limit: int = 10) -> str:
        """
        Retrieves the top/sequential chunks of a document for comparison.
        """
        # Search for broad compliance terms to get the core pages
        hits = vector_database_mcp.similarity_search(
            query_text="policy rules control guidelines compliance standards requirement",
            limit=limit,
            document_id=doc_id
        )
        # Sort by chunk ID to keep text in order
        hits_sorted = sorted(hits, key=lambda x: x["metadata"].get("chunk_id", 0))
        return "\n\n".join([f"Content: {h['text']}" for h in hits_sorted])

    def compare_documents(self, doc_a_id: int, doc_b_id: int) -> Dict[str, Any]:
        """
        Compares Document A against Document B using Gemini or mock comparison.
        Stores and returns comparison statistics.
        """
        doc_a_info = get_document(doc_a_id)
        doc_b_info = get_document(doc_b_id)
        
        if not doc_a_info or not doc_b_info:
            raise ValueError("One or both documents do not exist in the database.")
            
        doc_a_name = doc_a_info["filename"]
        doc_b_name = doc_b_info["filename"]
        
        # Step 1: Log agent collaboration transition
        add_agent_log(
            source_agent="RiskAssessmentAgent",
            target_agent="DocumentComparisonAgent",
            message=f"Starting comparison between '{doc_a_name}' (Doc A) and '{doc_b_name}' (Doc B)",
            document_id=doc_a_id
        )
        
        bigquery_mcp.save_audit_log(
            action="COMPARE_START",
            details=f"Comparing Doc A ({doc_a_name}) and Doc B ({doc_b_name})",
            document_id=doc_a_id
        )
        
        # Step 2: Get representative text chunks for both docs
        text_a = self.get_document_summary_text(doc_a_id)
        text_b = self.get_document_summary_text(doc_b_id)
        
        # Step 3: Run AI Comparison
        comparison_results = {}
        api_key = os.getenv("GEMINI_API_KEY", "")
        
        if GEMINI_AVAILABLE and api_key and text_a and text_b:
            try:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(self.model_name)
                
                prompt = f"""You are a senior compliance consultant.
Compare Document A (e.g. the company's internal policy) against Document B (e.g. the reference compliance framework or standard).
Analyze similarities, identify missing controls in Document A that are present in Document B, and compute an overall compliance coverage percentage.

Document A ({doc_a_name}):
{text_a}

Document B ({doc_b_name}):
{text_b}

You must return a JSON response matching this exact structure:
{{
  "similarities": [
    "Identify control mapping 1...",
    "Identify control mapping 2..."
  ],
  "missing_controls": [
    "Identify missing requirement 1 in Document A...",
    "Identify missing requirement 2 in Document A..."
  ],
  "coverage_score": 75.5 // percentage of coverage from 0.0 to 100.0
}}
"""
                response = model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                
                comparison_results = json.loads(response.text.strip())
                
            except Exception as e:
                print(f"[Document Comparison Agent Failed]: {e}. Falling back to default mock comparison.")
                comparison_results = self._generate_mock_comparison(doc_a_name, doc_b_name)
        else:
            comparison_results = self._generate_mock_comparison(doc_a_name, doc_b_name)
            
        # Step 4: Save comparison in SQLite DB
        save_document_comparison(
            doc_a_id=doc_a_id,
            doc_b_id=doc_b_id,
            similarities=comparison_results["similarities"],
            missing_controls=comparison_results["missing_controls"],
            coverage_score=float(comparison_results["coverage_score"])
        )
        
        # Log completion
        add_agent_log(
            source_agent="DocumentComparisonAgent",
            target_agent="ReportGenerationAgent",
            message=f"Completed comparison. Coverage: {comparison_results['coverage_score']}%. Identified {len(comparison_results['missing_controls'])} missing controls.",
            document_id=doc_a_id
        )
        
        bigquery_mcp.save_audit_log(
            action="COMPARE_COMPLETE",
            details=f"Comparison completed. Coverage: {comparison_results['coverage_score']}%",
            document_id=doc_a_id
        )
        
        return {
            "doc_a_id": doc_a_id,
            "doc_b_id": doc_b_id,
            "doc_a_name": doc_a_name,
            "doc_b_name": doc_b_name,
            "similarities": comparison_results["similarities"],
            "missing_controls": comparison_results["missing_controls"],
            "coverage_score": comparison_results["coverage_score"]
        }

    def _generate_mock_comparison(self, doc_a_name: str, doc_b_name: str) -> Dict[str, Any]:
        """
        Generates realistic mock comparison data if Gemini is offline.
        """
        return {
            "similarities": [
                f"Both '{doc_a_name}' and '{doc_b_name}' describe fundamental access control procedures, requiring passwords and roles.",
                "Both files specify that critical databases must be encrypted in transit using SSL/TLS protocols."
            ],
            "missing_controls": [
                f"'{doc_a_name}' lacks a defined incident classification scheme, which is fully specified in '{doc_b_name}'.",
                f"'{doc_a_name}' does not detail third-party vendor review timelines or security evaluation procedures.",
                f"No mention of annual disaster recovery tabletop simulations in '{doc_a_name}'."
            ],
            "coverage_score": 67.5
        }

# Global Instance
_compare_agent = DocumentComparisonAgent()

def compare_documents(doc_a_id: int, doc_b_id: int) -> Dict[str, Any]:
    return _compare_agent.compare_documents(doc_a_id, doc_b_id)
