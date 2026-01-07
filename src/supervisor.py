"""Supervisor pattern: Router calls specialists as tools with controlled context."""

import json
from typing import Annotated
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain.agents import create_agent
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from typing_extensions import TypedDict
from langchain_core.runnables import RunnableConfig

from .tools import (
    get_doc_by_keyword,
    search_docs,
    get_ini_metadata,
    search_inis,
    search_items,
    get_customer_profile,
    get_customer_licenses,
    search_existing_builds,
    get_naming_conventions,
    get_interfaces,
)


# --- Specialist "Tool Wrappers" ---
# These wrap specialist logic and return structured results
# The supervisor calls these as tools, NOT as peer agents


@tool
def consult_chronicles_expert(query: str) -> str:
    """Consult the Chronicles Expert for database schema information.

    Use this for: INI/record type schemas, field definitions, MUMPS data structures,
    data relationships between record types.

    Args:
        query: What you need to know about Chronicles schema (e.g., "EAP record structure")
    """
    # Run the appropriate searches
    ini_search = json.loads(search_inis.invoke(query))
    item_search = json.loads(search_items.invoke(query))

    # If query looks like a specific INI, get its metadata
    ini_metadata = None
    potential_ini = query.upper().split()[0] if query else ""
    if potential_ini in ["EAP", "ORD", "HSB", "EAF", "PAT"]:
        ini_metadata = json.loads(get_ini_metadata.invoke(potential_ini))

    result = {
        "source": "chronicles_expert",
        "query": query,
        "ini_search_results": ini_search.get("matches", []),
        "item_search_results": item_search.get("matches", []),
    }
    if ini_metadata:
        result["ini_metadata"] = ini_metadata

    return json.dumps(result, indent=2)


@tool
def consult_docs_expert(query: str) -> str:
    """Consult the Documentation Expert for published Epic documentation.

    Use this for: Build guides, workflows, release notes, configuration guides,
    best practices, official documentation.

    Args:
        query: What you need to find in documentation (e.g., "how to build procedure records")
    """
    # Run both search types
    semantic_results = json.loads(search_docs.invoke(query))

    # Extract a keyword for exact match
    keywords = query.lower().replace("how to", "").replace("build", "").strip().split()
    keyword = keywords[0] if keywords else query
    keyword_results = json.loads(get_doc_by_keyword.invoke(keyword))

    result = {
        "source": "docs_expert",
        "query": query,
        "semantic_results": semantic_results.get("results", []),
        "keyword_matches": keyword_results.get("matches", []),
    }

    return json.dumps(result, indent=2)


@tool
def consult_local_expert(query: str) -> str:
    """Consult the Local System Expert for customer-specific information.

    Use this for: Customer configuration, licenses, existing builds, naming conventions,
    configured interfaces, customer profile.

    Args:
        query: What you need to know about the customer's system (e.g., "existing lab procedures")
    """
    # Gather comprehensive customer context
    profile = json.loads(get_customer_profile.invoke(""))
    licenses = json.loads(get_customer_licenses.invoke("all"))
    existing = json.loads(search_existing_builds.invoke(query))
    naming = json.loads(get_naming_conventions.invoke("all"))
    interfaces = json.loads(get_interfaces.invoke("lab"))  # Most relevant for builds

    result = {
        "source": "local_expert",
        "query": query,
        "customer_profile": profile.get("organization", {}),
        "epic_version": profile.get("epic_environment", {}),
        "relevant_licenses": licenses.get("licenses", {}),
        "existing_builds": existing,
        "naming_conventions": naming.get("conventions", {}),
        "lab_interfaces": interfaces.get("interfaces", {}).get("lab", []),
    }

    return json.dumps(result, indent=2)


# --- Supervisor State ---


class SupervisorState(TypedDict):
    """State for the supervisor graph."""
    messages: Annotated[list, add_messages]
    research_complete: bool


# --- Supervisor Agent ---

SUPERVISOR_PROMPT = """# Epic Build Assistant - Supervisor

You are the supervisor for an Epic systems build assistant. You have access to three expert tools that provide specialized information.

## Your Expert Tools

1. `consult_chronicles_expert(query)` - Database schema, INI/record types, field definitions
2. `consult_docs_expert(query)` - Published documentation, build guides, workflows
3. `consult_local_expert(query)` - Customer config, existing builds, naming conventions

## How to Handle Build Requests

When users ask to "build", "create", or "set up" anything:

1. **ALWAYS consult ALL THREE experts** before providing your answer
2. Call each expert tool with a relevant query
3. Synthesize their responses into a comprehensive answer

## Response Format

After gathering information from all experts, provide:

1. **Overview**: What they're building and why
2. **Schema Requirements**: From Chronicles (record types, fields)
3. **Build Steps**: From Docs (official workflow)
4. **Customer Context**: From Local Expert (existing builds, naming, interfaces)
5. **Recommended Actions**: Your synthesis of all the above

## Important Rules

- NEVER answer build questions without consulting all three experts first
- Each expert returns JSON - parse it and synthesize
- Cite which expert provided each piece of information
- If information conflicts, note it and recommend the safest approach
"""

# Model for supervisor
SUPERVISOR_MODEL = "openai:gpt-4o"


def create_supervisor_graph():
    """Create the supervisor graph with specialist tools."""

    # Create the supervisor agent with specialist tools
    supervisor = create_agent(
        SUPERVISOR_MODEL,
        tools=[consult_chronicles_expert, consult_docs_expert, consult_local_expert],
        system_prompt=SUPERVISOR_PROMPT,
        name="supervisor",
    )

    # Build the graph
    builder = StateGraph(SupervisorState)

    # Add supervisor node
    builder.add_node("supervisor", supervisor)

    # Simple flow: START -> supervisor -> END
    builder.add_edge(START, "supervisor")
    builder.add_edge("supervisor", END)

    return builder


def compile_supervisor(checkpointer=None):
    """Compile the supervisor graph."""
    builder = create_supervisor_graph()
    if checkpointer is None:
        checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)


# Convenience function to run
def run_supervisor(user_message: str, thread_id: str = "default"):
    """Run the supervisor with a user message."""
    app = compile_supervisor()
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    result = app.invoke(
        {"messages": [HumanMessage(content=user_message)], "research_complete": False},
        config,
    )

    return result


# Export
__all__ = [
    "create_supervisor_graph",
    "compile_supervisor",
    "run_supervisor",
    "SupervisorState",
]
