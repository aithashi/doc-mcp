import asyncio, json
from mcp_server import mcp

async def main():
    for tool in await mcp.list_tools():
        print(f"\n=== {tool.name} ===")
        print(tool.description)
        print(json.dumps(tool.input_schema, indent=2))

asyncio.run(main())