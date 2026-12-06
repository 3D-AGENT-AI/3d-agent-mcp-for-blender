# 3d-agent-mcp-for-blender

Let any AI agent control Blender by running Python inside it.

It is an MCP server with **one tool**, `execute_code`. Your agent writes `bpy` code, and Blender runs it and sends back the printed output, or the error.

```
AI agent (Claude Code, Codex, Kimi, GLM, local LLM…)
   │  MCP (stdio)
   ▼
server.py  ──TCP 127.0.0.1:9876──▶  Blender add-on  ──▶  runs your code with bpy
```

| File | What it is |
|---|---|
| `3d_agent_mcp_for_blender_addon.py` | The Blender add-on. It listens on `127.0.0.1:9876` and runs the code on Blender's main thread. |
| `server.py` | The MCP server. Your AI client starts it, and it forwards code to Blender. |

---

## 1. Requirements

- **Blender 3.0 or newer** (tested on 5.2).
- **[uv](https://docs.astral.sh/uv/)** runs `server.py` and installs its dependency (`mcp`) automatically.
  - macOS / Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
  - Windows: `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`
- An AI client that supports MCP (see step 4).

## 2. Download

```sh
git clone https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender.git
cd 3d-agent-mcp-for-blender
pwd   # copy this path; you need it in step 4
```

In the examples below, replace `/ABSOLUTE/PATH/TO` with that folder.
On Windows, use a path like `C:/Users/you/3d-agent-mcp-for-blender/server.py`.

## 3. Install the Blender add-on

1. Open Blender.
2. Go to **Edit → Preferences → Add-ons**.
3. Click the **⌄** menu (top right) → **Install from Disk…**
4. Select `3d_agent_mcp_for_blender_addon.py`.
5. Tick the checkbox next to **3d-agent-mcp-for-blender**.

The add-on is now listening. It must stay enabled, and Blender must stay open, while you use the agent.

**Check that it works, with no AI involved:**

```sh
python3 -c "import socket;s=socket.create_connection(('127.0.0.1',9876));s.sendall(b'print(bpy.app.version_string)');s.shutdown(1);print(s.recv(9999).decode())"
```

You should see something like `{"ok": true, "output": "5.2.3 LTS\n"}`.

## 4. Connect your AI client

Pick your client. Every option runs the same command: `uv run /ABSOLUTE/PATH/TO/server.py`.

### Claude Code

```sh
claude mcp add --scope user 3d-agent-mcp-for-blender -- uv run /ABSOLUTE/PATH/TO/server.py
```

Check with `claude mcp list`, or with `/mcp` inside Claude Code.

### Codex CLI (OpenAI)

```sh
codex mcp add 3d-agent-mcp-for-blender -- uv run /ABSOLUTE/PATH/TO/server.py
```

Or add it by hand to `~/.codex/config.toml`:

```toml
[mcp_servers.3d-agent-mcp-for-blender]
command = "uv"
args = ["run", "/ABSOLUTE/PATH/TO/server.py"]
```

### Kimi Code (Moonshot / Kimi K2)

Create or edit `~/.kimi-code/mcp.json`:

```json
{
  "mcpServers": {
    "3d-agent-mcp-for-blender": {
      "command": "uv",
      "args": ["run", "/ABSOLUTE/PATH/TO/server.py"]
    }
  }
}
```

### GLM (Zhipu / Z.ai)

GLM models are usually used through another agent, so set up that agent as shown here and pick GLM as its model:

- **Claude Code + GLM**: point Claude Code at Z.ai's Anthropic-compatible endpoint (see Z.ai's docs for the current URL and your API key), then run the Claude Code command above.
  ```sh
  export ANTHROPIC_BASE_URL=https://api.z.ai/api/anthropic
  export ANTHROPIC_AUTH_TOKEN=your-z-ai-key
  claude
  ```
- **opencode + GLM**: pick a GLM model in opencode, then use the opencode config below.

### opencode

Add this to `~/.config/opencode/opencode.json`, or to `opencode.json` in your project:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "3d-agent-mcp-for-blender": {
      "type": "local",
      "command": ["uv", "run", "/ABSOLUTE/PATH/TO/server.py"],
      "enabled": true
    }
  }
}
```

### Gemini CLI

Add this to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "3d-agent-mcp-for-blender": {
      "command": "uv",
      "args": ["run", "/ABSOLUTE/PATH/TO/server.py"]
    }
  }
}
```

### Local LLMs (Ollama, LM Studio, llama.cpp…)

A local model needs an MCP-capable client around it, and the model itself **must support tool calling** (for example Qwen3, gpt-oss, GLM-4.x, Llama 3.1+). Small models often write wrong `bpy` code, so bigger is better.

- **LM Studio**: open the **Program** tab → **Install → Edit mcp.json**, and paste the `mcpServers` JSON shown for Gemini CLI above.
- **Codex + Ollama or LM Studio**: add the server with the Codex command above, then run `codex --oss --local-provider ollama` (or `lmstudio`).
- **opencode + Ollama**: set Ollama as opencode's provider and use the opencode config above.

### Any other MCP client (Claude Desktop, Cursor, Cline, Continue, Windsurf…)

Almost every client accepts this standard block in its MCP settings file:

```json
{
  "mcpServers": {
    "3d-agent-mcp-for-blender": {
      "command": "uv",
      "args": ["run", "/ABSOLUTE/PATH/TO/server.py"]
    }
  }
}
```

Restart the client after you change its config.

## 5. Try it

With Blender open and the add-on enabled, ask your agent:

> Make 3 cubes in Blender.

The agent calls `execute_code` with something like:

```python
for i in range(3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(i * 2 - 2, 0, 0.5))
    bpy.context.active_object.name = f"Agent_Cube_{i+1}"
print([o.name for o in bpy.context.scene.objects])
```

The cubes appear in Blender, and the agent gets back:

```
['Cube', 'Light', 'Camera', 'Agent_Cube_1', 'Agent_Cube_2', 'Agent_Cube_3']
```

More prompts to try:
- "List every object in the scene with its location."
- "Add a red material to the selected object."
- "Build a simple low-poly house and add a sun light."
- "Render the scene to /tmp/render.png."

**Tips for the code the agent writes:**
- `bpy` is already imported.
- Use `print()` to return information. Nothing else is sent back.
- When the code fails, the agent receives the full traceback and can fix the code itself.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Blender is not reachable…` | Blender is closed, or the add-on is disabled. Open Blender and tick **3d-agent-mcp-for-blender**. |
| The tool doesn't appear in the client | Check that the path to `server.py` is absolute and correct, that `uv` is on your PATH, and restart the client. |
| `uv: command not found` in the client | Use uv's full path as the command (find it with `which uv`, or `where uv` on Windows). |
| Port 9876 is already in use | Another program is using it. Change `PORT` in the add-on and in `server.py`, then reinstall the add-on. |
| The agent hangs | Blender is busy, for example rendering or showing a modal dialog. Wait, or close the dialog. |

## ⚠️ Security

While the add-on is enabled, **any program on your computer can run any Python code inside Blender**, which means it can also read or write your files. It only listens on `127.0.0.1`, so other machines cannot reach it. Disable the add-on when you are not using it, and only connect agents you trust.
