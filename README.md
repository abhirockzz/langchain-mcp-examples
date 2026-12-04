# Connecting LangChain Agents to MCP Servers

MCP gives agents a standard way to use tools from other services. In this walkthrough, you’ll see how a Deep Agent discovers and calls tools on Context7’s public MCP server. Then you’ll connect a second Deep Agent to Notion using OAuth. You’ll come away with two working examples you can adapt to other MCP servers.

![Two Deep Agents examples using MCPAdapter. The adapter creates the client for Context7’s public URL. The Notion script supplies an OAuth-configured client and makes read-only tool calls after browser approval.](assets/deep-agents-mcp.png)

## Prerequisites

- Git and Python 3.11 or newer.
- An OpenAI API key for the default model, or credentials for the model provider you choose.
- For the OAuth example, a Notion account with member access to a workspace and a few pages you can ask about. A free workspace works. Use a browser on the same machine as the script so it can receive the OAuth callback. [Notion MCP setup](https://developers.notion.com/guides/mcp/get-started-with-mcp#frequently-asked-questions)
- For optional tracing, a LangSmith account and API key. [LangSmith tracing setup](https://docs.langchain.com/langsmith/trace-with-langchain)


## Set up

Clone the repository:

```sh
git clone https://github.com/abhirockzz/langchain-mcp-examples.git
cd langchain-mcp-examples
```

From the directory containing this README, create and activate the virtual environment shared by both examples.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Copy [.env.example](./.env.example) to `.env`. The command keeps an existing `.env` file.

```sh
cp -n .env.example .env
```

Open `.env` and replace `your_openai_api_key_here` with your OpenAI API key.

> Both examples use GPT-6 Luna through OpenAI by default. LangChain also supports tool-capable models from other providers. [LangChain model integrations](https://docs.langchain.com/oss/python/langchain/models#supported-providers-and-models)

### Enable LangSmith tracing (optional)

To inspect agent runs, uncomment `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, and `LANGSMITH_PROJECT` in `.env`, then replace `your_langsmith_api_key_here` with your LangSmith API key.

> Traces from both examples will be sent to the `mcp-examples` project in LangSmith.

## 1. Simple MCP example

Ask a question about Next.js with [mcp-simple/main.py](./mcp-simple/main.py) and follow how the agent uses Context7 to look up the answer. The default prompt asks what replaced `middleware.ts` in Next.js 16 and how to migrate. You’ll get the migration command and a link to the docs it came from.

```sh
python mcp-simple/main.py
```

The script connects to `https://mcp.context7.com/mcp` without a Context7 account or API key. Watch for `resolve-library-id` to find Next.js and `query-docs` to fetch the migration instructions. The terminal prints each call’s arguments when it starts and its status and duration when it finishes. The agent prints the migration command and links to the docs it used.

Pass a quoted question as an argument to try your own prompt.

```sh
python mcp-simple/main.py "Use Context7 to show how to add a permanent redirect in Next.js using next.config.js. Link to the docs."
```

If you enabled tracing, open the `mcp-examples` project and expand a tool call to see what the agent searched for and what Context7 returned. [Open LangSmith](https://smith.langchain.com/)

## 2. Notion MCP with OAuth

Connect the agent to your Notion workspace by approving access in your browser. Once the script resumes, you’ll see how the agent finds and reads a page in your workspace, then summarizes it and gives you a link back to it.

1. Run the script with a Notion workspace where you've created at least one page with written content. The default prompt asks the agent to find a page you created, summarize it in one sentence, and give you its link.

   ```sh
   python mcp-oauth/main.py
   ```

   To ask a different question, pass it as a quoted argument.

   ```sh
   python mcp-oauth/main.py "Find my project notes in Notion and summarize the decisions I made this month. Link to the pages you used."
   ```

   > To change the question used when you run without an argument, edit `DEFAULT_PROMPT` in [mcp-oauth/main.py](./mcp-oauth/main.py).

2. In the browser, sign in if prompted, choose the workspace with your pages, and approve access. The script resumes in the terminal.

![Notion OAuth prompt in browser](assets/notion-oauth-screen.png)

3. Look for `Prompt:`, the tool names and arguments, and the final answer. With the default prompt, look for `notion-search` to find a page and `notion-fetch` to read it. The agent chooses from the available Notion tools and executes only tools marked as read-only. Tool results go to your configured model so it can answer your question.

If you enabled tracing, open the Notion run in the `mcp-examples` project to see which tools the agent chose and what Notion returned to the model. [Open LangSmith](https://smith.langchain.com/)
