#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 3D-Agent <h.caumo@3d-agent.com>
#
# One-line installer for 3D-Agent MCP for Blender (macOS and Linux):
#
#   curl -fsSL https://3d-agent.com/install.sh | bash
#
# (3d-agent.com/install.sh redirects to this file on GitHub:
#  https://raw.githubusercontent.com/3D-AGENT-AI/3d-agent-mcp-for-blender/main/install.sh)
#
# Options go after `bash -s --`, for example:  ... | bash -s -- --yes
# It installs uv if needed (https://docs.astral.sh/uv/), then runs install.py with it.
# install.py does the real work; read it at
# https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/blob/main/install.py
set -euo pipefail

AGENT3D_TMP=""
trap 'if [ -n "$AGENT3D_TMP" ]; then rm -rf "$AGENT3D_TMP"; fi' EXIT

main() {
  local raw="https://raw.githubusercontent.com/3D-AGENT-AI/3d-agent-mcp-for-blender/${AGENT3D_REF:-main}"

  if ! command -v curl >/dev/null 2>&1; then
    echo "This installer needs curl. Install it, then run the command again." >&2
    exit 1
  fi

  local uv
  uv="$(command -v uv || true)"
  for candidate in "${UV_INSTALL_DIR:-}/uv" "${XDG_BIN_HOME:-}/uv" "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do
    [ -z "$uv" ] && [ -x "$candidate" ] && uv="$candidate"
  done
  if [ -z "$uv" ]; then
    echo "Installing uv (runs the MCP server; https://docs.astral.sh/uv/)..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    for candidate in "${UV_INSTALL_DIR:-}/uv" "${XDG_BIN_HOME:-}/uv" "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do
      [ -z "$uv" ] && [ -x "$candidate" ] && uv="$candidate"
    done
    [ -n "$uv" ] || { echo "uv was installed but not found. Open a new terminal and run the command again." >&2; exit 1; }
  fi

  # Run from a checkout (./install.sh) → use the install.py next to it. Piped → download it.
  local script
  if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ] && [ -f "$(dirname "${BASH_SOURCE[0]}")/install.py" ]; then
    script="$(dirname "${BASH_SOURCE[0]}")/install.py"
  else
    AGENT3D_TMP="$(mktemp -d)"
    script="$AGENT3D_TMP/install.py"
    curl -fsSL "$raw/install.py" -o "$script"
  fi

  # When piped into bash, stdin is the script itself, so read answers from the terminal.
  if (: </dev/tty) 2>/dev/null; then
    "$uv" run --quiet "$script" --uv "$uv" "$@" </dev/tty
  else
    "$uv" run --quiet "$script" --uv "$uv" --yes "$@" </dev/null
  fi
}

main "$@"
