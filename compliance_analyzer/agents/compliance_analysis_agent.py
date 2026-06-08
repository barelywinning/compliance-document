import os
import json
from typing import List, Dict, Any
from compliance_analyzer.mcp_servers import vector_database_mcp, bigquery_mcp
from compliance_analyzer.core.database import add_agent_log

# Attempt to import google-generativeai
GEMINI_AVAILABLE = False
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    pass

class ComplianceAnalysisAgent:
    def __init__(self):
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    def format_context(self, hits: List[Dict[str, Any]]) -> str:
        """
        Formats retrieved vector database hits into a readable context block.
        """
        context_parts = []
        for hit in hits:
            meta = hit["metadata"]
            page = meta.get("page", "?")
            chunk_id = meta.get("chunk_id", "?")
            text = hit["text"]
            context_parts.append(
                f"[Source: Page {page}, Chunk {chunk_id}]\nContent: {text}\n---"
            )
        return "\n\n".join(context_parts)

    def ask_question(self, document_id: int, question: str) -> Dict[str, Any]:
        """
        Runs RAG: similarity search for top 5 chunks, builds context,
        calls Gemini API for a cited answer, and returns structured QA response.
        """
        # Step 1: Retrieve top 5 chunks via Vector DB MCP
        hits = vector_database_mcp.similarity_search(query_text=question, limit=5, document_id=document_id)
        
        # Step 2: Extract source citations
        sources = []
        for hit in hits:
            meta = hit["metadata"]
            sources.append({
                "page": int(meta.get("page", 1)),
                "chunk_id": int(meta.get("chunk_id", 0)),
                "content_snippet": hit["text"][:150] + "..." if len(hit["text"]) > 150 else hit["text"]
            })
            
        context_str = self.format_context(hits)
        
        # Step 3: Run generative QA
        answer_text = ""
        confidence_score = 0.5
        
        # Check API configuration
        api_key = os.getenv("GEMINI_API_KEY", "")
        if GEMINI_AVAILABLE and api_key and hits:
            try:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(self.model_name)
                
                prompt = f"""You are a senior compliance auditor and AI assistant. 
Answer the following user question using ONLY the provided document context chunks. 
Every key assertion in your answer must include an inline citation indicating its source page and chunk id in the exact format: [Page X, Chunk Y]. 
Do not use external information. If the context does not contain the answer, state that the information is not present in the provided context and set confidence_score to 0.0.

Retrieved Context Chunks:
{context_str}

User Question:
{question}

You must return a JSON response matching this exact structure:
{{
  "answer": "Write your detailed compliance-focused answer here, using [Page X, Chunk Y] citations.",
  "confidence_score": 0.95
}}
"""
                response = model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                
                # Parse JSON output
                res_json = json.loads(response.text.strip())
                answer_text = res_json.get("answer", "")
                confidence_score = float(res_json.get("confidence_score", 0.5))
                
            except Exception as e:
                print(f"[Gemini QA Failed]: {e}. Falling back to keyword mock QA.")
                answer_text, confidence_score = self._generate_mock_qa(question, hits)
        else:
            # Fallback mock response
            answer_text, confidence_score = self._generate_mock_qa(question, hits)
            
        # Log agent-to-agent details
        add_agent_log(
            source_agent="PDFIngestionAgent",
            target_agent="ComplianceAnalysisAgent",
            message=f"Received user query: '{question}'. Performed similarity search on Document {document_id}.",
            document_id=document_id
        )
        
        bigquery_mcp.save_audit_log(
            action="COMPLIANCE_QA", 
            details=f"Answered compliance question: '{question}' with confidence {confidence_score}", 
            document_id=document_id
        )
        
        return {
            "answer": answer_text,
            "sources": sources,
            "confidence_score": confidence_score
        }

    def _generate_mock_qa(self, question: str, hits: List[Dict[str, Any]]) -> tuple:
        """
        Generates a readable mock response based on search hits for stability.
        """
        if not hits:
            return "No text context was found for this document. Please ensure it has been ingested properly.", 0.0
            
        # Try to build a mock answer from the top hit
        top_hit = hits[0]
        meta = top_hit["metadata"]
        page = meta.get("page", 1)
        chunk_id = meta.get("chunk_id", 0)
        
        answer = f"Based on the analysis of the document (specifically [Page {page}, Chunk {chunk_id}]), the system found reference to policies matching your query '{question}'. Here is a snippet of the most relevant section: \"{top_hit['text'][:200]}...\". (Note: To enable full AI response generation, please configure a valid GEMINI_API_KEY in the environment)."
        return answer, 0.75

# Global Instance
_analysis_agent = ComplianceAnalysisAgent()

def ask_question(document_id: int, question: str) -> Dict[str, Any]:
    return _analysis_agent.ask_question(document_id, question)
