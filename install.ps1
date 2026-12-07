# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 3D-Agent <h.caumo@3d-agent.com>
#
# One-line installer for 3D-Agent MCP for Blender (Windows PowerShell):
#
#   irm https://3d-agent.com/install.ps1 | iex
#
# From cmd.exe:  powershell -ExecutionPolicy ByPass -c "irm https://3d-agent.com/install.ps1 | iex"
# (3d-agent.com/install.ps1 redirects to this file on GitHub:
#  https://raw.githubusercontent.com/3D-AGENT-AI/3d-agent-mcp-for-blender/main/install.ps1)
#
# It installs uv if needed (https://docs.astral.sh/uv/), then runs install.py with it.
# install.py does the real work; read it at
# https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender/blob/main/install.py
# Options: set $env:AGENT3D_ARGS, for example  $env:AGENT3D_ARGS = "--yes"

& {
    $ErrorActionPreference = 'Stop'
    $ref = if ($env:AGENT3D_REF) { $env:AGENT3D_REF } else { 'main' }
    $raw = "https://raw.githubusercontent.com/3D-AGENT-AI/3d-agent-mcp-for-blender/$ref"

    function Find-Uv {
        $cmd = Get-Command uv -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
        foreach ($p in @("$env:USERPROFILE\.local\bin\uv.exe", "$env:USERPROFILE\.cargo\bin\uv.exe")) {
            if (Test-Path $p) { return $p }
        }
        return $null
    }

    $uv = Find-Uv
    if (-not $uv) {
        Write-Host "Installing uv (runs the MCP server; https://docs.astral.sh/uv/)..."
        powershell -NoProfile -ExecutionPolicy ByPass -Command "irm https://astral.sh/uv/install.ps1 | iex"
        $uv = Find-Uv
        if (-not $uv) { throw "uv was installed but not found. Open a new terminal and run the command again." }
    }

    # Run from a checkout (.\install.ps1) → use the install.py next to it. Piped → download it.
    $tmp = $null
    if ($PSCommandPath -and (Test-Path (Join-Path (Split-Path $PSCommandPath) 'install.py'))) {
        $script = Join-Path (Split-Path $PSCommandPath) 'install.py'
    } else {
        $tmp = Join-Path ([IO.Path]::GetTempPath()) ("agent3d-" + [guid]::NewGuid())
        New-Item -ItemType Directory -Path $tmp | Out-Null
        $script = Join-Path $tmp 'install.py'
        Invoke-WebRequest -UseBasicParsing "$raw/install.py" -OutFile $script
    }

    try {
        $extra = if ($env:AGENT3D_ARGS) { $env:AGENT3D_ARGS -split '\s+' } else { @() }
        & $uv run --quiet $script --uv $uv @extra @args
        if ($LASTEXITCODE) { Write-Host "The installer stopped with an error (exit code $LASTEXITCODE)." }
    } finally {
        if ($tmp) { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }
    }
} @args
