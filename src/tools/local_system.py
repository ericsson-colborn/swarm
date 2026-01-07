"""Local system tools for the Local System Expert agent."""

import json
from langchain_core.tools import tool


# Mock database of records for deterministic lookup
RECORDS_DB = {
    "LAB-CBC-2023": {
        "id": "LAB-CBC-2023",
        "name": "Complete Blood Count",
        "category": "Hematology",
        "status": "Active",
        "created": "2023-03-15",
        "interface": "LabCorp",
        "type": "Lab Procedure",
    },
    "LAB-BMP-2023": {
        "id": "LAB-BMP-2023",
        "name": "Basic Metabolic Panel",
        "category": "Chemistry",
        "status": "Active",
        "created": "2023-03-15",
        "interface": "LabCorp",
        "type": "Lab Procedure",
    },
    "LAB-LIPID-2023": {
        "id": "LAB-LIPID-2023",
        "name": "Lipid Panel",
        "category": "Chemistry",
        "status": "Active",
        "created": "2023-04-01",
        "interface": "LabCorp",
        "type": "Lab Procedure",
    },
    "ORD-DIABETES-PANEL": {
        "id": "ORD-DIABETES-PANEL",
        "name": "Diabetes Order Set",
        "category": "Endocrine",
        "status": "Active",
        "created": "2023-05-10",
        "interface": None,
        "type": "Order Set",
        "components": ["Glucose", "Lipid Panel"],
    },
    "FS-VITALS-ADULT": {
        "id": "FS-VITALS-ADULT",
        "name": "Adult Vitals Flowsheet",
        "category": "Vitals",
        "status": "Active",
        "created": "2022-01-15",
        "interface": None,
        "type": "Flowsheet",
    },
    "RPT-LAB-DAILY": {
        "id": "RPT-LAB-DAILY",
        "name": "Daily Lab Report",
        "category": "Lab",
        "status": "Active",
        "created": "2023-06-01",
        "interface": None,
        "type": "Report",
    },
}


@tool
def get_record_by_id(record_id: str) -> str:
    """Get a specific record by its ID. Example: get_record_by_id('LAB-CBC-2023')"""
    record = RECORDS_DB.get(record_id.upper())
    if not record:
        return json.dumps({"source": "local_expert", "tool": "get_record_by_id", "error": f"No record found with ID: {record_id}"})

    result = {
        "source": "local_expert",
        "tool": "get_record_by_id",
        "record": record,
    }
    return json.dumps(result, indent=2)


@tool
def get_records_by_field(key: str, value: str) -> str:
    """Get records matching a key:value pair. Example: get_records_by_field('category', 'Chemistry')"""
    matches = []
    for record in RECORDS_DB.values():
        if key.lower() in record and str(record[key.lower()]).lower() == value.lower():
            matches.append(record)

    result = {
        "source": "local_expert",
        "tool": "get_records_by_field",
        "query": {"key": key, "value": value},
        "count": len(matches),
        "records": matches,
    }
    return json.dumps(result, indent=2)


@tool
def get_customer_profile(query: str) -> str:
    """Get the current customer's organization profile including size, region, and Epic version.

    Args:
        query: Search query for customer profile (can be empty string for full profile).
    """
    result = {
        "source": "local_expert",
        "tool": "get_customer_profile",
        "query": query,
        "organization": {
            "name": "ACME Healthcare System",
            "type": "Academic Medical Center",
            "size": {"beds": 500, "providers": 2500},
            "region": "US-West (California)",
        },
        "epic_environment": {
            "version": "2024.1",
            "release_date": "February 2024",
            "instance": "Production (PRD)",
            "last_upgrade": "2024-02-15",
        },
        "compliance": {
            "hipaa": "Compliant",
            "clia": "Certified",
            "joint_commission": "Accredited",
            "state": "CA DPH Licensed",
        },
    }
    return json.dumps(result, indent=2)


@tool
def get_customer_licenses(category: str = "all") -> str:
    """Get the customer's active Epic module licenses.

    Args:
        category: Filter by category: 'all', 'core', 'lab', 'analytics', or 'integrations'. Defaults to 'all'.
    """
    all_licenses = {
        "core": [
            {"name": "EpicCare Ambulatory", "status": "Active"},
            {"name": "EpicCare Inpatient", "status": "Active"},
            {"name": "Orders", "status": "Active"},
            {"name": "Clinical Documentation", "status": "Active"},
        ],
        "lab": [
            {"name": "Beaker LIS", "status": "Active", "note": "Full lab integration"},
            {"name": "Core Lab Module", "status": "Active"},
            {"name": "Diabetes Management Suite", "status": "Active"},
            {"name": "Radiant", "status": "Active", "note": "Imaging"},
        ],
        "analytics": [
            {"name": "Cogito Analytics", "status": "Active"},
            {"name": "Caboodle", "status": "Active"},
            {"name": "SlicerDicer", "status": "Active"},
        ],
        "integrations": [
            {"name": "Care Everywhere", "status": "Active", "note": "HIE"},
            {"name": "MyChart", "status": "Active", "note": "Patient portal"},
        ],
    }

    result = {
        "source": "local_expert",
        "tool": "get_customer_licenses",
        "customer": "ACME Healthcare",
        "filter": category,
    }

    if category.lower() == "all":
        result["licenses"] = all_licenses
    elif category.lower() in all_licenses:
        result["licenses"] = {category.lower(): all_licenses[category.lower()]}
    else:
        result["error"] = f"Unknown category: {category}"

    return json.dumps(result, indent=2)


@tool
def search_existing_builds(query: str) -> str:
    """Search for existing builds/records in the customer's system."""
    result = {
        "source": "local_expert",
        "tool": "search_existing_builds",
        "query": query,
        "lab_procedures": [
            {"id": "LAB-CBC-2023", "name": "Complete Blood Count", "status": "Active", "created": "2023-03-15", "category": "Hematology", "interface": "LabCorp"},
            {"id": "LAB-BMP-2023", "name": "Basic Metabolic Panel", "status": "Active", "created": "2023-03-15", "category": "Chemistry", "interface": "LabCorp"},
            {"id": "LAB-LIPID-2023", "name": "Lipid Panel", "status": "Active", "created": "2023-04-01", "category": "Chemistry", "interface": "LabCorp"},
        ],
        "hba1c_exists": False,
        "related_builds": [
            {"id": "ORD-DIABETES-PANEL", "type": "Order Set", "includes": ["Glucose"], "note": "Could be updated to include new HbA1c"},
        ],
    }
    return json.dumps(result, indent=2)


@tool
def get_naming_conventions(record_type: str = "all") -> str:
    """Get the customer's naming conventions for records and builds.

    Args:
        record_type: Filter by type: 'all', 'lab', 'order', 'flowsheet', or 'report'. Defaults to 'all'.
    """
    conventions = {
        "lab": {"pattern": "LAB-[TEST]-[YEAR]", "examples": ["LAB-CBC-2023", "LAB-BMP-2023"]},
        "order": {"pattern": "ORD-[CONDITION/PURPOSE]", "examples": ["ORD-DIABETES-PANEL", "ORD-ADMIT-GENERAL"]},
        "flowsheet": {"pattern": "FS-[AREA]-[NAME]", "examples": ["FS-VITALS-ADULT", "FS-NEURO-STROKE"]},
        "report": {"pattern": "RPT-[DEPT]-[NAME]", "examples": ["RPT-LAB-DAILY", "RPT-QUALITY-MONTHLY"]},
    }

    result = {
        "source": "local_expert",
        "tool": "get_naming_conventions",
        "customer": "ACME Healthcare",
        "general_pattern": "[TYPE]-[NAME]-[YEAR]",
        "rules": [
            "Use ALL CAPS",
            "Hyphens only (no underscores/spaces)",
            "Year suffix for versioned items",
            "Max 30 characters",
        ],
    }

    if record_type.lower() == "all":
        result["conventions"] = conventions
    elif record_type.lower() in conventions:
        result["conventions"] = {record_type.lower(): conventions[record_type.lower()]}
    else:
        result["error"] = f"Unknown type: {record_type}"

    return json.dumps(result, indent=2)


@tool
def get_interfaces(interface_type: str = "all") -> str:
    """Get the customer's configured interfaces (lab, pharmacy, external systems).

    Args:
        interface_type: Filter by type: 'all', 'lab', 'pharmacy', 'imaging', or 'external'. Defaults to 'all'.
    """
    all_interfaces = {
        "lab": [
            {
                "name": "LabCorp",
                "role": "Primary",
                "protocol": "HL7 v2.5.1",
                "direction": "Bidirectional",
                "connection": "VPN + MLLP",
                "port": 5000,
                "supports": ["Orders", "Results", "QC"],
            },
            {
                "name": "In-house POCT",
                "protocol": "HL7 v2.3",
                "direction": "Results only",
                "connection": "Direct TCP",
            },
        ],
        "pharmacy": [
            {"name": "Omnicell", "protocol": "HL7 v2.5", "direction": "Bidirectional"},
        ],
        "imaging": [
            {"name": "PACS (Sectra)", "protocol": "DICOM / HL7", "direction": "Bidirectional"},
        ],
        "external": [
            {"name": "State Immunization Registry"},
            {"name": "Care Everywhere", "note": "HIE"},
        ],
    }

    result = {
        "source": "local_expert",
        "tool": "get_interfaces",
        "customer": "ACME Healthcare",
        "filter": interface_type,
    }

    if interface_type.lower() == "all":
        result["interfaces"] = all_interfaces
    elif interface_type.lower() in all_interfaces:
        result["interfaces"] = {interface_type.lower(): all_interfaces[interface_type.lower()]}
    else:
        result["error"] = f"Unknown type: {interface_type}"

    return json.dumps(result, indent=2)
