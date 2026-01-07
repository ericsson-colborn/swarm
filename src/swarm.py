"""Swarm setup and compilation."""

from langgraph.checkpoint.memory import MemorySaver
from langgraph_swarm import create_swarm

from .agents import router_agent, docs_agent, chronicles_agent, local_expert

# Create the swarm workflow
workflow = create_swarm(
    agents=[router_agent, docs_agent, chronicles_agent, local_expert],
    default_active_agent="router",
)

# Compile with checkpointer for conversation memory
checkpointer = MemorySaver()
app = workflow.compile(checkpointer=checkpointer)

# Agent display info for UI
AGENT_INFO = {
    "router": ("🎯", "Router"),
    "docs_agent": ("📚", "Documentation Expert"),
    "chronicles_agent": ("🗄️", "Chronicles Expert"),
    "local_expert": ("🏥", "Local System Expert"),
}
