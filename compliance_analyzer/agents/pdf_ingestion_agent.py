import os
import re
from typing import Dict, Any, List
from compliance_analyzer.mcp_servers import pdf_reader_mcp, vector_database_mcp, bigquery_mcp
from compliance_analyzer.core.database import add_document, add_agent_log

class PDFIngestionAgent:
    def __init__(self):
        pass

    def clean_text(self, text: str) -> str:
        """
        Cleans extra whitespace and formatting anomalies from text.
        """
        if not text:
            return ""
        # Remove null characters and replace excessive spaces/newlines
        text = text.replace('\x00', '')
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def create_chunks(self, pages: List[Dict[str, Any]], chunk_size: int = 1000, overlap: int = 150) -> List[Dict[str, Any]]:
        """
        Splits pages of text into chunks of chunk_size with overlap,
        retaining page numbers and generating chunk IDs.
        """
        chunks = []
        global_chunk_id = 0
        
        for p in pages:
            page_num = p["page_number"]
            raw_text = p["text"]
            cleaned = self.clean_text(raw_text)
            
            if not cleaned:
                continue
                
            # Basic text chunking
            start = 0
            while start < len(cleaned):
                end = start + chunk_size
                chunk_text = cleaned[start:end]
                
                # Try to adjust boundary to space if possible
                if end < len(cleaned):
                    last_space = chunk_text.rfind(' ')
                    if last_space > chunk_size - overlap:
                        end = start + last_space + 1
                        chunk_text = cleaned[start:end]
                
                chunks.append({
                    "chunk_id": global_chunk_id,
                    "page": page_num,
                    "text": chunk_text
                })
                
                global_chunk_id += 1
                start += (len(chunk_text) - overlap) if (len(chunk_text) > overlap) else len(chunk_text)
                
        return chunks

    def ingest_pdf(self, file_path: str, framework: str) -> Dict[str, Any]:
        """
        Performs the full ingestion flow: reads the PDF, chunks the text,
        generates embeddings, stores them, and adds the document record.
        """
        filename = os.path.basename(file_path)
        
        # Log start of ingestion
        bigquery_mcp.save_audit_log("INGEST_START", f"Starting ingestion for file: {filename}")
        
        # Step 1: Read PDF
        pages = pdf_reader_mcp.read_pdf(file_path)
        total_pages = len(pages)
        
        # Step 2: Chunk Text
        chunks = self.create_chunks(pages)
        chunks_count = len(chunks)
        
        # Step 3: Register document in SQLite DB
        doc_id = add_document(
            filename=filename,
            framework=framework,
            file_path=file_path,
            total_pages=total_pages,
            chunks_count=chunks_count
        )
        
        # Step 4: Generate and Store Embeddings
        for chunk in chunks:
            text = chunk["text"]
            page = chunk["page"]
            cid = chunk["chunk_id"]
            
            # Create embedding
            embedding = vector_database_mcp.create_embedding(text)
            
            # Store in Vector DB MCP (Chroma or JSON)
            vector_database_mcp.store_embedding(
                document_id=doc_id,
                chunk_id=cid,
                page=page,
                text=text,
                embedding=embedding
            )
            
        # Log successful completion
        bigquery_mcp.save_audit_log("INGEST_COMPLETE", f"Ingested {filename}: {total_pages} pages, {chunks_count} chunks", doc_id)
        
        # Create initial agent log
        add_agent_log(
            source_agent="System",
            target_agent="PDFIngestionAgent",
            message=f"Uploaded and processed {filename}. Created {chunks_count} chunks across {total_pages} pages.",
            document_id=doc_id
        )
        
        return {
            "document_id": doc_id,
            "document_name": filename,
            "total_pages": total_pages,
            "chunks_created": chunks_count
        }

# Global Instance
_ingestion_agent = PDFIngestionAgent()

def ingest_pdf(file_path: str, framework: str) -> Dict[str, Any]:
    return _ingestion_agent.ingest_pdf(file_path, framework)
