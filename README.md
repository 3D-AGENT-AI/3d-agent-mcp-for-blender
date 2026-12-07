# 3D-Agent MCP for Blender

Let any AI agent control Blender by running Python inside it. Free and open source (GPL-3.0-or-later), made by the team behind [3D-Agent](https://3d-agent.com).

It is an MCP server with **one tool**, `execute_code`. Your agent writes `bpy` code, and Blender runs it and sends back the printed output, or the error.

```
AI agent (Claude Code, Codex, Kimi, GLM, local LLM…)
   │  MCP (stdio)
   ▼
server.py  ──TCP 127.0.0.1:9876──▶  Blender add-on  ──▶  runs your code with bpy
```

| File | What it is |
|---|---|
| `extension/` | The Blender add-on, packaged as a Blender 4.2+ extension (`__init__.py` + `blender_manifest.toml`). It listens on `127.0.0.1:9876` and runs the code on Blender's main thread. |
| `server.py` | The MCP server. Your AI client starts it, and it forwards code to Blender. Also on PyPI as `3d-agent-mcp-for-blender`. |
| `install.sh`, `install.ps1`, `install.py` | The one-line installer (see Quick install). |
| `LICENSE` | GNU GPL v3. |

Ready-to-install files are on the [Releases page](https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/releases): `agent3d_mcp_for_blender-<version>.zip` (the extension) and `server.py`.

---

## Quick install

**macOS / Linux:**

```sh
curl -fsSL https://3d-agent.com/install.sh | bash
```

**Windows (PowerShell):**

```powershell
irm https://3d-agent.com/install.ps1 | iex
```

From `cmd.exe` instead of PowerShell: `powershell -ExecutionPolicy ByPass -c "irm https://3d-agent.com/install.ps1 | iex"`. The short addresses redirect to [`install.sh`](install.sh) and [`install.ps1`](install.ps1) on this repo's `main` branch.

The installer:

1. Installs [uv](https://docs.astral.sh/uv/) if you don't have it.
2. Downloads `server.py` and the Blender extension from the latest release into `~/.3d-agent-mcp`.
3. Installs and enables the extension in every Blender 4.2+ it finds.
   - **Blender is open?** It installs anyway, then asks how to load the add-on: restart Blender (it waits while you save and quit, then reopens Blender and checks the connection), drag the add-on file into the open Blender (no restart), or let it load the next time you start Blender.
   - **An older version is running?** It updates the add-on inside the open Blender, with no restart.
4. Connects the AI clients it finds: Claude Code, Codex CLI, Gemini CLI, opencode, Kimi Code, Claude Desktop, Cursor, Windsurf and LM Studio. It asks first, and backs up each config file it changes (`<file>.bak`).

Run the same command again to update. Options go after `bash -s --` (for example `curl -fsSL …/install.sh | bash -s -- --yes`); on Windows, set `$env:AGENT3D_ARGS = "--yes"` before running it:

| Option | What it does |
|---|---|
| `--yes` | Don't ask questions; use the defaults (also used when there is no terminal) |
| `--blender PATH` | Use this Blender executable instead of searching for one |
| `--no-blender` | Skip the Blender add-on |
| `--no-clients` | Don't change any AI client config |

Want to read it before you run it? [`install.sh`](install.sh) and [`install.ps1`](install.ps1) only get uv and start [`install.py`](install.py), which does the rest. From a clone, `./install.sh` installs that checkout instead of the latest release.

To set things up by hand instead, follow the steps below.

---

## 1. Requirements

- **Blender 4.2 or newer** for the extension (tested on 5.2.3). Blender 3.0 to 4.1 can use the legacy install in step 3.
- **[uv](https://docs.astral.sh/uv/)** runs `server.py`. The first time it runs, uv downloads the `mcp` Python package from PyPI; after that it works offline.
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

**Blender 4.2 or newer (extension):**

1. Download `agent3d_mcp_for_blender-<version>.zip` from the [Releases page](https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/releases). Don't unzip it.
2. Drag the zip into the Blender window, or go to **Edit → Preferences → Get Extensions**, click the **⌄** menu (top right) → **Install from Disk…** and pick the zip.
3. Make sure **3D-Agent MCP for Blender** is enabled in **Edit → Preferences → Add-ons**.

**Blender 3.0 to 4.1 (legacy add-on):** download `extension/__init__.py`, rename it to `agent3d_mcp_for_blender.py`, then **Edit → Preferences → Add-ons → Install…**, pick that file and tick **3D-Agent MCP for Blender**.

**Build the zip yourself:** `blender --command extension build --source-dir extension --output-dir dist`

The add-on is now listening. It must stay enabled, and Blender must stay open, while you use the agent.

**Check that it works, with no AI involved:**

```sh
python3 -c "import socket;s=socket.create_connection(('127.0.0.1',9876));s.sendall(b'print(bpy.app.version_string)');s.shutdown(1);print(s.recv(9999).decode())"
```

You should see something like `{"ok": true, "output": "5.2.3 LTS\n"}`.

## 4. Connect your AI client

Pick your client. Every option runs the same command: `uv run /ABSOLUTE/PATH/TO/server.py`.

**No path needed:** the server is also on PyPI, so anywhere below you can replace `uv run /ABSOLUTE/PATH/TO/server.py` with `uvx 3d-agent-mcp-for-blender` (`"command": "uvx", "args": ["3d-agent-mcp-for-blender"]` in JSON files). For example:

```sh
claude mcp add --scope user 3d-agent-mcp-for-blender -- uvx 3d-agent-mcp-for-blender
```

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
| `Blender is not reachable…` | Blender is closed, or the add-on is disabled. Open Blender and enable **3D-Agent MCP for Blender** in Preferences → Add-ons. |
| The installer says Blender wasn't found | Pass its path: `curl -fsSL …/install.sh \| bash -s -- --blender /path/to/blender` (on macOS, `/Applications/Blender.app/Contents/MacOS/Blender`). |
| The tool doesn't appear in the client | Check that the path to `server.py` is absolute and correct, that `uv` is on your PATH, and restart the client. |
| `uv: command not found` in the client | Use uv's full path as the command (find it with `which uv`, or `where uv` on Windows). |
| Blender's console says `port 9876 is in use` | Another Blender window already has the add-on running, or another program uses the port. Close the other Blender, then disable and re-enable the add-on. To use another port, set the environment variable `AGENT3D_MCP_PORT` (for example `9877`) both where Blender starts and in your client's MCP config (`"env": {"AGENT3D_MCP_PORT": "9877"}`), or re-run the installer with it set. |
| The agent hangs | Blender is busy, for example rendering or showing a modal dialog. Wait, or close the dialog. |

## ⚠️ Security

While the add-on is enabled, **any program on your computer can run any Python code inside Blender**, which means it can also read or write your files. It only listens on `127.0.0.1`, so other machines cannot reach it. Disable the add-on when you are not using it, and only connect agents you trust.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE). Copyright (C) 2026 3D-Agent.

Want an agent that does this for you, with no MCP setup? See [3D-Agent](https://3d-agent.com).
