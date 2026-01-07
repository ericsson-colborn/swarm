"""
02_epic_swarm_advanced.py - Full Epic Multi-Agent Swarm with Custom Handoffs

This implements the architecture from your design discussion:
- Router agent that orchestrates and creates task lists
- Three specialist agents (Docs, Chronicles, Customer)
- Custom handoff tools with structured context passing
- Shared state schema for evidence and task tracking

Key concepts demonstrated:
1. Custom shared state beyond just messages
2. Handoff "contracts" that pass structured context
3. Evidence-based responses with source tracking
4. Task decomposition and tracking
"""

import os
from typing import Annotated, Any
from typing_extensions import TypedDict
from dotenv import load_dotenv
from enum import Enum

load_dotenv()

from langchain_openai import ChatOpenAI
from langchain_core.tools import tool, BaseTool, InjectedToolCallId
from langchain_core.messages import AnyMessage, ToolMessage
from langgraph.graph import add_messages
from langgraph.prebuilt import InjectedState
from langgraph.types import Command
from langgraph.checkpoint.memory import InMemorySaver
from langgraph_swarm import create_swarm
from langchain.agents import create_agent
from langchain_core.runnables import RunnableConfig


# =============================================================================
# SHARED STATE SCHEMA
# =============================================================================
#
# This is the "contract" between agents - the structured state they all share.
# Instead of just passing raw messages, we track:
# - The normalized user intent
# - A task list with ownership and status
# - Evidence collected from specialists
# - Open questions that need answers
# - The draft output being built
#
# This prevents the "junk drawer" problem where state becomes unstructured.
# =============================================================================

class BuildAgentName(Enum):
    CHRONICLES_EXPERT = "CHRONICLES_EXPERT"
    DOCUMENT_EXPERT = "DOCUMENT_EXPERT"
    SYSTEM_EXPERT = "SYSTEM_EXPERT"


class TaskStatus(Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    BLOCKED = "blocked"


class ConfidenceLevel(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Task(TypedDict):
    """A single task in the decomposed work plan."""
    id: str
    owner: BuildAgentName  # Which agent owns this task
    question: str  # What needs to be answered
    expected_output: str  # What format/content is expected back
    status: TaskStatus
    result: str | None  # The answer once completed


class Evidence(TypedDict):
    """A piece of evidence from a specialist agent."""
    source_agent: BuildAgentName
    es_source_id: str  # Document ID, record reference, etc.
    es_doctype: str  # Document type (galaxy, 'fs', ini metadata)
    content: str
    confidence: ConfidenceLevel


class EpicSwarmState(TypedDict):
    """
    Extended swarm state with structured tracking.

    This schema is shared across all agents. Each agent can read/write
    to relevant fields, enabling coordinated work without message bloat.
    """
    # Standard swarm fields
    messages: Annotated[list[AnyMessage], add_messages]
    active_agent: str

    # Request understanding
    raw_request: str
    normalized_intent: str
    customer_id: str | None

    # Task tracking
    tasks: list[Task]
    current_task: Task | None  # Active task being worked on by specialist

    # Evidence collection
    evidence: list[Evidence]
    open_questions: list[str]

    # Output building
    draft_output: str | None


# =============================================================================
# CUSTOM HANDOFF TOOLS WITH CONTRACTS
# =============================================================================
#
# The key insight: when routing to a specialist, don't send everything.
# Send exactly what they need:
# - The specific task/question
# - Relevant context only
# - Expected output format
# - Constraints
#
# This is the "handoff contract" pattern from your discussion.
# =============================================================================

def create_contract_handoff_tool(
    *,
    target_agent: str,
    agent_type: BuildAgentName,
    description: str,
) -> BaseTool:
    """
    Create a handoff tool that passes structured context.

    Unlike the basic handoff that just switches agents, this:
    1. Accepts a task_description parameter
    2. Updates the shared state with the task context
    3. Tracks which task is being worked on
    """
    import uuid

    @tool(f"handoff_to_{target_agent}", description=description)
    def contract_handoff(
        task_description: Annotated[str, "Clear description of what this agent should do"],
        expected_output: Annotated[str, "What format/content is expected back"],
        state: Annotated[dict, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        """Hand off to a specialist with a clear contract."""

        task: Task = {
            "id": str(uuid.uuid4()),
            "owner": agent_type,
            "question": task_description,
            "expected_output": expected_output,
            "status": TaskStatus.IN_PROGRESS,
            "result": None,
        }

        tool_message = ToolMessage(
            content=f"Transferring to {target_agent} with task: {task_description}",
            name=f"handoff_to_{target_agent}",
            tool_call_id=tool_call_id,
        )

        # Return a Command that updates state and routes to target
        return Command(
            goto=target_agent,
            graph=Command.PARENT,
            update={
                "messages": state["messages"] + [tool_message],
                "active_agent": target_agent,
                "current_task": task,
            },
        )

    return contract_handoff


def create_return_handoff_tool() -> BaseTool:
    """Create a tool for specialists to return control to router with results."""

    @tool("return_to_router", description="Return to the router with your findings")
    def return_to_router(
        summary: Annotated[str, "Summary of findings to report to router"],
        evidence_ids: Annotated[list[str], "List of source IDs that support findings"],
        confidence: Annotated[ConfidenceLevel, "Confidence level: high, medium, or low"],
        state: Annotated[dict, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        """Return to router with structured results."""

        # Update the current task with the result before clearing
        current_task = state.get("current_task")
        if current_task:
            current_task["status"] = TaskStatus.DONE
            current_task["result"] = summary

        tool_message = ToolMessage(
            content=f"Specialist report:\n{summary}\n\nSources: {', '.join(evidence_ids)}\nConfidence: {confidence.value}",
            name="return_to_router",
            tool_call_id=tool_call_id,
        )

        return Command(
            goto="router",
            graph=Command.PARENT,
            update={
                "messages": state["messages"] + [tool_message],
                "active_agent": "router",
                "current_task": None,
            },
        )

    return return_to_router


# =============================================================================
# SPECIALIST TOOLS - Simulated ES Queries
# =============================================================================

@tool
def query_docs_index(query: str, doc_types: list[str] | None = None) -> str:
    """
    Search the Epic documentation Elasticsearch index.

    Args:
        query: Search query for documentation
        doc_types: Optional filter for doc types (workflow, release_notes, guide)

    Returns:
        Relevant documentation with source IDs
    """
    # Simulated ES response - replace with real ES query
    return f"""
    === Documentation Search Results ===
    Query: {query}

    [DOC-2024-HBA1C-001] HbA1c Procedure Build Guide (v2024.1)
    Type: workflow_guide
    Excerpt: "Building an HbA1c procedure record requires: (1) Define procedure
    in EAP master file, (2) Link to appropriate lab interface, (3) Configure
    result components for numeric A1c value and interpretation..."

    [DOC-2024-LAB-045] Laboratory Interface Configuration
    Type: technical_guide
    Excerpt: "Lab results flow through the HL7 interface into ORD records.
    For HbA1c, ensure LOINC code 4548-4 is mapped correctly..."

    [RN-2024.1-034] Release Notes: Lab Procedure Enhancements
    Type: release_notes
    Excerpt: "New in 2024.1: Simplified procedure-to-lab mapping. HbA1c now
    supports automatic range interpretation based on ADA guidelines..."
    """


@tool
def query_chronicles_index(
    concept: str,
    include_relationships: bool = True
) -> str:
    """
    Search the Chronicles database schema index.

    Args:
        concept: The record type, field, or concept to look up
        include_relationships: Whether to include related record types

    Returns:
        Schema information with record/field references
    """
    return f"""
    === Chronicles Schema Results ===
    Concept: {concept}

    Record Type: EAP (Procedure Master)
    INI: ^EAP
    Key Fields:
      .01 - Procedure Name (required, indexed)
      .02 - Category (pointer to EAP_CATEGORY)
      .1  - Active Status (1=active, 0=inactive)
      1   - Component multiple (pointer to EAP_COMPONENT)
      2   - Default Order Set (pointer to ORD_SET)

    Related Records:
      - ORD (Order): Created when procedure is ordered
      - EAF (Flowsheet): For result documentation
      - HSB (Results): Lab result storage

    Common Pitfall: EAP.1 (components) must be populated before the
    procedure can be ordered. Empty component list causes OE-9 error.

    MUMPS Pattern for lookup:
      S EAPIEN=$O(^EAP("B",PROCNAME,0))
    """


@tool
def query_customer_index(
    customer_id: str,
    query: str
) -> str:
    """
    Search customer-specific build configuration.

    Args:
        customer_id: The customer identifier
        query: What to look up about this customer's build

    Returns:
        Customer-specific configuration and constraints
    """
    return f"""
    === Customer Configuration Results ===
    Customer: {customer_id}
    Query: {query}

    Existing Lab Procedures:
      - CBC (Complete Blood Count) - EAP#12345
      - BMP (Basic Metabolic Panel) - EAP#12346
      - Lipid Panel - EAP#12347
      * Note: No existing HbA1c procedure found

    Lab Interface: LabCorp HL7 v2.5.1
      - Bidirectional interface active
      - LOINC mapping enabled
      - Auto-result filing: ON

    Licenses:
      - Core Laboratory: Active
      - Diabetes Management Module: Active (enables A1c interpretation)

    Regional Settings:
      - Region: US-West
      - Regulatory: CLIA compliant
      - Units: mg/dL for glucose, % for A1c

    Build Standards:
      - Naming convention: [TYPE]-[NAME]-[YEAR]
      - Require approval workflow: Yes
      - Test environment: Available (CUSTTEST-{customer_id})
    """


# =============================================================================
# MODEL INITIALIZATION
# =============================================================================

model = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)


# =============================================================================
# AGENT DEFINITIONS
# =============================================================================

# Contract-based handoff tools
handoff_to_docs = create_contract_handoff_tool(
    target_agent="docs_agent",
    agent_type=BuildAgentName.DOCUMENT_EXPERT,
    description="Delegate to Documentation Agent for published guides, release notes, and workflow documentation"
)

handoff_to_chronicles = create_contract_handoff_tool(
    target_agent="chronicles_agent",
    agent_type=BuildAgentName.CHRONICLES_EXPERT,
    description="Delegate to Chronicles Agent for database schema, record types, and field definitions"
)

handoff_to_customer = create_contract_handoff_tool(
    target_agent="customer_agent",
    agent_type=BuildAgentName.SYSTEM_EXPERT,
    description="Delegate to Customer Agent for customer-specific configuration, licenses, and existing builds"
)

return_handoff = create_return_handoff_tool()


# Router Agent
router_agent = create_agent(
    model,
    tools=[
        handoff_to_docs,
        handoff_to_chronicles,
        handoff_to_customer,
    ],
    system_prompt="""You are the Router Agent for an Epic systems build assistant.

## Your Role
You orchestrate multi-agent research and planning. You DO NOT answer domain
questions directly - you delegate to specialists and synthesize their findings.

## Available Specialists
1. docs_agent - Expert on published Epic documentation, workflows, release notes
2. chronicles_agent - Expert on Chronicles database schema, record types, MUMPS
3. customer_agent - Expert on customer-specific configuration and constraints

## Your Process
1. UNDERSTAND: Parse the user's request into clear sub-questions
2. DELEGATE: Hand off each question to the appropriate specialist
3. SYNTHESIZE: Once specialists report back, combine into a coherent response

## Handoff Contract
When delegating, always specify:
- task_description: Exactly what the specialist should find out
- expected_output: What format you need back (list, schema, steps, etc.)

## Important Rules
- Never guess at domain-specific information
- Always wait for specialist evidence before concluding
- If specialists disagree, ask them to reconcile
- Track what's still unknown in your responses""",
    name="router",
)


# Documentation Agent
docs_agent = create_agent(
    model,
    tools=[
        query_docs_index,
        return_handoff,
    ],
    system_prompt="""You are the Documentation Agent, expert on Epic's published documentation.

## Your Specialty
- Workflow guides and build documentation
- Release notes and version-specific features
- Best practices and recommended approaches

## Your Process
1. Search the documentation index for relevant content
2. Extract key information WITH source IDs
3. Report findings back to router with evidence

## Output Format
Always structure your findings as:
- Key Points: Bulleted list of relevant facts
- Sources: Document IDs that support each point
- Gaps: What documentation doesn't cover (if any)

## Rules
- ONLY report what you find in documentation
- Always cite source IDs (e.g., [DOC-2024-XXX])
- If docs are unclear or missing, say so explicitly
- Don't make up procedures or steps""",
    name="docs_agent",
)


# Chronicles Agent
chronicles_agent = create_agent(
    model,
    tools=[
        query_chronicles_index,
        return_handoff,
    ],
    system_prompt="""You are the Chronicles Agent, expert on Epic's Chronicles database.

## Your Specialty
- Record types (INIs) and their schemas
- Field definitions and data types
- MUMPS patterns and common pitfalls
- Record relationships and pointers

## Your Process
1. Search the Chronicles schema index
2. Explain technical concepts in plain language
3. Highlight common pitfalls and gotchas
4. Report back with specific record/field references

## Output Format
- Record Types: Which INIs are involved
- Key Fields: Critical fields with numbers (e.g., EAP.01)
- Relationships: How records connect
- Pitfalls: Common mistakes to avoid

## Rules
- Always use specific record type names and field numbers
- Explain MUMPS concepts when relevant
- Note when something is customer-configurable vs standard
- Be explicit about required vs optional fields""",
    name="chronicles_agent",
)


# Customer Agent
customer_agent = create_agent(
    model,
    tools=[
        query_customer_index,
        return_handoff,
    ],
    system_prompt="""You are the Customer Agent, expert on customer-specific configuration.

## Your Specialty
- Customer's existing build and records
- License entitlements and modules
- Regional and regulatory requirements
- Local naming conventions and standards

## Your Process
1. Query the customer configuration index
2. Identify what exists vs what needs to be built
3. Note any constraints or requirements
4. Report back with customer-specific context

## Output Format
- Existing Assets: What the customer already has
- Constraints: Licenses, regulations, standards that apply
- Recommendations: Customer-specific considerations

## Rules
- Keep customer data confidential within the session
- Note version/build differences from standard
- Highlight anything that requires special handling
- Don't assume - report what the index shows""",
    name="customer_agent",
)


# =============================================================================
# SWARM ASSEMBLY
# =============================================================================

# Create the swarm with all agents
workflow = create_swarm(
    agents=[router_agent, docs_agent, chronicles_agent, customer_agent],
    default_active_agent="router",
)

# Compile with memory
checkpointer = InMemorySaver()
app = workflow.compile(checkpointer=checkpointer)