"""Agent definitions for the Epic Build swarm."""

from langchain.agents import create_agent
from langchain.agents.middleware.types import AgentMiddleware, ModelRequest, ModelResponse

from .prompts import load_prompt
from .handoffs import handoff_to_docs, handoff_to_chronicles, handoff_to_local, handoff_to_router
from .tools import (
    get_doc_by_keyword,
    search_docs,
    get_ini_metadata,
    get_item_metadata,
    search_inis,
    search_items,
    get_record_by_id,
    get_records_by_field,
    get_customer_profile,
    get_customer_licenses,
    search_existing_builds,
    get_naming_conventions,
    get_interfaces,
)


class DisableParallelToolCalls(AgentMiddleware):
    """Middleware to disable parallel tool calls (required for swarm handoffs)."""

    def wrap_model_call(self, request, call_next):
        request.model_settings["parallel_tool_calls"] = False
        return call_next(request)

    async def awrap_model_call(self, request, call_next):
        request.model_settings["parallel_tool_calls"] = False
        return await call_next(request)


# Model identifiers (string format as per langgraph-swarm docs)
ROUTER_MODEL = "openai:gpt-4o"  # More capable model for orchestration
SPECIALIST_MODEL = "openai:gpt-4o-mini"  # Faster model for specialists

# Middleware to prevent parallel tool calls (causes issues with swarm handoffs)
MIDDLEWARE = [DisableParallelToolCalls()]

# Router Agent - orchestrates research across specialists
router_agent = create_agent(
    ROUTER_MODEL,
    tools=[handoff_to_docs, handoff_to_chronicles, handoff_to_local],
    system_prompt=load_prompt("router.md"),
    middleware=MIDDLEWARE,
    name="router",
)

# Documentation Expert - published docs, workflows, release notes
docs_agent = create_agent(
    SPECIALIST_MODEL,
    tools=[get_doc_by_keyword, search_docs, handoff_to_router],
    system_prompt=load_prompt("epic-documentation-expert.md"),
    middleware=MIDDLEWARE,
    name="docs_agent",
)

# Chronicles Expert - database schema, record types, MUMPS
chronicles_agent = create_agent(
    SPECIALIST_MODEL,
    tools=[get_ini_metadata, get_item_metadata, search_inis, search_items, handoff_to_router],
    system_prompt=load_prompt("chronicles-expert.md"),
    middleware=MIDDLEWARE,
    name="chronicles_agent",
)

# Local System Expert - customer config, licenses, existing builds
local_expert = create_agent(
    SPECIALIST_MODEL,
    tools=[
        get_record_by_id,
        get_records_by_field,
        get_customer_profile,
        get_customer_licenses,
        search_existing_builds,
        get_naming_conventions,
        get_interfaces,
        handoff_to_router,
    ],
    system_prompt=load_prompt("local-system-expert.md"),
    middleware=MIDDLEWARE,
    name="local_expert",
)
