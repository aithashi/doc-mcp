from pydantic import Field                         # ⬅ the course uses Field but never imports it
from mcp.server.mcpserver import MCPServer          # ⬅ mcp 2.x renamed the course's FastMCP to MCPServer

# Create the server. "DocumentMCP" is the name clients will see.
mcp = MCPServer("DocumentMCP", log_level="ERROR")

# Our "database": just a dict in memory. Resets every time the server restarts.
docs = {
    "deposition.md": "This deposition covers the testimony of Angela Smith, P.E.",
    "report.pdf": "The report details the state of a 20m condenser tower.",
    "financials.docx": "These financials outline the project's budget and expenditures",
    "outlook.pdf": "This document presents the projected future performance of the system",
    "plan.md": "The plan outlines the steps for the project's implementation.",
    "spec.txt": "These specifications define the technical requirements for the equipment",
}


@mcp.tool(
    name="read_doc_contents",
    description="Read the contents of a document and return it as a string.",
)
def read_document(
    doc_id: str = Field(description="Id of the document to read"),
) -> str:                                          # ⬅ return type: the SDK uses it to describe the output
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")

    return docs[doc_id]


@mcp.tool(
    name="edit_document",
    description="Edit a document by replacing a string in the documents content with a new string.",
)
def edit_document(
    doc_id: str = Field(description="Id of the document that will be edited"),
    old_str: str = Field(description="The text to replace. Must match exactly, including whitespace."),
    new_str: str = Field(description="The new text to insert in place of the old text."),
) -> str:
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")

    if old_str not in docs[doc_id]:                # ⬅ without this, a typo "succeeds" silently
        raise ValueError(f"Text '{old_str}' not found in {doc_id}")

    docs[doc_id] = docs[doc_id].replace(old_str, new_str)
    return f"Updated {doc_id}"                     # ⬅ tells Claude the edit worked (the course returns nothing)


# ── Resources: read-only data the *app* fetches (like GET routes), not actions Claude calls ──

# Direct resource: fixed URI, no parameters. Powers the "@" autocomplete list.
@mcp.resource(
    "docs://documents",
    mime_type="application/json",
)
def list_docs() -> list[str]:                      # ⬅ return the list itself; the SDK serialises it to JSON
    return list(docs.keys())


# Templated resource: {doc_id} in the URI becomes the doc_id argument.
@mcp.resource(
    "docs://documents/{doc_id}",
    mime_type="text/plain",
)
def fetch_doc(doc_id: str) -> str:
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")

    return docs[doc_id]


if __name__ == "__main__":                         # ⬅ the course omits this; without it the server never starts
    mcp.run(transport="stdio")