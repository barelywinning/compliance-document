from typing import List, Dict, Any, Optional
import sqlite3
from compliance_analyzer.core.database import add_audit_log, get_audit_logs, get_db_connection

class BigQueryMCPServer:
    def __init__(self):
        pass

    def save_audit_log(self, action: str, details: str, document_id: Optional[int] = None) -> int:
        """
        Saves an audit log entry (mocking BigQuery load).
        """
        return add_audit_log(action, details, document_id)

    def get_audit_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Retrieves the audit trail history.
        """
        return get_audit_logs(limit)

    def generate_statistics(self) -> Dict[str, Any]:
        """
        Queries SQLite to compile compliance statistics.
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        stats = {}
        
        # 1. Total documents
        cursor.execute("SELECT COUNT(*) FROM documents")
        stats["total_documents"] = cursor.fetchone()[0]
        
        # 2. Risk score statistics
        cursor.execute("SELECT AVG(risk_score), MIN(risk_score), MAX(risk_score) FROM compliance_reports")
        risk_row = cursor.fetchone()
        stats["avg_risk_score"] = round(risk_row[0], 2) if risk_row[0] is not None else 0.0
        stats["min_risk_score"] = risk_row[1] if risk_row[1] is not None else 0
        stats["max_risk_score"] = risk_row[2] if risk_row[2] is not None else 0
        
        # 3. Documents by framework
        cursor.execute("SELECT framework, COUNT(*) FROM documents GROUP BY framework")
        stats["framework_distribution"] = {row[0]: row[1] for row in cursor.fetchall()}
        
        # 4. Risk level counts
        cursor.execute("SELECT risk_level, COUNT(*) FROM compliance_reports GROUP BY risk_level")
        stats["risk_level_distribution"] = {row[0]: row[1] for row in cursor.fetchall()}
        
        # 5. Gap counts (mocked categories breakdown from findings/gaps)
        cursor.execute("SELECT gaps FROM compliance_reports")
        gaps_rows = cursor.fetchall()
        total_gaps = 0
        for row in gaps_rows:
            import json
            try:
                g = json.loads(row[0])
                total_gaps += len(g)
            except Exception:
                pass
        stats["total_gaps_identified"] = total_gaps

        conn.close()
        return stats

# Global Instance
_bigquery_mcp = BigQueryMCPServer()

def save_audit_log(action: str, details: str, document_id: Optional[int] = None) -> int:
    return _bigquery_mcp.save_audit_log(action, details, document_id)

def get_audit_history(limit: int = 100) -> List[Dict[str, Any]]:
    return _bigquery_mcp.get_audit_history(limit)

def generate_statistics() -> Dict[str, Any]:
    return _bigquery_mcp.generate_statistics()
