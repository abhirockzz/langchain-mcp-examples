import argparse
import asyncio
import os
from time import perf_counter
from uuid import UUID

from deepagents import create_deep_agent
from dotenv import load_dotenv
from langchain.mcp import MCPAdapter
from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.messages import ToolMessage
from langsmith import uuid7


DEFAULT_PROMPT = (
    "Use Context7 to check what replaced middleware.ts in Next.js 16. "
    "Show me the migration command and link to the docs."
)


async def main(prompt: str = DEFAULT_PROMPT) -> str:
    load_dotenv()

    async with MCPAdapter("https://mcp.context7.com/mcp") as adp:
        mcp_tools = await adp.list_tools()

        agent = create_deep_agent(
            model=os.getenv("MCP_DEMO_MODEL") or "openai:gpt-6-luna",
            tools=mcp_tools,
        )

        print(f"Prompt: {prompt}", flush=True)
        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": prompt}]},
            config={
                "run_name": "mcp-simple",
                "configurable": {"thread_id": str(uuid7())},
                "callbacks": [LogToolCalls()],
            },
        )
        reply = result["messages"][-1].text
        print(reply)
    return reply


class LogToolCalls(AsyncCallbackHandler):
    def __init__(self) -> None:
        self._started_at: dict[UUID, float] = {}

    async def on_tool_start(self, serialized, input_str, *, run_id, inputs=None, **kwargs):
        self._started_at[run_id] = perf_counter()
        args = inputs if inputs is not None else input_str
        print(f"Tool started: {serialized['name']} [{str(run_id)[:8]}] args={args!r}", flush=True)

    async def on_tool_end(self, output, *, run_id, **kwargs):
        status = "error" if isinstance(output, ToolMessage) and output.status == "error" else "success"
        self._log_finish(run_id, status)

    async def on_tool_error(self, error, *, run_id, **kwargs):
        self._log_finish(run_id, f"error ({type(error).__name__})")

    def _log_finish(self, run_id: UUID, status: str) -> None:
        started_at = self._started_at.pop(run_id, None)
        if started_at is not None:
            elapsed = perf_counter() - started_at
            print(f"Tool finished: [{str(run_id)[:8]}] {status} in {elapsed:.2f}s", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Look up library documentation with Context7.")
    parser.add_argument("prompt", nargs="?", default=DEFAULT_PROMPT, help="Question for the agent")
    args = parser.parse_args()
    asyncio.run(main(args.prompt))
