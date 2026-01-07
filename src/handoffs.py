"""Handoff tools for agent-to-agent transfers."""

from langgraph_swarm import create_handoff_tool

handoff_to_docs = create_handoff_tool(
    agent_name="docs_agent",
    description="Transfer to Documentation Expert for published docs, workflows, release notes"
)

handoff_to_chronicles = create_handoff_tool(
    agent_name="chronicles_agent",
    description="Transfer to Chronicles Expert for database schema, record types, fields"
)

handoff_to_local = create_handoff_tool(
    agent_name="local_expert",
    description="Transfer to Local System Expert for customer config, licenses, existing builds"
)

handoff_to_router = create_handoff_tool(
    agent_name="router",
    description="MANDATORY: Return to Router after your search. Only Router can respond to users."
)
