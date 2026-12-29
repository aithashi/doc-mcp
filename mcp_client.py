import asyncio
import json
from typing import Any
from contextlib import AsyncExitStack
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client


class MCPClient:
    # ── PART 1: Plumbing (copy as-is, the course gives you this) ──
    def __init__(self, command, args):
        self._command = command
        self._args = args
        self._session = None
        self._exit_stack = AsyncExitStack()

    async def connect(self):
        params = StdioServerParameters(command=self._command, args=self._args)
        read, write = await self._exit_stack.enter_async_context(stdio_client(params))
        self._session = await self._exit_stack.enter_async_context(ClientSession(read, write))
        await self._session.initialize()

    def session(self):
        return self._session

    async def cleanup(self):
        await self._exit_stack.aclose()

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, *args):
        await self.cleanup()

    # ── PART 2: The two methods from the lesson ──
    async def list_tools(self) -> list[types.Tool]:
        result = await self.session().list_tools()
        return result.tools

    async def call_tool(self, tool_name: str, tool_input: dict):
        return await self.session().call_tool(tool_name, tool_input)

    # ── PART 2b: Resources lesson ──
    async def list_resources(self) -> list[types.Resource]:
        result = await self.session().list_resources()
        return result.resources

    async def list_resource_templates(self) -> list[types.ResourceTemplate]:
        result = await self.session().list_resource_templates()
        return result.resource_templates

    async def read_resource(self, uri: str) -> Any:
        # mcp 2.x takes a plain str (the course wraps it in pydantic.AnyUrl for 1.x)
        result = await self.session().read_resource(uri)
        resource = result.contents[0]              # one URI → usually one item in contents

        if isinstance(resource, types.TextResourceContents):
            if resource.mime_type == "application/json":   # ⬅ 2.x: mime_type (course: mimeType)
                return json.loads(resource.text)
            return resource.text

        return resource.blob                       # BlobResourceContents: base64 binary (e.g. a real PDF)


# ── PART 3: A quick test ──
async def main():
    async with MCPClient(command="uv", args=["run", "mcp_server.py"]) as client:
        tools = await client.list_tools()
        print("Menu:")
        for t in tools:
            print(" -", t.name)
            print(" -", t.description)

        result = await client.call_tool("read_doc_contents", {"doc_id": "report.pdf"})
        print("\nreport.pdf says:", result.content[0].text)

        print("\nResources:", [str(r.uri) for r in await client.list_resources()])
        print("Templates:", [t.uri_template for t in await client.list_resource_templates()])

        doc_ids = await client.read_resource("docs://documents")
        print("\ndocs://documents ->", type(doc_ids).__name__, doc_ids)

        text = await client.read_resource("docs://documents/plan.md")
        print("docs://documents/plan.md ->", text)


if __name__ == "__main__":
    asyncio.run(main())