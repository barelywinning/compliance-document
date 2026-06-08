import os
from typing import List, Dict, Any

# Fallback structure for robust processing
import pdfplumber
from PyPDF2 import PdfReader

class PDFReaderMCPServer:
    def __init__(self):
        pass

    def read_pdf(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Reads the PDF and returns a list of page dicts containing 'page_number' and 'text'.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found at {file_path}")
            
        pages_content = []
        
        # Try pdfplumber first
        try:
            with pdfplumber.open(file_path) as pdf:
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text()
                    pages_content.append({
                        "page_number": i + 1,
                        "text": text or ""
                    })
            return pages_content
        except Exception as e:
            print(f"[pdfplumber failed, falling back to PyPDF2]: {e}")
            
        # Fallback to PyPDF2
        try:
            reader = PdfReader(file_path)
            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                pages_content.append({
                    "page_number": i + 1,
                    "text": text or ""
                })
            return pages_content
        except Exception as e:
            print(f"[PyPDF2 failed as well]: {e}")
            raise RuntimeError(f"Failed to read PDF with both pdfplumber and PyPDF2: {str(e)}")

    def extract_pages(self, file_path: str, page_numbers: List[int]) -> List[Dict[str, Any]]:
        """
        Extracts specific page numbers from the PDF.
        """
        all_pages = self.read_pdf(file_path)
        return [p for p in all_pages if p["page_number"] in page_numbers]

    def extract_text(self, file_path: str) -> str:
        """
        Extracts all text from the PDF as a single concatenated string.
        """
        pages = self.read_pdf(file_path)
        return "\n\n".join([p["text"] for p in pages])

# Instantiate a global instance for easy import, mimicking MCP tools exposure
_mcp_server = PDFReaderMCPServer()

def read_pdf(file_path: str) -> List[Dict[str, Any]]:
    return _mcp_server.read_pdf(file_path)

def extract_pages(file_path: str, page_numbers: List[int]) -> List[Dict[str, Any]]:
    return _mcp_server.extract_pages(file_path, page_numbers)

def extract_text(file_path: str) -> str:
    return _mcp_server.extract_text(file_path)
