# Installing 3D-Agent MCP for Blender: guide for AI agents

You are installing this for a user. You're done when both of these are true:

1. **Blender add-on:** the add-on is enabled and answers on `127.0.0.1:9876`.
2. **MCP server:** `3d-agent-mcp-for-blender` is registered in the user's AI client(s). It provides one tool, `execute_code`.

Requirements: Blender 4.2 or newer (3.0 to 4.1 needs the legacy install below), and [uv](https://docs.astral.sh/uv/), which the installer adds if it's missing.

Never quit Blender yourself: the user may have unsaved work. Ask them to do it.

## 1. Run the installer

Your shell has no terminal, so pass `--yes`. The installer then never asks questions.

macOS / Linux:

```sh
d=$(mktemp -d) && curl -fsSL https://3d-agent.com/install.sh -o "$d/install.sh" && bash "$d/install.sh" --yes
```

Windows (PowerShell):

```powershell
$env:AGENT3D_ARGS = "--yes"; irm https://3d-agent.com/install.ps1 | iex
```

More options (on Windows, add them to `AGENT3D_ARGS`):

| Option | What it does |
|---|---|
| `--blender PATH` | Use this Blender executable instead of searching for one |
| `--no-blender` | Skip the Blender add-on |
| `--no-clients` | Leave AI client configs alone |

The installer:

1. Puts `server.py` and the add-on zip in `~/.3d-agent-mcp`.
2. Installs and enables the add-on in every Blender 4.2+ it finds.
3. Registers the server in every client it finds, backing up each JSON config to `<file>.bak` first: Claude Code, Codex, Gemini CLI, opencode, Kimi Code, Claude Desktop, Cursor, Windsurf and LM Studio.

It is safe to run again.

## 2. Read the output

The output has three steps: `[1/3] Download`, `[2/3] Blender add-on` and `[3/3] AI clients`. `✓` means done, `!` needs attention and `✗` failed.

| Output | What to do |
|---|---|
| `Blender X is open right now, so it hasn't loaded the add-on yet` | The add-on is installed, but the open Blender must load it. Ask the user to save and restart Blender, or to drag `~/.3d-agent-mcp/agent3d_mcp_for_blender-<version>.zip` into the Blender window and click OK. |
| `Updated to vX inside the open Blender` or `already installed and running` | Nothing to do. |
| `Blender wasn't found` | Ask where Blender is, then run again with `--blender PATH`. Typical paths: macOS `/Applications/Blender.app/Contents/MacOS/Blender`, Windows `C:\Program Files\Blender Foundation\Blender <version>\blender.exe`, Linux `which blender`. If Blender isn't installed, send the user to https://www.blender.org/download/. |
| `Blender X is older than 4.2` | Use the legacy install (see Manual setup). |
| `Another program uses port 9876` | See Change the port. |
| `✗ <client>: couldn't parse …` | That config file has comments or an unusual format. Add the server to it by hand (see Manual setup) without removing what's already there. |
| `No AI client found` | Add the server by hand to the user's client (see Manual setup). |

## 3. Check that it works

Check the add-on (Blender must be open):

```sh
python3 -c "import socket;s=socket.create_connection(('127.0.0.1',9876));s.sendall(b'print(bpy.app.version_string)');s.shutdown(1);print(s.recv(9999).decode())"
```

- **Expected:** `{"ok": true, "output": "5.2.3 LTS\n"}` or similar.
- **`Connection refused`:** Blender is closed, or the add-on is off. The user can turn it on in **Edit → Preferences → Add-ons → 3D-Agent MCP for Blender**.

Check the client:

- **Claude Code:** `claude mcp list`
- **Codex:** `codex mcp list`
- **Other clients:** read the config file.

Then tell the user to **restart their AI client** so it loads the server. If you are that client, the `execute_code` tool appears in a new session. Suggest a first prompt: *"Make 3 cubes in Blender."*

## Manual setup

Use this when the installer can't run or skipped something.

**Add-on, Blender 4.2+:**

1. Download `agent3d_mcp_for_blender-<version>.zip` from https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/releases/latest.
2. Install it from the command line:

   ```sh
   blender --background --command extension install-file -r user_default -e agent3d_mcp_for_blender-<version>.zip
   ```

   Success prints `STATUS Installed`; the exit code is 0 even on failure. An already-open Blender loads the add-on only after a restart. Instead of the command line, the user can drag the zip into the Blender window.

**Add-on, Blender 3.0 to 4.1:**

1. Download https://raw.githubusercontent.com/3D-AGENT-AI/3d-agent-mcp-for-blender/main/extension/__init__.py and save it as `agent3d_mcp_for_blender.py`.
2. The user installs it with **Edit → Preferences → Add-ons → Install…** and ticks the add-on.

**MCP server.** The command is `uvx 3d-agent-mcp-for-blender` (from PyPI). Desktop apps often don't have `~/.local/bin` on PATH, so use the full path to `uvx` there (`which uvx`, or `where uvx` on Windows).

```sh
claude mcp add --scope user 3d-agent-mcp-for-blender -- uvx 3d-agent-mcp-for-blender   # Claude Code
codex mcp add 3d-agent-mcp-for-blender -- uvx 3d-agent-mcp-for-blender                 # Codex CLI
```

Most other clients take this entry under `mcpServers`:

```json
{ "mcpServers": { "3d-agent-mcp-for-blender": { "command": "uvx", "args": ["3d-agent-mcp-for-blender"] } } }
```

| Client | Config file |
|---|---|
| Gemini CLI | `~/.gemini/settings.json` |
| Cursor | `~/.cursor/mcp.json` |
| Claude Desktop | macOS `~/Library/Application Support/Claude/claude_desktop_config.json`, Windows `%APPDATA%\Claude\claude_desktop_config.json` |
| Windsurf | `~/.codeium/windsurf/mcp_config.json` |
| LM Studio | `~/.lmstudio/mcp.json` |
| Kimi Code | `~/.kimi-code/mcp.json` |
| opencode | `~/.config/opencode/opencode.json`, under `"mcp"`: `{"3d-agent-mcp-for-blender": {"type": "local", "command": ["uvx", "3d-agent-mcp-for-blender"], "enabled": true}}` |

**Local models** need tool calling (for example Qwen3, gpt-oss, GLM-4.x or Llama 3.1+) and an MCP client around them (LM Studio, opencode, or `codex --oss`).

## Troubleshooting

| Problem | Fix |
|---|---|
| The tool reports `Blender is not reachable` | Blender is closed or the add-on is off. Ask the user to open Blender and turn the add-on on. |
| The tool doesn't show up in the client | Restart the client. Check the config entry, and use the full path to `uvx` or `uv`. |
| Blender's console says `port 9876 is in use` | Another Blender already runs the add-on. Close it, then turn the add-on off and on. |
| The agent hangs | Blender is busy (rendering, or a dialog is open). Wait, or ask the user to close the dialog. |

## Change the port

Set the same `AGENT3D_MCP_PORT` (for example `9877`) in two places:

- **Where Blender starts:** the variable must be in Blender's environment when it launches.
- **In the client entry:** add `"env": {"AGENT3D_MCP_PORT": "9877"}`.

If you run the installer with the variable set, it writes the client side for you.

## Uninstall

1. **Blender:** **Edit → Preferences → Add-ons → 3D-Agent MCP for Blender → Uninstall**.
2. **Clients:** run `claude mcp remove --scope user 3d-agent-mcp-for-blender` or `codex mcp remove 3d-agent-mcp-for-blender`, or delete the `3d-agent-mcp-for-blender` entry from the config file.
3. **Installer files:** `rm -rf ~/.3d-agent-mcp`

## Tell the user

While the add-on is on, any program on their computer can run Python inside Blender, and so read or write their files. It only listens on `127.0.0.1`, so other machines can't reach it. They should turn it off when they're not using it.
