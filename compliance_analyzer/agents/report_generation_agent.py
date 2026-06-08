import os
from datetime import datetime
from typing import Dict, Any

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.pdfgen import canvas

from compliance_analyzer.mcp_servers import bigquery_mcp
from compliance_analyzer.core.database import (
    get_document, get_compliance_report_by_doc, save_compliance_report, add_agent_log, get_db_connection
)

class NumberedCanvas(canvas.Canvas):
    """
    Canvas to perform two-pass rendering for professional 'Page X of Y' footers.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#334155")) # Slate color
        
        # Header (Draw on pages after page 1)
        if self._pageNumber > 1:
            self.drawString(54, 750, "INTELLIGENT COMPLIANCE ANALYZER - AUDIT REPORT")
            self.setStrokeColor(colors.HexColor("#E2E8F0"))
            self.setLineWidth(0.5)
            self.line(54, 742, 558, 742)
            
        # Footer
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.setLineWidth(0.5)
        self.line(54, 45, 558, 45)
        
        self.drawString(54, 32, "CONFIDENTIAL - ENTERPRISE COMPLIANCE AUDIT")
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 32, page_text)
        
        self.restoreState()


class ReportGenerationAgent:
    def __init__(self):
        self.reports_dir = "./compliance_analyzer/static/reports"
        os.makedirs(self.reports_dir, exist_ok=True)

    def generate_pdf_report(self, document_id: int) -> str:
        """
        Creates a PDF report for the given document and returns the relative path.
        """
        doc_info = get_document(document_id)
        report_data = get_compliance_report_by_doc(document_id)
        
        if not doc_info:
            raise ValueError(f"Document {document_id} not found.")
        if not report_data:
            raise ValueError(f"Risk analysis report for Document {document_id} not found. Perform risk audit first.")

        doc_name = doc_info["filename"]
        framework = doc_info["framework"]
        pdf_filename = f"compliance_report_{document_id}.pdf"
        pdf_path = os.path.join(self.reports_dir, pdf_filename)
        
        # Setup ReportLab document
        doc = SimpleDocTemplate(
            pdf_path,
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54
        )
        
        styles = getSampleStyleSheet()
        
        # Define premium custom styles
        primary_color = colors.HexColor("#065F46") # Emerald-800
        secondary_color = colors.HexColor("#0F172A") # Slate-900
        accent_color = colors.HexColor("#059669") # Emerald-600
        text_color = colors.HexColor("#334155") # Slate-700
        
        # Color helper for risk levels
        risk_lvl = report_data["risk_level"].upper()
        if risk_lvl == "HIGH":
            risk_color = colors.HexColor("#991B1B") # Red-800
        elif risk_lvl == "MEDIUM":
            risk_color = colors.HexColor("#9A3412") # Orange-800
        else:
            risk_color = colors.HexColor("#065F46") # Emerald-800

        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=22,
            textColor=secondary_color,
            spaceAfter=8
        )
        
        subtitle_style = ParagraphStyle(
            'ReportSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=11,
            textColor=colors.HexColor("#64748B"),
            spaceAfter=20
        )
        
        h1_style = ParagraphStyle(
            'ReportHeading1',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=14,
            textColor=primary_color,
            spaceBefore=14,
            spaceAfter=8,
            keepWithNext=True
        )

        body_style = ParagraphStyle(
            'ReportBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            textColor=text_color,
            leading=14,
            spaceAfter=8
        )
        
        bullet_style = ParagraphStyle(
            'ReportBullet',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            textColor=text_color,
            leading=14,
            leftIndent=15,
            firstLineIndent=-10,
            spaceAfter=4
        )

        table_header_style = ParagraphStyle(
            'TableHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10,
            textColor=colors.white,
            alignment=1 # Centered
        )

        table_cell_style = ParagraphStyle(
            'TableCell',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            textColor=text_color,
            leading=12
        )

        story = []
        
        # ------------------- PAGE 1: TITLE & COVER BLOCK -------------------
        story.append(Spacer(1, 20))
        story.append(Paragraph("Intelligent Compliance Audit Report", title_style))
        story.append(Paragraph(f"Comprehensive Evaluation against {framework} Standards", subtitle_style))
        story.append(Spacer(1, 10))
        
        # Metadata table
        meta_data = [
            [Paragraph("<b>Document Audited:</b>", body_style), Paragraph(doc_name, body_style)],
            [Paragraph("<b>Compliance Standard:</b>", body_style), Paragraph(framework, body_style)],
            [Paragraph("<b>Audit Date:</b>", body_style), Paragraph(datetime.now().strftime("%B %d, %Y"), body_style)],
            [Paragraph("<b>Total Pages / Chunks:</b>", body_style), Paragraph(f"{doc_info['total_pages']} Pages / {doc_info['chunks_count']} Chunks", body_style)],
        ]
        
        meta_table = Table(meta_data, colWidths=[150, 354])
        meta_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
            ('BACKGROUND', (0,0), (0,-1), colors.HexColor("#F8FAFC")),
            ('PADDING', (0,0), (-1,-1), 8),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 25))
        
        # Risk Score Highlights Table
        score_data = [
            [
                Paragraph("<b>COMPLIANCE RISK SCORE</b>", table_header_style), 
                Paragraph("<b>RISK SEVERITY LEVEL</b>", table_header_style)
            ],
            [
                Paragraph(f"<font size=28 color='{risk_color.hexval()}'><b>{report_data['risk_score']}</b></font><br/><font size=8>scale 0-100</font>", table_header_style),
                Paragraph(f"<font size=16 color='{risk_color.hexval()}'><b>{report_data['risk_level'].upper()}</b></font>", table_header_style)
            ]
        ]
        score_table = Table(score_data, colWidths=[252, 252])
        score_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), primary_color),
            ('BACKGROUND', (0,1), (-1,-1), colors.HexColor("#F1F5F9")),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('PADDING', (0,0), (-1,-1), 12),
            ('BOX', (0,0), (-1,-1), 1.5, risk_color),
        ]))
        story.append(score_table)
        story.append(Spacer(1, 25))
        
        # ------------------- SECTION 2: EXECUTIVE SUMMARY -------------------
        story.append(Paragraph("Executive Summary", h1_style))
        exec_summary = report_data.get("executive_summary", {})
        maturity = exec_summary.get("compliance_maturity", "N/A")
        story.append(Paragraph(f"<b>Compliance Maturity:</b> {maturity}", body_style))
        story.append(Spacer(1, 8))
        
        # Strengths & Weaknesses side-by-side
        strengths = exec_summary.get("strengths", [])
        weaknesses = exec_summary.get("weaknesses", [])
        
        strengths_html = "<br/>".join([f"• {s}" for s in strengths]) if strengths else "None noted."
        weaknesses_html = "<br/>".join([f"• {w}" for w in weaknesses]) if weaknesses else "None noted."
        
        sw_data = [
            [Paragraph("<b>Key Strengths</b>", table_header_style), Paragraph("<b>Key Weaknesses / Gaps</b>", table_header_style)],
            [Paragraph(strengths_html, table_cell_style), Paragraph(weaknesses_html, table_cell_style)]
        ]
        sw_table = Table(sw_data, colWidths=[246, 246])
        sw_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (0,0), colors.HexColor("#065F46")),
            ('BACKGROUND', (1,0), (1,0), colors.HexColor("#991B1B")),
            ('BACKGROUND', (0,1), (-1,-1), colors.HexColor("#F8FAFC")),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('PADDING', (0,0), (-1,-1), 10),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E1")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ]))
        story.append(sw_table)
        story.append(PageBreak())
        
        # ------------------- SECTION 3: DETAILED COMPLIANCE FINDINGS -------------------
        story.append(Paragraph("Detailed Compliance Findings", h1_style))
        story.append(Paragraph("The document was audited across four primary controls sub-domains. Below is the maturity score breakdown for each area (where 100 represents full control presence/compliance).", body_style))
        story.append(Spacer(1, 10))
        
        # Breakdown Table
        breakdown = report_data.get("score_breakdown", {})
        
        # Calculate color-coded status based on breakdown score
        def get_maturity_label(score):
            if score >= 80:
                return "<font color='#065F46'><b>High</b></font>"
            elif score >= 50:
                return "<font color='#9A3412'><b>Medium</b></font>"
            else:
                return "<font color='#991B1B'><b>Low</b></font>"
                
        bd_data = [
            [
                Paragraph("<b>Sub-Domain Control Area</b>", table_header_style),
                Paragraph("<b>Maturity Score (0-100)</b>", table_header_style),
                Paragraph("<b>Maturity Level</b>", table_header_style)
            ],
            [Paragraph("Access Control", table_cell_style), Paragraph(str(breakdown.get("access_control", 0)), table_cell_style), Paragraph(get_maturity_label(breakdown.get("access_control", 0)), table_cell_style)],
            [Paragraph("Incident Response", table_cell_style), Paragraph(str(breakdown.get("incident_response", 0)), table_cell_style), Paragraph(get_maturity_label(breakdown.get("incident_response", 0)), table_cell_style)],
            [Paragraph("Data Retention", table_cell_style), Paragraph(str(breakdown.get("data_retention", 0)), table_cell_style), Paragraph(get_maturity_label(breakdown.get("data_retention", 0)), table_cell_style)],
            [Paragraph("Encryption Standards", table_cell_style), Paragraph(str(breakdown.get("encryption", 0)), table_cell_style), Paragraph(get_maturity_label(breakdown.get("encryption", 0)), table_cell_style)],
        ]
        
        bd_table = Table(bd_data, colWidths=[204, 150, 150])
        bd_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1E293B")),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('ALIGN', (0,1), (0,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('PADDING', (0,0), (-1,-1), 8),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ]))
        story.append(bd_table)
        story.append(Spacer(1, 15))
        
        # Gaps list
        story.append(Paragraph("Identified Gaps & Vulnerabilities", ParagraphStyle('Subheading', parent=h1_style, fontSize=12)))
        gaps = report_data.get("gaps", [])
        if not gaps:
            story.append(Paragraph("No major compliance gaps were identified.", body_style))
        else:
            for gap in gaps:
                story.append(Paragraph(f"• {gap}", bullet_style))
        story.append(Spacer(1, 15))
        
        # ------------------- SECTION 4: ACTIONS & RECOMMENDATIONS -------------------
        story.append(Paragraph("Actionable Recommendations", h1_style))
        story.append(Paragraph("To reduce overall risk scores and align closer with target compliance frameworks, execute the following actions:", body_style))
        story.append(Spacer(1, 8))
        
        recs = report_data.get("recommendations", [])
        if not recs:
            story.append(Paragraph("No recommendations generated. Policies appear fully aligned.", body_style))
        else:
            for rec in recs:
                story.append(Paragraph(f"• {rec}", bullet_style))
                
        story.append(Spacer(1, 30))
        
        # Sign-off block
        sign_block = [
            [Paragraph("<b>Audit Prepared By:</b>", body_style), Paragraph("<b>Authorized Sign-off:</b>", body_style)],
            [Paragraph("Intelligent Compliance Multi-Agent Coordinator", body_style), Paragraph("_____________________________", body_style)]
        ]
        sign_table = Table(sign_block, colWidths=[252, 252])
        sign_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('PADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(KeepTogether(sign_table))
        
        # Build document
        doc.build(story, canvasmaker=NumberedCanvas)
        
        # Update PDF path in SQLite
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE compliance_reports SET pdf_path = ? WHERE document_id = ?", (pdf_filename, document_id))
        conn.commit()
        conn.close()
        
        # Log agent communication transition and completion
        add_agent_log(
            source_agent="ReportGenerationAgent",
            target_agent="System",
            message=f"PDF report generated: static/reports/{pdf_filename}",
            document_id=document_id
        )
        
        bigquery_mcp.save_audit_log(
            action="REPORT_GENERATE",
            details=f"Generated PDF audit report for Document {document_id}",
            document_id=document_id
        )
        
        return pdf_filename

# Global Instance
_report_agent = ReportGenerationAgent()

def generate_pdf_report(document_id: int) -> str:
    return _report_agent.generate_pdf_report(document_id)
