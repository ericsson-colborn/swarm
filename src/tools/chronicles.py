"""Chronicles tools for the Chronicles Expert agent."""

import json
from langchain_core.tools import tool


@tool
def get_ini_metadata(ini: str) -> str:
    """Get metadata for a specific INI (record type). Example: get_ini_metadata('EAP')"""
    result = {
        "source": "chronicles_agent",
        "tool": "get_ini_metadata",
        "ini": ini.upper(),
        "record_type": f"{ini.upper()} (Procedure Master)",
        "global": f"^{ini.upper()}",
        "description": "Master file for procedure definitions",
        "key_fields": [
            {"id": ".01", "name": "Procedure Name", "type": "Free text", "required": True, "indexed": True},
            {"id": ".02", "name": "Category", "type": f"Pointer to {ini.upper()}_CATEGORY"},
            {"id": ".03", "name": "Status", "type": "Set: A=Active, I=Inactive"},
            {"id": "1", "name": "Components", "type": f"Multiple, pointer to {ini.upper()}_COMPONENT"},
            {"id": "2", "name": "Default Order Set", "type": "Pointer to ORD_SET"},
            {"id": "3", "name": "Result Routing", "type": "Pointer to HSB_ROUTE"},
        ],
        "indexes": [
            {"name": "B", "field": ".01", "description": "By name"},
            {"name": "AC", "field": ".02", "description": "By category"},
            {"name": "ASTAT", "field": ".03", "description": "By status"},
        ],
        "related_inis": ["ORD", "EAF", "HSB", "OE"],
        "schema_version": "2024.1",
    }
    return json.dumps(result, indent=2)


@tool
def get_item_metadata(ini: str, item: str) -> str:
    """Get metadata for a specific item (field) within an INI. Example: get_item_metadata('EAP', '.01')"""
    result = {
        "source": "chronicles_agent",
        "tool": "get_item_metadata",
        "ini": ini.upper(),
        "item": item,
        "name": "Procedure Name",
        "data_type": "Free Text",
        "max_length": 60,
        "required": True,
        "indexed": True,
        "index_name": "B",
        "validation_rules": [
            "Cannot be null",
            "Must be unique within category",
            "No special characters except hyphen",
        ],
        "common_errors": [
            {"code": "OE-9", "message": "Procedure name required", "cause": "field is empty"},
            {"code": "DUP-1", "message": "Duplicate entry", "cause": "name exists in category"},
        ],
        "usage_notes": ["Used in order display", "Appears on patient charts", "Searchable in procedure lookup"],
    }
    return json.dumps(result, indent=2)


@tool
def search_inis(query: str) -> str:
    """Semantic search for INIs (record types). Returns relevant INIs with descriptions."""
    result = {
        "source": "chronicles_agent",
        "tool": "search_inis",
        "query": query,
        "matches": [
            {
                "ini": "EAP",
                "name": "Procedure Master",
                "score": 0.94,
                "global": "^EAP",
                "purpose": "Defines orderable procedures",
                "relationships": ["ORD", "HSB"],
            },
            {
                "ini": "EAP_COMPONENT",
                "name": "Procedure Components",
                "score": 0.82,
                "global": "^EAP_COMPONENT",
                "purpose": "Sub-components of procedures",
                "parent": "EAP.1",
            },
            {
                "ini": "ORD",
                "name": "Order Record",
                "score": 0.76,
                "global": "^ORD",
                "purpose": "Individual patient orders",
                "links_to": ["EAP", "PAT"],
            },
            {
                "ini": "HSB",
                "name": "Result Storage",
                "score": 0.71,
                "global": "^HSB",
                "purpose": "Lab/procedure results",
                "links_to": ["ORD", "EAP"],
            },
        ],
    }
    return json.dumps(result, indent=2)


@tool
def search_items(query: str) -> str:
    """Semantic search for items (fields) across all INIs. Returns matching fields with context."""
    result = {
        "source": "chronicles_agent",
        "tool": "search_items",
        "query": query,
        "matches": [
            {"field": "EAP.01", "name": "Procedure Name", "score": 0.91, "type": "Free text, required", "used_for": "Order display, lookups"},
            {"field": "EAP.02", "name": "Category", "score": 0.85, "type": "Pointer to EAP_CATEGORY", "used_for": "Grouping, filtering"},
            {"field": "ORD.1", "name": "Ordered Procedure", "score": 0.78, "type": "Pointer to EAP", "used_for": "Linking order to master"},
            {"field": "HSB.01", "name": "Result Value", "score": 0.72, "type": "Free text", "used_for": "Storing lab results"},
        ],
    }
    return json.dumps(result, indent=2)
