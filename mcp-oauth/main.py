import argparse
import asyncio
import os

from dotenv import load_dotenv
from fastmcp import Client
from langchain.agents import create_agent
from langchain.agents.middleware import wrap_tool_call
from langchain.mcp import MCPAdapter
from langchain.tools.tool_node import ToolCallRequest
from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.messages import ToolMessage
from langsmith import uuid7


DEFAULT_PROMPT = (
    "Find any Notion page I created that has some written content. "
    "Read it, summarize it in one sentence, and give me the link."
)


@wrap_tool_call
async def read_only_tools(request: ToolCallRequest, handler):
    tool = request.tool
    metadata = (tool.metadata or {}) if tool is not None else {}
    annotations = metadata.get("mcp", {}).get("tool", {}).get("annotations", {})
    if annotations.get("read_only_hint") is not True:
        return ToolMessage(
            content="This demo can execute tools marked read-only by Notion.",
            name=request.tool_call["name"],
            tool_call_id=request.tool_call["id"],
            status="error",
        )

    print(f"Tool called: {request.tool_call['name']}", flush=True)
    return await handler(request)


async def main(prompt: str = DEFAULT_PROMPT) -> None:
    load_dotenv()
    client = Client("https://mcp.notion.com/mcp", auth="oauth")

    print("Connecting to Notion. Approve access in your browser.", flush=True)
    async with MCPAdapter(client) as adapter:
        tools = await adapter.list_tools()
        agent = create_agent(
            model=os.getenv("MCP_DEMO_MODEL") or "openai:gpt-6-luna",
            tools=tools,
            middleware=[read_only_tools],
        )
        print(f"Prompt: {prompt}", flush=True)
        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": prompt}]},
            config={
                "run_name": "mcp-oauth",
                "configurable": {"thread_id": str(uuid7())},
                "callbacks": [LogToolStarts()],
            },
        )

    print(result["messages"][-1].text)


class LogToolStarts(AsyncCallbackHandler):
    async def on_tool_start(self, serialized, input_str, *, run_id, inputs=None, **kwargs):
        args = inputs if inputs is not None else input_str
        print(f"{serialized['name']} [{str(run_id)[:8]}] args={args!r}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ask a question about your Notion workspace.")
    parser.add_argument("prompt", nargs="?", default=DEFAULT_PROMPT, help="Question for the agent")
    args = parser.parse_args()
    asyncio.run(main(args.prompt))
