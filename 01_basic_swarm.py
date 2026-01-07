"""
01_basic_swarm.py - Understanding LangGraph Swarm Fundamentals

This is a learning-focused example that introduces the core concepts:
1. What is a "swarm" in multi-agent systems?
2. How do agents hand off control to each other?
3. How does shared state work?

Run with: python 01_basic_swarm.py
"""

import os
from dotenv import load_dotenv
from langchain.agents import create_agent

# Load environment variables from .env file
load_dotenv()

# =============================================================================
# CONCEPT 1: The OpenAI SDK and LangChain Integration
# =============================================================================
#
# LangChain wraps the OpenAI API to provide:
# - Unified interface across different LLM providers
# - Built-in support for tools/function calling
# - Message history management
# - Streaming support
#
# The raw OpenAI SDK call looks like this:
#
#   from openai import OpenAI
#   client = OpenAI()
#   response = client.chat.completions.create(
#       model="gpt-4o",
#       messages=[{"role": "user", "content": "Hello"}]
#   )
#
# LangChain's ChatOpenAI wraps this with additional features.
# =============================================================================

from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnableConfig

# Initialize the model - this wraps OpenAI's chat completion API
# Under the hood, this uses the OPENAI_API_KEY environment variable
model = ChatOpenAI(
    model="gpt-4o-mini",  # Using mini for cost efficiency during learning
    temperature=0.7,      # Controls randomness (0=deterministic, 1=creative)
)


# =============================================================================
# CONCEPT 2: Tools - How Agents Take Actions
# =============================================================================
#
# Tools are functions that agents can call. The LLM sees:
# - The function name
# - The docstring (used as description)
# - The parameter types and their annotations
#
# When the LLM wants to use a tool, it generates a "tool call" with arguments.
# LangChain then executes the function and returns the result to the LLM.
# =============================================================================

from langchain_core.tools import tool

@tool
def search_documentation(query: str) -> str:
    """Search the Epic documentation index for relevant articles and guides.

    Args:
        query: The search query describing what documentation to find

    Returns:
        Relevant documentation snippets with source references
    """
    # In a real implementation, this would query Elasticsearch
    # For now, return mock data to demonstrate the flow
    return f"""
    Documentation Search Results for: "{query}"

    [DOC-001] Building Procedure Records Guide
    - Procedure records define clinical workflows
    - Required fields: Name, Category, Components
    - See: /docs/procedures/building-guide.html

    [DOC-002] HbA1c Test Configuration
    - Hemoglobin A1c measures average blood glucose
    - Typical range: 4-6% (normal), >6.5% (diabetes indicator)
    - Lab interface requirements documented in section 3.2
    """


@tool
def search_chronicles(concept: str) -> str:
    """Search the Chronicles database schema for record types and fields.

    Args:
        concept: The Chronicles concept to look up (record type, field, etc.)

    Returns:
        Chronicles schema information with field references
    """
    # Mock Chronicles data - would query your Chronicles ES index
    return f"""
    Chronicles Schema Results for: "{concept}"

    Record Type: EAP (Procedure)
    - Key Fields:
      * .1 - Procedure Name
      * .2 - Category
      * .3 - Component List (pointer to EAP_COMPONENT)
    - Related: ORD (Order), EAF (Flowsheet)

    Common Pitfall: EAP.3 requires valid EAP_COMPONENT entries before save.
    """


# =============================================================================
# CONCEPT 3: Handoff Tools - The Core of Swarm Architecture
# =============================================================================
#
# A "handoff" transfers control from one agent to another.
#
# create_handoff_tool() creates a special tool that:
# 1. Updates the swarm's "active_agent" state
# 2. Optionally passes context to the next agent
# 3. Returns a Command that tells LangGraph to route to the new agent
#
# This is different from a regular tool - it doesn't return data,
# it changes which agent is "driving" the conversation.
# =============================================================================

from langgraph_swarm import create_handoff_tool

# These handoff tools let agents transfer control to each other
handoff_to_docs = create_handoff_tool(
    agent_name="docs_agent",
    description="Transfer to the Documentation Agent when the user needs help finding published documentation, release notes, or workflow guides."
)

handoff_to_chronicles = create_handoff_tool(
    agent_name="chronicles_agent",
    description="Transfer to the Chronicles Agent when the user needs help understanding database schema, record types, or field definitions."
)

handoff_to_router = create_handoff_tool(
    agent_name="router",
    description="Transfer back to the Router when you've completed your specialized task and have results to report."
)


# =============================================================================
# CONCEPT 4: Creating Agents with create_react_agent
# =============================================================================
#
# create_react_agent builds a "ReAct" agent (Reasoning + Acting):
# 1. The agent receives a message
# 2. It reasons about what to do (using the system prompt for guidance)
# 3. It may call tools to gather information or take actions
# 4. It responds or hands off to another agent
#
# Key parameters:
# - model: The LLM to use for reasoning
# - tools: List of tools the agent can call (including handoff tools)
# - prompt: System instructions that define the agent's personality/role
# - name: Unique identifier used for handoffs
# =============================================================================

# The Router agent - orchestrates the conversation
router_agent = create_agent(
    model,
    tools=[
        handoff_to_docs,
        handoff_to_chronicles,
    ],
    system_prompt="""You are the Router Agent for an Epic systems assistant.

Your responsibilities:
1. Understand what the user is asking for
2. Determine which specialist agent can best help
3. Hand off to the appropriate specialist with clear instructions

Available specialists:
- docs_agent: Expert on published documentation, release notes, workflows
- chronicles_agent: Expert on Chronicles database schema and record types

When handing off, briefly explain why you're routing to that specialist.

IMPORTANT: You are an orchestrator. Don't try to answer domain questions yourself.
Delegate to specialists and synthesize their responses.""",
    name="router",
)

# The Documentation Agent - specialist in published docs
docs_agent = create_agent(
    model,
    tools=[
        search_documentation,
        handoff_to_router,
    ],
    system_prompt="""You are the Documentation Agent, an expert on Epic's published documentation.

Your responsibilities:
1. Search and retrieve relevant documentation
2. Provide accurate information WITH source references
3. Hand back to router when you've gathered the needed information

IMPORTANT:
- Always cite document IDs (e.g., [DOC-001])
- If you can't find relevant docs, say so clearly
- Don't make up information - only report what you find""",
    name="docs_agent",
)

# The Chronicles Agent - specialist in database schema
chronicles_agent = create_agent(
    model,
    tools=[
        search_chronicles,
        handoff_to_router,
    ],
    system_prompt="""You are the Chronicles Agent, an expert on Epic's Chronicles database.

Your responsibilities:
1. Look up record types, fields, and schema information
2. Explain database concepts and relationships
3. Warn about common pitfalls and gotchas
4. Hand back to router when you've gathered the needed information

IMPORTANT:
- Always reference specific record types and field numbers
- Explain MUMPS/Chronicles concepts in plain language
- If something is customer-specific, note that clearly""",
    name="chronicles_agent",
)


# =============================================================================
# CONCEPT 5: Creating the Swarm
# =============================================================================
#
# create_swarm() assembles agents into a collaborative system:
# 1. Creates a StateGraph with each agent as a node
# 2. Sets up routing based on the "active_agent" state
# 3. Configures handoff mechanics between agents
#
# The swarm maintains shared state including:
# - messages: The conversation history
# - active_agent: Which agent is currently in control
#
# When an agent calls a handoff tool, the swarm updates active_agent
# and routes the next message to the new agent.
# =============================================================================

from langgraph_swarm import create_swarm
from langgraph.checkpoint.memory import InMemorySaver

# Create the swarm workflow
workflow = create_swarm(
    agents=[router_agent, docs_agent, chronicles_agent],
    default_active_agent="router",  # Router handles initial messages
)

# Compile with a checkpointer for conversation memory
# InMemorySaver keeps state in memory (use SqliteSaver for persistence)
checkpointer = InMemorySaver()
app = workflow.compile(checkpointer=checkpointer)


# =============================================================================
# CONCEPT 6: Running the Swarm
# =============================================================================
#
# To invoke the swarm:
# 1. Provide a thread_id in config (for conversation continuity)
# 2. Send messages in the standard format
# 3. The swarm routes to the active agent and processes
#
# The response includes:
# - Updated messages list (including agent responses)
# - Current active_agent
# - Any other state the agents modified
# =============================================================================

def run_conversation():
    """Demonstrate a multi-turn conversation with the swarm."""

    # Thread ID enables conversation memory across invocations
    config: RunnableConfig = {"configurable": {"thread_id": "demo-session-1"}}

    print("=" * 60)
    print("LangGraph Swarm Demo - Epic Systems Assistant")
    print("=" * 60)

    # First message - the router will analyze and delegate
    user_message = "Help me understand how to build a procedure record for an HbA1c test"

    print(f"\n👤 User: {user_message}\n")
    print("-" * 60)

    # Invoke the swarm
    result = app.invoke(
        {"messages": [{"role": "user", "content": user_message}]},
        config,
    )

    # Extract and display the response
    # The last message in the list is typically the final response
    messages = result.get("messages", [])
    active_agent = result.get("active_agent", "unknown")

    print(f"\n🤖 Active Agent: {active_agent}")
    print(f"📝 Total messages in conversation: {len(messages)}")

    # Print the conversation flow
    print("\n" + "=" * 60)
    print("Conversation Flow:")
    print("=" * 60)

    for i, msg in enumerate(messages):
        role = getattr(msg, 'type', 'unknown')
        content = getattr(msg, 'content', str(msg))
        name = getattr(msg, 'name', None)

        if role == 'human':
            print(f"\n[{i}] 👤 User: {content[:200]}...")
        elif role == 'ai':
            agent_name = name or 'AI'
            print(f"\n[{i}] 🤖 {agent_name}: {content[:200]}..." if content else f"\n[{i}] 🤖 {agent_name}: (tool call)")
        elif role == 'tool':
            print(f"\n[{i}] 🔧 Tool ({name}): {content[:100]}...")


if __name__ == "__main__":
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY not set!")
        print("Copy .env.example to .env and add your API key")
        exit(1)

    run_conversation()
