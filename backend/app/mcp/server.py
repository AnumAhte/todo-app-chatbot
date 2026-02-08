"""
MCP server framework for Phase III AI Chatbot.

Provides an in-process MCP server that registers task management tools.
The server receives user_id as context for every tool invocation to enforce
user-scoped data access per Constitution v2.0.0 §7 (Security & Identity).

Tools are registered here and implemented in tools.py.
"""

from mcp.server.fastmcp import FastMCP

# Create the MCP server instance
mcp_server = FastMCP("todo-mcp-server")


def get_mcp_server() -> FastMCP:
    """Return the configured MCP server instance with all tools registered."""
    # Import tools module to trigger tool registration via decorators
    import app.mcp.tools  # noqa: F401
    return mcp_server
