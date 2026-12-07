<p align="center">
  <img src="https://raw.githubusercontent.com/3D-AGENT-AI/3d-agent-mcp-for-blender/main/.github/banner.png" alt="3D-Agent MCP for Blender: let any AI agent run Python inside Blender" width="100%">
</p>

<p align="center">
  <a href="https://pypi.org/project/3d-agent-mcp-for-blender/"><img src="https://img.shields.io/pypi/v/3d-agent-mcp-for-blender?color=DB582C&label=PyPI" alt="PyPI version"></a>
  <img src="https://img.shields.io/badge/Blender-4.2%2B-DB582C" alt="Blender 4.2+">
  <a href="https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-DB582C" alt="License: GPL-3.0-or-later"></a>
</p>

An MCP server with one tool, `execute_code`. Your agent writes `bpy` code; Blender runs it and returns what it printed, or the traceback. It works with Claude Code, Codex, Gemini CLI, Cursor, Claude Desktop, local models and any other MCP client.

Free and open source, by the team behind [3D-Agent](https://3d-agent.com).

## Install

**macOS / Linux**

```sh
curl -fsSL https://3d-agent.com/install.sh | bash
```

**Windows** (PowerShell)

```powershell
irm https://3d-agent.com/install.ps1 | iex
```

The installer adds the add-on to every Blender 4.2+ on your computer and connects the AI clients it finds: Claude Code, Codex, Gemini CLI, opencode, Kimi Code, Claude Desktop, Cursor, Windsurf and LM Studio. It asks before it changes a client's config, and backs the file up first.

**Blender already open?** Keep it open. The installer updates a running add-on in place. Otherwise it offers to restart Blender for you, lets you drag the add-on into the open window, or leaves it for the next start.

Run the same command again to update. See [installer options](#installer-options).

## Try it

With Blender open, ask your agent:

> Make 3 cubes in Blender.

The agent sends code like this, and the cubes appear:

```python
for i in range(3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(i * 2 - 2, 0, 0.5))
print([o.name for o in bpy.context.scene.objects])
```

More to try: *"List every object with its location."* · *"Add a red material to the selected object."* · *"Build a low-poly house with a sun light."* · *"Render the scene to /tmp/render.png."*

`bpy` is already imported, and `print()` is how code returns data. When code fails, the agent gets the full traceback and can fix it.

## How it works

```
AI agent ──MCP (stdio)──▶ MCP server ──TCP 127.0.0.1:9876──▶ Blender add-on ──▶ runs the code with bpy
```

Your AI client starts the MCP server. The server forwards each request to the add-on, which runs it on Blender's main thread.

## Manual setup

**1. Blender add-on.** Download `agent3d_mcp_for_blender-<version>.zip` from [Releases](https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/releases/latest) and drag it into Blender. Then check that **3D-Agent MCP for Blender** is on in **Edit → Preferences → Add-ons**.
For Blender 3.0 to 4.1, rename [`extension/__init__.py`](https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/blob/main/extension/__init__.py) to `agent3d_mcp_for_blender.py` and install it with **Add-ons → Install…**.

**2. AI client.** The server runs with [uv](https://docs.astral.sh/uv/) as `uvx 3d-agent-mcp-for-blender`.

```sh
claude mcp add --scope user 3d-agent-mcp-for-blender -- uvx 3d-agent-mcp-for-blender   # Claude Code
codex mcp add 3d-agent-mcp-for-blender -- uvx 3d-agent-mcp-for-blender                 # Codex CLI
```

Most other clients take this JSON:

```json
{
  "mcpServers": {
    "3d-agent-mcp-for-blender": { "command": "uvx", "args": ["3d-agent-mcp-for-blender"] }
  }
}
```

| Client | Where it goes |
|---|---|
| Gemini CLI | `~/.gemini/settings.json` |
| Cursor | `~/.cursor/mcp.json` |
| Claude Desktop | Settings → Developer → Edit Config |
| Windsurf | `~/.codeium/windsurf/mcp_config.json` |
| LM Studio | Program → Install → Edit mcp.json |
| Kimi Code | `~/.kimi-code/mcp.json` |
| opencode | `~/.config/opencode/opencode.json`, as `"mcp": {"3d-agent-mcp-for-blender": {"type": "local", "command": ["uvx", "3d-agent-mcp-for-blender"]}}` |

Restart desktop clients after you edit their config.

**Local models** need tool calling (for example Qwen3, gpt-oss, GLM-4.x or Llama 3.1+) and an MCP client around them, such as LM Studio, opencode or `codex --oss`. Bigger models write better `bpy` code. To use **GLM**, pick it as the model in Claude Code (through Z.ai's Anthropic-compatible endpoint) or in opencode.

## Installer options

Put options after `bash -s --`:

```sh
curl -fsSL https://3d-agent.com/install.sh | bash -s -- --yes
```

On Windows, set them first: `$env:AGENT3D_ARGS = "--yes"`.

| Option | What it does |
|---|---|
| `--yes` | Use the defaults, with no questions (also the behavior when there's no terminal) |
| `--blender PATH` | Use this Blender instead of searching for one |
| `--no-blender` | Skip the Blender add-on |
| `--no-clients` | Leave AI client configs alone |

The installer keeps its files in `~/.3d-agent-mcp`. The short addresses redirect to [`install.sh`](https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/blob/main/install.sh) and [`install.ps1`](https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/blob/main/install.ps1). Those two install uv if needed, then run [`install.py`](https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/blob/main/install.py), which does the rest. From `cmd.exe`, run `powershell -ExecutionPolicy ByPass -c "irm https://3d-agent.com/install.ps1 | iex"`.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Blender is not reachable` | Open Blender and turn on **3D-Agent MCP for Blender** in Preferences → Add-ons. |
| The installer can't find Blender | Pass its path with `--blender`. On macOS that's `/Applications/Blender.app/Contents/MacOS/Blender`. |
| The tool doesn't show up in the client | Restart the client. Desktop apps often can't find `uvx` on PATH, so use its full path as the command (`which uvx`, or `where uvx` on Windows). |
| `port 9876 is in use` | Another Blender already runs the add-on. Close it, then turn the add-on off and on again. To use another port, set `AGENT3D_MCP_PORT` both for Blender and in the client config (`"env": {"AGENT3D_MCP_PORT": "9877"}`). |
| The agent hangs | Blender is busy, for example rendering or showing a dialog. Wait, or close the dialog. |

To check the add-on without any AI, run this. It should print `{"ok": true, "output": "5.2.3 LTS\n"}` or similar:

```sh
python3 -c "import socket;s=socket.create_connection(('127.0.0.1',9876));s.sendall(b'print(bpy.app.version_string)');s.shutdown(1);print(s.recv(9999).decode())"
```

## Uninstall

1. **Blender:** in **Edit → Preferences → Add-ons**, open **3D-Agent MCP for Blender** and click **Uninstall**.
2. **AI clients:** run `claude mcp remove --scope user 3d-agent-mcp-for-blender` or `codex mcp remove 3d-agent-mcp-for-blender`, or delete the `3d-agent-mcp-for-blender` entry from the client's config file.
3. **Installer files:** `rm -rf ~/.3d-agent-mcp`

## Security

While the add-on is on, **any program on your computer can run Python inside Blender**, so it can also read and write your files. The add-on listens only on `127.0.0.1`, so other machines can't reach it. Turn it off when you're not using it, and connect only agents you trust.

## Development

| Path | What it is |
|---|---|
| `extension/` | The Blender add-on, packaged as a Blender 4.2+ extension |
| `server.py` | The MCP server: a single file, also published as the PyPI package |
| `install.sh`, `install.ps1`, `install.py` | The installer. `./install.sh` in a clone installs that checkout. |

To release, set the new version in `extension/blender_manifest.toml`, `bl_info` in `extension/__init__.py`, and `pyproject.toml`. Then publish a GitHub release tagged `vX.Y.Z`. The release workflow attaches the add-on zip and `server.py`, and publishes to PyPI.

## License

GPL-3.0-or-later © 2026 3D-Agent. See [LICENSE](https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/blob/main/LICENSE).

Want an agent that does all of this for you, with no setup? Try [3D-Agent](https://3d-agent.com).
