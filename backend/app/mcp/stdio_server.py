"""
MCP stdio server entry point.

This module is executed as a subprocess by the agent runner via MCPServerStdio.
It starts the MCP server with all registered tools using stdio transport.

IMPORTANT: stdout is reserved for JSON-RPC protocol messages. All logging
(including SQLAlchemy) must go to stderr to avoid corrupting the protocol.

Environment variables expected:
- USER_ID: The authenticated user's ID (injected by agent runner)
- DATABASE_URL: Database connection string (injected by agent runner)
"""

import logging
import os
import sys

# Ensure the backend app directory is on the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

# Route ALL logging to stderr before any imports that configure loggers.
# This prevents SQLAlchemy echo and other loggers from writing to stdout,
# which would corrupt the MCP stdio JSON-RPC protocol.
logging.basicConfig(stream=sys.stderr, level=logging.WARNING)

# Also suppress SQLAlchemy engine echo by setting its logger to WARNING
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

from app.mcp.server import get_mcp_server  # noqa: E402


def main():
    """Start the MCP server with stdio transport."""
    server = get_mcp_server()
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
