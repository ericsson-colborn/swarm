"""Agent tools for documentation, chronicles, and local system queries."""

from .documentation import get_doc_by_keyword, search_docs
from .chronicles import get_ini_metadata, get_item_metadata, search_inis, search_items
from .local_system import (
    get_record_by_id,
    get_records_by_field,
    get_customer_profile,
    get_customer_licenses,
    search_existing_builds,
    get_naming_conventions,
    get_interfaces,
)

__all__ = [
    # Documentation tools
    "get_doc_by_keyword",
    "search_docs",
    # Chronicles tools
    "get_ini_metadata",
    "get_item_metadata",
    "search_inis",
    "search_items",
    # Local system tools
    "get_record_by_id",
    "get_records_by_field",
    "get_customer_profile",
    "get_customer_licenses",
    "search_existing_builds",
    "get_naming_conventions",
    "get_interfaces",
]
