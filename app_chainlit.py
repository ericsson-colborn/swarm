"""
Chainlit UI for Epic Build Assistant

Supervisor-based multi-agent system:
- Supervisor: Orchestrates research by calling specialist tools
- Chronicles Expert Tool: Database schema, record types, MUMPS
- Documentation Expert Tool: Published docs, workflows, release notes
- Local System Expert Tool: Customer-specific configuration

Run with: chainlit run app_chainlit.py
"""

import chainlit as cl
import os
from dotenv import load_dotenv

load_dotenv()

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_core.runnables import RunnableConfig

from src.supervisor import compile_supervisor


# Tool display info
TOOL_INFO = {
    "consult_chronicles_expert": ("🗄️", "Chronicles Expert"),
    "consult_docs_expert": ("📚", "Documentation Expert"),
    "consult_local_expert": ("🏥", "Local System Expert"),
}


@cl.on_chat_start
async def on_start():
    # Create a new supervisor instance for this session
    app = compile_supervisor()
    cl.user_session.set("app", app)
    cl.user_session.set("thread_id", os.urandom(8).hex())
    await cl.Message(content="**Epic Build Assistant** - Ask me to help build any Epic record!").send()


@cl.on_message
async def on_message(message: cl.Message):
    app = cl.user_session.get("app")
    thread_id = cl.user_session.get("thread_id")
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    # Root message for the response
    root_msg = cl.Message(content="")
    await root_msg.send()

    try:
        experts_consulted = []
        final_content = ""

        async for chunk in app.astream(
            {"messages": [HumanMessage(content=message.content)], "research_complete": False},
            config,
            stream_mode="updates",
        ):
            for node_name, state_update in chunk.items():
                # Process messages
                if "messages" in state_update:
                    for msg in state_update["messages"]:
                        if isinstance(msg, AIMessage):
                            if msg.tool_calls:
                                # Show each tool call as a step
                                for tc in msg.tool_calls:
                                    tool_name = tc.get("name", "unknown")
                                    tool_args = tc.get("args", {})

                                    # Get display info
                                    icon, name = TOOL_INFO.get(tool_name, ("🔧", tool_name))

                                    if tool_name in TOOL_INFO:
                                        experts_consulted.append(f"{icon} {name}")

                                    # Format args for display
                                    query = tool_args.get("query", str(tool_args))

                                    async with cl.Step(
                                        name=f"{icon} {name}",
                                        type="tool",
                                    ) as tool_step:
                                        tool_step.input = query

                            elif msg.content:
                                # Final response from supervisor
                                final_content = msg.content

                        elif isinstance(msg, ToolMessage):
                            # Could show tool output if desired
                            pass

        # Build final response
        if experts_consulted:
            unique_experts = list(dict.fromkeys(experts_consulted))  # Preserve order, remove dupes
            experts_str = " → ".join(unique_experts)
            root_msg.content = f"**Experts Consulted:** {experts_str}\n\n---\n\n{final_content}"
        else:
            root_msg.content = final_content

        await root_msg.update()

    except Exception as e:
        import traceback
        root_msg.content = f"Error: {str(e)}\n\n```\n{traceback.format_exc()}\n```"
        await root_msg.update()
