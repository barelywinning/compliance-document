from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any

class QuestionRequest(BaseModel):
    document_id: int
    question: str

class SourceCitation(BaseModel):
    page: int
    chunk_id: int
    content_snippet: str

class QuestionResponse(BaseModel):
    answer: str
    sources: List[SourceCitation]
    confidence_score: float

class RiskAnalysisRequest(BaseModel):
    document_id: int
    framework: str

class ScoreBreakdown(BaseModel):
    access_control: int
    incident_response: int
    data_retention: int
    encryption: int

class ExecutiveSummary(BaseModel):
    compliance_maturity: str
    strengths: List[str]
    weaknesses: List[str]
    overall_risk: str

class RiskAnalysisResponse(BaseModel):
    document_id: int
    framework: str
    risk_score: int
    risk_level: str
    score_breakdown: ScoreBreakdown
    executive_summary: ExecutiveSummary
    identified_gaps: List[str]
    recommendations: List[str]

class CompareRequest(BaseModel):
    doc_a_id: int
    doc_b_id: int

class CompareResponse(BaseModel):
    doc_a_id: int
    doc_b_id: int
    doc_a_name: str
    doc_b_name: str
    similarities: List[str]
    missing_controls: List[str]
    coverage_score: float

class DashboardStatsResponse(BaseModel):
    total_documents: int
    avg_risk_score: float
    critical_gaps_count: int
    compliance_coverage: float
    recent_activity: List[Dict[str, Any]]

class AgentLogResponse(BaseModel):
    id: int
    source_agent: str
    target_agent: str
    message: str
    timestamp: str
    document_id: Optional[int] = None
