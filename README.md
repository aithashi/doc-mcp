# doc-mcp

A small **Model Context Protocol (MCP) server** in Python that exposes an in-memory
set of documents to an MCP client such as Claude. Clients can read a
document and edit one by find-and-replace.

It follows the Anthropic MCP course, updated for **`mcp` 2.x**, where the
course's `FastMCP` class is now called `MCPServer`.

---

## Setup, step by step

These are the steps used to set the project up from scratch on macOS.

### 1. Install uv

[uv](https://docs.astral.sh/uv/) manages the Python version, the virtual
environment and the dependencies.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

The installer puts `uv` in `~/.local/bin`. Open a new terminal (or run
`source ~/.zshrc`), then check it:

```bash
uv --version
```

### 2. Create the project

```bash
mkdir doc-mcp
```

```bash
cd doc-mcp
```

```bash
uv init
```

`uv init` creates `pyproject.toml`, `.python-version` (3.12), `main.py`,
`README.md`, `.gitignore` and a git repository.

### 3. Add the MCP SDK

```bash
uv add "mcp[cli]"
```

This creates `.venv/`, writes `uv.lock` and adds `mcp[cli]>=2.3.0` to
`pyproject.toml`. The `[cli]` extra installs the `mcp` command (`mcp dev`,
`mcp run`, `mcp install`). `pydantic` comes in as a dependency of `mcp`.

Check the installed packages:

```bash
uv pip list
```

### 4. Write the server

Create `mcp_server.py` (see [What's built so far](#whats-built-so-far)).

### 5. Test the server

See [Testing the server](#testing-the-server) below.

---

## What's built so far

### Project layout

| File | Purpose |
| --- | --- |
| `mcp_server.py` | The MCP server: the document store and its tools |
| `peek.py` | Helper script that lists the server's tools and their input schemas |
| `mcp_client.py` | Python MCP client: starts the server, lists its tools and calls one |
| `main.py` | Placeholder from `uv init` (not used yet) |
| `pyproject.toml` / `uv.lock` | Project metadata and pinned dependencies |
| `.python-version` | Python 3.12 |

### The document store

`docs` is a plain dict of `doc_id -> content` with six sample documents:

`deposition.md`, `report.pdf`, `financials.docx`, `outlook.pdf`, `plan.md`, `spec.txt`

It lives in memory, so **edits are lost when the server restarts**.

### Tools

| Tool | Arguments | What it does |
| --- | --- | --- |
| `read_doc_contents` | `doc_id` | Returns the document's text. Raises an error if the id doesn't exist. |
| `edit_document` | `doc_id`, `old_str`, `new_str` | Replaces `old_str` with `new_str` and returns `Updated <doc_id>`. Raises an error if the document doesn't exist or `old_str` isn't in it. |

Argument descriptions come from `pydantic.Field(description=...)`, and they end
up in the JSON schema the client sees.

### Resources

Resources are read-only data the **app** fetches by URI, like GET routes in a
web server. Tools are different: Claude decides to call a tool. With a
resource, the app reads it itself, for example when the user `@`-mentions a
document, and puts the content straight into the prompt, so no tool call is
needed.

| URI | Kind | MIME type | Returns |
| --- | --- | --- | --- |
| `docs://documents` | Direct (fixed URI) | `application/json` | List of all doc ids, which feeds the `@` autocomplete |
| `docs://documents/{doc_id}` | Templated (`{doc_id}` becomes the function argument) | `text/plain` | One document's text |

Return the Python value itself (`list[str]`, `str`), not a JSON string. The
SDK serialises it, and `mime_type` tells the client how to parse it.

### Fixes compared with the course code

- **`MCPServer` instead of `FastMCP`**: `mcp` 2.x renamed it
  (`from mcp.server.mcpserver import MCPServer`).
- **Import `Field`**: the course uses `pydantic.Field` without importing it.
- **Return type hints** (`-> str`): the SDK uses them to describe the output.
- **`edit_document` checks that `old_str` exists**: without this, a typo
  "succeeds" and nothing changes.
- **`edit_document` returns a message**: so Claude knows the edit worked (the
  course version returns nothing).
- **`if __name__ == "__main__": mcp.run(transport="stdio")`**: the course leaves
  this out, so the server never starts when run as a script.
- **Client `read_resource` in 2.x**: `session.read_resource()` takes a plain
  `str`, so the course's `pydantic.AnyUrl` isn't needed. The field is
  `resource.mime_type`; the course uses `mimeType`.
- **Client imports**: the course uses `Any` and `types` without importing them.
- **Binary resources**: `read_resource` returns `resource.blob` for
  non-text contents. The course code would crash on `.text`.

---

## Testing the server

Run every command from the project folder (`doc-mcp/`). The tests go from the
lowest level (raw protocol messages) up to using the server from Claude.

### 1. Start the server on its own

```bash
uv run mcp_server.py
```

It looks like it hangs, which is expected: a stdio server waits for a client
to send messages on stdin and prints nothing until then. If it starts with no
traceback, the server code is fine. Press `Ctrl+C` to stop it.

### 2. Look at the tool schemas (no client needed)

```bash
uv run peek.py
```

`peek.py` imports the server object and calls `mcp.list_tools()` directly. It
prints each tool's name, description and JSON input schema, which is exactly
what Claude sees. Your `Field(description=...)` text shows up as each
argument's `description`.

> In `mcp` 2.x the Python attributes are snake_case (`tool.input_schema`),
> while the JSON on the wire stays camelCase (`inputSchema`).

### 3. Talk to it with raw JSON-RPC

MCP is JSON-RPC 2.0 over stdin/stdout, one message per line. This pipes in a
handshake (`initialize` + `notifications/initialized`), then lists the tools:

```bash
{ printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"test","version":"0"}}}' '{"jsonrpc":"2.0","method":"notifications/initialized"}' '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'; sleep 1; } | uv run mcp_server.py
```

This one edits a document, reads it back, then asks for a document that
doesn't exist:

```bash
{ printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"test","version":"0"}}}' '{"jsonrpc":"2.0","method":"notifications/initialized"}' '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"edit_document","arguments":{"doc_id":"plan.md","old_str":"steps","new_str":"phases"}}}' '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"read_doc_contents","arguments":{"doc_id":"plan.md"}}}' '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"read_doc_contents","arguments":{"doc_id":"nope.md"}}}'; sleep 1; } | uv run mcp_server.py 2>/dev/null
```

What to expect:

- `id 2` → `"Updated plan.md"`
- `id 3` → `"The plan outlines the phases for the project's implementation."`
- `id 4` → `"isError": true`. The server reports the failure to the client
  instead of crashing.

Notes:

- `sleep 1` keeps stdin open for a moment. Without it the server shuts down as
  soon as input ends, before it answers the last requests.
- `2>/dev/null` hides the server's error log (stderr). Leave it off to see the
  traceback for the `nope.md` call.
- Each run starts a fresh server, so the edit is gone afterwards (the store is
  in memory).

### 4. MCP Inspector (browser UI)

Needs Node.js (`npx`).

```bash
uv run mcp dev mcp_server.py
```

It opens a web page where you can connect to the server, open the **Tools**
tab, pick a tool, fill in its arguments and run it.

The **Resources** tab has two lists:

- **Resources**: `docs://documents`. Click it to see the JSON list of doc ids.
- **Resource Templates**: `docs://documents/{doc_id}`. Enter a `doc_id` such
  as `report.pdf`, then read it.

Each response shows the `uri`, the `mimeType` and the `text`.

### 5. The Python client

[`mcp_client.py`](mcp_client.py) starts the server as a subprocess (`uv run
mcp_server.py`) and does the handshake with `ClientSession`. It then lists the
tools, calls `read_doc_contents` on `report.pdf`, lists the resources and
templates, and reads both resources with `read_resource`:

```bash
uv run mcp_client.py
```

Expected output:

```text
Menu:
 - read_doc_contents
 - Read the contents of a document and return it as a string.
 - edit_document
 - Edit a document by replacing a string in the documents content with a new string.

report.pdf says: The report details the state of a 20m condenser tower.

Resources: ['docs://documents']
Templates: ['docs://documents/{doc_id}']

docs://documents -> list ['deposition.md', 'report.pdf', 'financials.docx', 'outlook.pdf', 'plan.md', 'spec.txt']
docs://documents/plan.md -> The plan outlines the steps for the project's implementation.
```

`docs://documents` comes back as a Python `list`, because `read_resource` sees
`application/json` and runs `json.loads`. The document comes back as plain
text.

Resources over raw JSON-RPC (`resources/list`, `resources/templates/list`,
`resources/read`):

```bash
{ printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"test","version":"0"}}}' '{"jsonrpc":"2.0","method":"notifications/initialized"}' '{"jsonrpc":"2.0","id":2,"method":"resources/list"}' '{"jsonrpc":"2.0","id":3,"method":"resources/templates/list"}' '{"jsonrpc":"2.0","id":4,"method":"resources/read","params":{"uri":"docs://documents/report.pdf"}}' '{"jsonrpc":"2.0","id":5,"method":"resources/read","params":{"uri":"docs://documents/nope.md"}}'; sleep 1; } | uv run mcp_server.py 2>/dev/null
```

`id 5` returns a JSON-RPC `error` (code `-32603`), not a result with
`isError: true` like a failing tool call does.

### 6. Use it from Claude Code (the built-in client)

Claude Code is itself an MCP client, so you can register this server and let
Claude call the tools.

Register it. `--directory` makes `uv` find this project from anywhere:

```bash
claude mcp add doc-mcp -- uv run --directory "$(pwd)" mcp_server.py
```

By default this is saved for you only, in this project (`--scope local`). Use
`--scope project` to write a shareable `.mcp.json` into the repo instead, or
`--scope user` to make it available in all your projects.

Check that it's registered and connects:

```bash
claude mcp list
```

Start Claude Code in this folder:

```bash
claude
```

Inside the session:

- Type `/mcp` to see `doc-mcp`, its status and its tools.
- Ask in plain language, for example:
  - "What does report.pdf say?" → Claude calls `read_doc_contents`
  - "In plan.md, replace 'steps' with 'phases', then show me the result" →
    `edit_document`, then `read_doc_contents`
  - "Read nope.md" → shows how Claude handles a tool error
- Claude asks for permission the first time it calls each tool.

The tools show up as `mcp__doc-mcp__read_doc_contents` and
`mcp__doc-mcp__edit_document`. Claude starts the server itself when the
session opens and stops it when the session ends, so edits last only for that
session.

> After changing `mcp_server.py`, restart `claude` (or reconnect from `/mcp`)
> so it picks up the new code.

**Resources in Claude Code.** Type `@` in the prompt. Resources appear in the
autocomplete as `@doc-mcp:docs://documents`. Pick one and send, for example,
"Summarise @doc-mcp:docs://documents", and Claude Code reads the resource
and puts its content into the prompt without a tool call. Claude can also
read resources on its own with its built-in `ListMcpResourcesTool` and
`ReadMcpResourceTool`. Only direct resources are listed; templated ones need
the full URI, for example `docs://documents/report.pdf`.

To remove it again:

```bash
claude mcp remove doc-mcp
```

---

## Next steps

- Add **prompts** (e.g. summarise or reformat a document)
- Connect it to Claude Desktop with `uv run mcp install mcp_server.py`
