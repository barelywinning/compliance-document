import sqlite3
import os
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

SQLITE_DB_PATH = os.getenv("SQLITE_DB_PATH", "./compliance.db")

def get_db_connection():
    conn = sqlite3.connect(SQLITE_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    # Ensure directory exists
    db_dir = os.path.dirname(SQLITE_DB_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Documents Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        framework TEXT NOT NULL,
        upload_time TEXT NOT NULL,
        total_pages INTEGER DEFAULT 0,
        chunks_count INTEGER DEFAULT 0,
        file_path TEXT NOT NULL
    )
    """)
    
    # 2. Audit Logs Table (Mock BigQuery backend store)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        action TEXT NOT NULL,
        details TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        document_id INTEGER
    )
    """)
    
    # 3. Agent Communication Logs Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS agent_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_agent TEXT NOT NULL,
        target_agent TEXT NOT NULL,
        message TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        document_id INTEGER
    )
    """)
    
    # 4. Compliance Reports Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS compliance_reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        document_id INTEGER NOT NULL,
        risk_score INTEGER NOT NULL,
        risk_level TEXT NOT NULL,
        score_breakdown TEXT NOT NULL, -- JSON string
        executive_summary TEXT NOT NULL, -- JSON string or text
        findings TEXT NOT NULL, -- JSON string
        gaps TEXT NOT NULL, -- JSON string
        recommendations TEXT NOT NULL, -- JSON string
        pdf_path TEXT,
        timestamp TEXT NOT NULL,
        FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE
    )
    """)
    
    # 5. Document Comparisons Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS document_comparisons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doc_a_id INTEGER NOT NULL,
        doc_b_id INTEGER NOT NULL,
        similarities TEXT NOT NULL, -- JSON string
        missing_controls TEXT NOT NULL, -- JSON string
        coverage_score REAL NOT NULL,
        timestamp TEXT NOT NULL,
        FOREIGN KEY (doc_a_id) REFERENCES documents (id) ON DELETE CASCADE,
        FOREIGN KEY (doc_b_id) REFERENCES documents (id) ON DELETE CASCADE
    )
    """)
    
    conn.commit()
    conn.close()

# Helper Functions
def add_document(filename: str, framework: str, file_path: str, total_pages: int = 0, chunks_count: int = 0) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()
    upload_time = datetime.now().isoformat()
    cursor.execute(
        "INSERT INTO documents (filename, framework, upload_time, total_pages, chunks_count, file_path) VALUES (?, ?, ?, ?, ?, ?)",
        (filename, framework, upload_time, total_pages, chunks_count, file_path)
    )
    doc_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return doc_id

def get_all_documents():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM documents ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_document(doc_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def add_audit_log(action: str, details: str, document_id: int = None) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()
    timestamp = datetime.now().isoformat()
    cursor.execute(
        "INSERT INTO audit_logs (action, details, timestamp, document_id) VALUES (?, ?, ?, ?)",
        (action, details, timestamp, document_id)
    )
    log_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return log_id

def get_audit_logs(limit: int = 100):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_agent_log(source_agent: str, target_agent: str, message: str, document_id: int = None) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()
    timestamp = datetime.now().isoformat()
    cursor.execute(
        "INSERT INTO agent_logs (source_agent, target_agent, message, timestamp, document_id) VALUES (?, ?, ?, ?, ?)",
        (source_agent, target_agent, message, timestamp, document_id)
    )
    log_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return log_id

def get_agent_logs(document_id: int = None):
    conn = get_db_connection()
    cursor = conn.cursor()
    if document_id:
        cursor.execute("SELECT * FROM agent_logs WHERE document_id = ? ORDER BY id ASC", (document_id,))
    else:
        cursor.execute("SELECT * FROM agent_logs ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def save_compliance_report(document_id: int, risk_score: int, risk_level: str, score_breakdown: dict, 
                           executive_summary: dict, findings: list, gaps: list, recommendations: list, 
                           pdf_path: str = None) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()
    timestamp = datetime.now().isoformat()
    
    # Format collections as JSON string
    breakdown_str = json.dumps(score_breakdown)
    summary_str = json.dumps(executive_summary)
    findings_str = json.dumps(findings)
    gaps_str = json.dumps(gaps)
    recs_str = json.dumps(recommendations)
    
    cursor.execute(
        """INSERT INTO compliance_reports 
           (document_id, risk_score, risk_level, score_breakdown, executive_summary, findings, gaps, recommendations, pdf_path, timestamp) 
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (document_id, risk_score, risk_level, breakdown_str, summary_str, findings_str, gaps_str, recs_str, pdf_path, timestamp)
    )
    report_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return report_id

def get_compliance_report_by_doc(document_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM compliance_reports WHERE document_id = ? ORDER BY id DESC LIMIT 1", (document_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    
    report = dict(row)
    # Parse JSON fields
    report['score_breakdown'] = json.loads(report['score_breakdown'])
    report['executive_summary'] = json.loads(report['executive_summary'])
    report['findings'] = json.loads(report['findings'])
    report['gaps'] = json.loads(report['gaps'])
    report['recommendations'] = json.loads(report['recommendations'])
    return report

def save_document_comparison(doc_a_id: int, doc_b_id: int, similarities: list, missing_controls: list, coverage_score: float) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()
    timestamp = datetime.now().isoformat()
    
    sim_str = json.dumps(similarities)
    missing_str = json.dumps(missing_controls)
    
    cursor.execute(
        """INSERT INTO document_comparisons 
           (doc_a_id, doc_b_id, similarities, missing_controls, coverage_score, timestamp) 
           VALUES (?, ?, ?, ?, ?, ?)""",
        (doc_a_id, doc_b_id, sim_str, missing_str, coverage_score, timestamp)
    )
    comp_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return comp_id

def get_document_comparisons():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.*, d1.filename as doc_a_name, d2.filename as doc_b_name 
        FROM document_comparisons c
        JOIN documents d1 ON c.doc_a_id = d1.id
        JOIN documents d2 ON c.doc_b_id = d2.id
        ORDER BY c.id DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    
    comparisons = []
    for r in rows:
        d = dict(r)
        d['similarities'] = json.loads(d['similarities'])
        d['missing_controls'] = json.loads(d['missing_controls'])
        comparisons.append(d)
    return comparisons

# Initialize DB on import
init_db()
print(f"Database initialized at {SQLITE_DB_PATH}")
