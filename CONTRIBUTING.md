# Contributing

| Path | What it is |
|---|---|
| `extension/` | The Blender add-on, packaged as a Blender 4.2+ extension |
| `server.py` | The MCP server: a single file, also published to PyPI as `3d-agent-mcp-for-blender` |
| `install.sh`, `install.ps1`, `install.py` | The one-line installer. `3d-agent.com/install.sh` and `/install.ps1` redirect to the first two on `main`. |
| `INSTALL_FOR_AGENTS.md` | The install and troubleshooting guide the README's AI prompt points to |

`./install.sh` in a clone installs that checkout instead of the latest release.

## Release

1. Set the new version in `extension/blender_manifest.toml`, in `bl_info` in `extension/__init__.py`, and in `pyproject.toml`.
2. Publish a GitHub release tagged `vX.Y.Z`.

The release workflow then checks that the versions match the tag, attaches the add-on zip and `server.py`, and publishes to PyPI. The installer always downloads the latest release.
