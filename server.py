# /// script
# dependencies = ["mcp>=2"]
# ///
import json, socket
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("3d-agent-mcp-for-blender")


@mcp.tool()
def execute_code(code: str) -> str:
    """Execute Python code inside the running Blender (`bpy` is available). Returns printed output, or the traceback on error."""
    try:
        with socket.create_connection(("127.0.0.1", 9876)) as s:
            s.sendall(code.encode())
            s.shutdown(socket.SHUT_WR)
            data = b""
            while chunk := s.recv(65536):
                data += chunk
    except ConnectionRefusedError:
        return "Blender is not reachable. Open Blender and enable the '3d-agent-mcp-for-blender' add-on."
    r = json.loads(data)
    return r["output"] if r["ok"] else "ERROR:\n" + r["output"]


if __name__ == "__main__":
    mcp.run()
