"""Documentation tools for the Documentation Expert agent."""

import json
from langchain_core.tools import tool


@tool
def get_doc_by_keyword(keyword: str) -> str:
    """Get documentation by exact keyword match. Use for specific lookups like 'HbA1c', 'procedure', 'lab interface'."""
    result = {
        "source": "docs_agent",
        "tool": "get_doc_by_keyword",
        "keyword": keyword,
        "matches": [
            {
                "doc_id": "DOC-2024-PROC-001",
                "title": "Building Procedure Records",
                "match_location": "Title, Section 2.3",
                "type": "Build Guide",
                "updated": "2024-01-15",
                "summary": "Step-by-step guide for creating procedure master file entries",
            },
            {
                "doc_id": "DOC-2024-LAB-045",
                "title": "Laboratory Interface Configuration",
                "match_location": f"Section 4.1 '{keyword} Configuration'",
                "type": "Technical Guide",
                "updated": "2024-02-01",
                "summary": "HL7 interface setup for lab result routing",
            },
        ],
    }
    return json.dumps(result, indent=2)


@tool
def search_docs(query: str) -> str:
    """Semantic search across documentation. Returns ranked document IDs with relevance scores."""
    result = {
        "source": "docs_agent",
        "tool": "search_docs",
        "query": query,
        "results": [
            {
                "doc_id": "DOC-2024-PROC-001",
                "title": "Building Procedure Records",
                "score": 0.92,
                "highlights": ["Procedure records define clinical workflows", "Required fields: Name, Category, Components"],
            },
            {
                "doc_id": "DOC-2024-HBA1C-002",
                "title": "HbA1c Test Configuration",
                "score": 0.87,
                "highlights": ["Hemoglobin A1c measures average blood glucose", "Lab interface requirements in section 3.2"],
            },
            {
                "doc_id": "RN-2024.1-034",
                "title": "Release Notes: Lab Enhancements",
                "score": 0.71,
                "highlights": ["Simplified procedure-to-lab mapping", "Auto-interpretation for common tests"],
            },
            {
                "doc_id": "DOC-2024-LAB-045",
                "title": "Lab Interface Guide",
                "score": 0.68,
                "highlights": ["HL7 message configuration", "Result routing and validation"],
            },
        ],
    }
    return json.dumps(result, indent=2)
