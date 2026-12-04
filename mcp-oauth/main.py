import argparse
import asyncio
import os

from deepagents import create_deep_agent
from dotenv import load_dotenv
from fastmcp import Client
from langchain.mcp import MCPAdapter
from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.tools import BaseTool
from langsmith import uuid7


DEFAULT_PROMPT = (
    "Find any Notion page I created that has some written content. "
    "Read it, summarize it in one sentence, and give me the link."
)


def is_read_only(tool: BaseTool) -> bool:
    """Return whether Notion explicitly marks this tool as read-only."""
    metadata = tool.metadata or {}
    annotations = metadata.get("mcp", {}).get("tool", {}).get("annotations", {})
    return annotations.get("read_only_hint") is True


async def main(prompt: str = DEFAULT_PROMPT) -> None:
    load_dotenv()
    client = Client("https://mcp.notion.com/mcp", auth="oauth")

    print("Connecting to Notion. Approve access in your browser.", flush=True)
    async with MCPAdapter(client) as adapter:
        # Give both the agent and its subagent only read-only Notion tools.
        tools = [tool for tool in await adapter.list_tools() if is_read_only(tool)]
        agent = create_deep_agent(
            model=os.getenv("MCP_DEMO_MODEL") or "openai:gpt-6-luna",
            tools=tools,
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
