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

## Check the README artwork

Run `python3 -I .github/check_brand.py` from the repository root with Python 3.10 or newer. It works offline.

Keep the approved 2560 × 800 PNG at `.github/banner.png`. Show it at the full README width, describe 3D-Agent MCP for Blender in the alternative text, and keep the PyPI, Blender and license badges orange (`#DB582C`). When replacing an approved banner, include a preview at README width and update the SHA-256 digest in the same pull request.

The [3D-Agent brand kit](https://github.com/3D-AGENT-AI/3d-agent-brand-kit) contains the source artwork for team members with access. Public contributors can review the [banner](.github/banner.png) and run this repository’s [regression tests](.github/test_brand.py) without that access.

```sh
python3 -I -m unittest discover -s .github -p test_brand.py
```
