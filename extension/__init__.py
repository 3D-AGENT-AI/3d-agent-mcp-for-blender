# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 3D-Agent <h.caumo@3d-agent.com>
# 3D-Agent MCP for Blender: https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender

bl_info = {  # used only by the legacy add-on install (Blender 3.0 to 4.1)
    "name": "3D-Agent MCP for Blender",
    "author": "3D-Agent",
    "version": (1, 1, 1),
    "blender": (3, 0, 0),
    "category": "System",
    "description": "Runs Python sent over localhost:9876 (for the MCP server)",
    "doc_url": "https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender",
}

import bpy, os, socket, threading, queue, json, io, contextlib, traceback

HOST, PORT = "127.0.0.1", int(os.environ.get("AGENT3D_MCP_PORT", 9876))
_jobs = queue.Queue()
_sock = None


def _run(code):
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            exec(code, {"bpy": bpy, "__name__": "__main__"})
        return {"ok": True, "output": buf.getvalue()}
    except Exception:
        return {"ok": False, "output": buf.getvalue() + traceback.format_exc()}


def _pump():  # runs on Blender's main thread, where bpy is safe to use
    while not _jobs.empty():
        code, reply = _jobs.get()
        reply.put(_run(code))
    return 0.05


def _serve(sock):
    sock.settimeout(0.5)
    while _sock is sock:  # stops once unregister() clears _sock
        try:
            conn, _ = sock.accept()
        except OSError:
            continue
        conn.settimeout(None)
        with conn:
            data = b""
            while chunk := conn.recv(65536):
                data += chunk
            reply = queue.Queue()
            _jobs.put((data.decode(), reply))
            conn.sendall(json.dumps(reply.get()).encode())


def register():
    global _sock
    sock = socket.socket()
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind((HOST, PORT))
    except OSError as e:
        sock.close()
        print(f"3D-Agent MCP for Blender: port {PORT} is in use ({e}). "
              "Is another Blender open with this add-on? Close it, then re-enable the add-on here.")
        return
    sock.listen()
    _sock = sock
    threading.Thread(target=_serve, args=(_sock,), daemon=True).start()
    bpy.app.timers.register(_pump, persistent=True)
    print(f"3D-Agent MCP for Blender listening on {HOST}:{PORT}")


def unregister():
    global _sock
    if bpy.app.timers.is_registered(_pump):
        bpy.app.timers.unregister(_pump)
    if _sock:
        _sock, sock = None, _sock
        sock.close()
