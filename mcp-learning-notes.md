# MCP Learning Notes

## Summary so far (Intro to MCP course, lessons 3–5)

The Model Context Protocol (MCP) is a standard way for an AI application to use external capabilities. A server exposes tools (actions the model chooses to call), resources (read-only data the application fetches by URI), and prompts (templates the user picks). I set up a Python project with `uv`: `uv init` created `pyproject.toml`, `.python-version` and a git repo, and `uv add "mcp[cli]"` recorded the dependency, wrote `uv.lock`, and installed the SDK plus pydantic, the HTTP/async libraries and the `mcp` CLI into an isolated `.venv`. Using the SDK's `FastMCP`, I built a document server with two tools, `read_doc_contents` and `edit_document`, defined with `@mcp.tool` decorators. Type hints and pydantic `Field` descriptions are turned into JSON schemas automatically, raised exceptions go back to the model as error results (`isError`) rather than crashing the server, and `mcp.run(transport="stdio")` serves over stdin/stdout, which is why a stdio server must never `print()`. I also added two improvements to the course code: an explicit error when the text to replace isn't found, and a confirmation return value.

I tested the server with the MCP Inspector (`uv run mcp dev mcp_server.py`, which needs Node.js). It showed the `initialize` handshake and the raw JSON-RPC `tools/list` and `tools/call` messages, and it showed that in-memory state persists across calls but resets on restart. I then wrote my own client, `mcp_client.py`. It layers the stdio transport (`stdio_client`, which launches the server as a subprocess) under a protocol `ClientSession`, performs the handshake, uses `AsyncExitStack` for clean shutdown, and exposes `list_tools()` and `call_tool()`. I learned the agent tool-use loop: send the tool definitions to Claude, run each `tool_use` request through the client, return a `tool_result`, and repeat until Claude stops requesting tools. Because API access is billed separately from a Pro subscription, I used Claude Code as the MCP client instead. I registered the server with `claude mcp add documents -- uv --directory <path> run mcp_server.py`, checked it with `claude mcp list` and `/mcp`, and watched Claude choose my tools behind permission prompts, including chaining an edit and a read.

## To append after the remaining lessons
- Resources
- Accessing resources
- Prompts
- Prompts in the client
