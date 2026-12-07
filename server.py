# /// script
# dependencies = ["mcp>=2"]
# ///
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 3D-Agent <h.caumo@3d-agent.com>
# 3D-Agent MCP for Blender: https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender
import json, os, socket
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("3d-agent-mcp-for-blender")
PORT = int(os.environ.get("AGENT3D_MCP_PORT", 9876))


@mcp.tool()
def execute_code(code: str) -> str:
    """Execute Python code inside the running Blender (`bpy` is available). Returns printed output, or the traceback on error."""
    try:
        with socket.create_connection(("127.0.0.1", PORT)) as s:
            s.sendall(code.encode())
            s.shutdown(socket.SHUT_WR)
            data = b""
            while chunk := s.recv(65536):
                data += chunk
    except ConnectionRefusedError:
        return "Blender is not reachable. Open Blender and enable the '3D-Agent MCP for Blender' add-on."
    r = json.loads(data)
    return r["output"] if r["ok"] else "ERROR:\n" + r["output"]


def main():
    mcp.run()


if __name__ == "__main__":
    main()
