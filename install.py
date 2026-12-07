# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 3D-Agent <h.caumo@3d-agent.com>
# 3D-Agent MCP for Blender: https://github.com/3D-AGENT-AI/3d-agent-mcp-for-blender
"""Installer for 3D-Agent MCP for Blender.

The one-line commands (install.sh, install.ps1) make sure uv is present,
then run this file with `uv run install.py`. It:

1. downloads server.py and the Blender extension into ~/.3d-agent-mcp,
2. installs and enables the extension in every Blender 4.2+ it finds, and gets an
   already-open Blender to load it (update in place, restart, or drag and drop),
3. registers the MCP server with the AI clients it finds.

Re-running it updates everything. Options: python install.py --help
"""
from __future__ import annotations

import argparse, glob, json, os, re, shutil, socket, subprocess, sys, time, zipfile
from pathlib import Path

REPO = "3D-AGENT-AI/3d-agent-mcp-for-blender"
NAME = "3d-agent-mcp-for-blender"
EXT_ID = "agent3d_mcp_for_blender"
GUIDE = f"https://github.com/{REPO}/blob/main/INSTALL_FOR_AGENTS.md"  # manual setup and troubleshooting
PORT = int(os.environ.get("AGENT3D_MCP_PORT", 9876))
HOME = Path(os.environ.get("AGENT3D_HOME") or Path.home() / ".3d-agent-mcp")
TEST_MARKER = os.environ.get("AGENT3D_TEST_MARKER")  # tests only: only Blenders started with `-- MARKER` count
IS_MAC, IS_WIN = sys.platform == "darwin", os.name == "nt"
INTERACTIVE = False  # set in main()


class InstallError(Exception):
    pass


# ---------------------------------------------------------------- terminal output

if IS_WIN:
    os.system("")  # turns on ANSI colors in the Windows console
COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def _c(code):
    return lambda s: f"\033[{code}m{s}\033[0m" if COLOR else str(s)


bold, dim, green, yellow, red, cyan = map(_c, ("1", "2", "32", "33", "31", "36"))


def ok(msg):
    print(f"  {green('✓')} {msg}")


def warn(msg):
    print(f"  {yellow('!')} {msg}")


def fail(msg):
    print(f"  {red('✗')} {msg}")


def info(msg=""):
    print(f"    {msg}")


def step(n, title):
    print(f"\n{bold(f'[{n}/3] {title}')}")


def tilde(p):
    p, h = str(p), str(Path.home())
    return "~" + p[len(h):] if p.startswith(h + os.sep) else p


def _input(prompt):
    try:
        return input(prompt).strip().lower()
    except EOFError:
        return ""


def ask_yes(question, default=True, unattended=False):
    """Yes/no question. Without a terminal (or with --yes) the answer is `unattended`."""
    if not INTERACTIVE:
        return unattended
    while True:
        a = _input(f"  {question} [{'Y/n' if default else 'y/N'}] ")
        if not a:
            return default
        if a in ("y", "yes", "n", "no"):
            return a.startswith("y")


def choose(question, options, default=1, unattended=1):
    """Numbered menu of (label, detail) options. Returns the 1-based choice."""
    if not INTERACTIVE:
        return unattended
    print(f"\n  {question}")
    for i, (label, detail) in enumerate(options, 1):
        print(f"    {bold(i)}) {label}  {dim(detail)}")
    while True:
        a = _input(f"  Choice [{default}]: ")
        if not a:
            return default
        if a.isdigit() and 1 <= int(a) <= len(options):
            return int(a)


def _enter_pressed(seconds):
    """Wait up to `seconds`; True if the user pressed Enter meanwhile."""
    if not INTERACTIVE:
        time.sleep(seconds)
        return False
    if IS_WIN:
        import msvcrt
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if msvcrt.kbhit() and msvcrt.getwch() in "\r\n":
                return True
            time.sleep(0.05)
        return False
    import select
    if select.select([sys.stdin], [], [], seconds)[0]:
        sys.stdin.readline()
        return True
    return False


def wait_until(check, message, timeout):
    """Show a spinner until check() returns something truthy, and return it.
    Returns None on timeout, or when the user presses Enter to stop waiting."""
    frames, i = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏", 0
    hint = dim("  (press Enter to stop waiting)") if INTERACTIVE else ""
    end = time.monotonic() + timeout
    if not sys.stdout.isatty():
        info(message)
    try:
        while time.monotonic() < end:
            result = check()
            if result:
                return result
            if sys.stdout.isatty():
                print(f"\r  {cyan(frames[i % len(frames)])} {message}{hint}", end="", flush=True)
            i += 1
            if _enter_pressed(0.5):
                return None
        return None
    finally:
        if sys.stdout.isatty():
            print("\r\033[K", end="", flush=True)


# ---------------------------------------------------------------- helpers

def run(cmd, timeout=120):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                              stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(cmd, 1, "", str(e))


def curl(url, *extra):
    r = run(["curl", "-fsSL", "--retry", "2", *extra, url], timeout=300)
    if r.returncode:
        raise InstallError(f"Download failed: {url}\n    {r.stderr.strip()}")
    return r.stdout


def download(url, dest):
    tmp = dest.with_name(dest.name + ".part")
    curl(url, "-o", str(tmp))
    os.replace(tmp, dest)


def send(code, timeout=10):
    """Run code in Blender through the add-on. Returns its JSON reply, or None."""
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=timeout) as s:
            s.sendall(code.encode())
            s.shutdown(socket.SHUT_WR)
            data = b""
            while chunk := s.recv(65536):
                data += chunk
        return json.loads(data)
    except (OSError, ValueError):
        return None


PROBE = r'''
import sys, os, re
v = "?"
for n, m in list(sys.modules.items()):
    if n.rsplit(".", 1)[-1] == "agent3d_mcp_for_blender" and hasattr(m, "_pump"):
        f = os.path.join(os.path.dirname(m.__file__), "blender_manifest.toml")
        if os.path.isfile(f):
            v = re.search(r'^version\s*=\s*"([^"]+)"', open(f).read(), re.M).group(1)
        elif hasattr(m, "bl_info"):
            v = ".".join(map(str, m.bl_info["version"]))
print("AGENT3D|%d.%d|%s" % (bpy.app.version[0], bpy.app.version[1], v))
'''


def probe():
    """(blender "5.2", add-on "1.1.0") if our add-on answers on PORT, else None."""
    r = send(PROBE, timeout=3)
    m = r and r.get("ok") and re.search(r"AGENT3D\|([\d.]+)\|(\S+)", r.get("output", ""))
    return (m.group(1), m.group(2)) if m else None


def port_taken():
    try:
        socket.create_connection(("127.0.0.1", PORT), timeout=1).close()
        return True
    except OSError:
        return False


def vtuple(s):
    return tuple(int(x) for x in re.findall(r"\d+", s))


# ---------------------------------------------------------------- 1. download

def fetch_release():
    """Download server.py and the extension zip from the latest GitHub release."""
    try:
        rel = json.loads(curl(f"https://api.github.com/repos/{REPO}/releases/latest"))
        tag, assets = rel["tag_name"], {a["name"]: a["browser_download_url"] for a in rel["assets"]}
    except (InstallError, ValueError, KeyError):  # e.g. API rate limit: follow the redirect instead
        url = curl(f"https://github.com/{REPO}/releases/latest", "-o", os.devnull, "-w", "%{url_effective}")
        tag, assets = url.rstrip("/").rsplit("/", 1)[-1], {}
    version = tag.lstrip("v")
    base = f"https://github.com/{REPO}/releases/download/{tag}/"
    zip_name = next((n for n in assets if n.startswith(EXT_ID) and n.endswith(".zip")),
                    f"{EXT_ID}-{version}.zip")
    HOME.mkdir(parents=True, exist_ok=True)
    download(assets.get("server.py", base + "server.py"), HOME / "server.py")
    download(assets.get(zip_name, base + zip_name), HOME / zip_name)
    return version, HOME / zip_name


def from_source(src):
    """Build the extension zip and copy server.py from a local checkout."""
    ext = src / "extension"
    version = re.search(r'^version\s*=\s*"([^"]+)"', (ext / "blender_manifest.toml").read_text(), re.M).group(1)
    HOME.mkdir(parents=True, exist_ok=True)
    zip_path = HOME / f"{EXT_ID}-{version}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(ext.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".zip":
                z.write(f, f.relative_to(ext).as_posix())
    shutil.copy2(src / "server.py", HOME / "server.py")
    return version, zip_path


# ---------------------------------------------------------------- 2. Blender

class Blender:
    def __init__(self, cmd, version):
        self.cmd, self.version = cmd, version
        self.vstr = "%d.%d" % version[:2]
        exe = cmd[0]
        if cmd[:2] == ["flatpak", "run"]:
            self.label, self.match = "Flatpak", ["/app/blender/blender"]
        elif "/snap/" in exe:
            self.label, self.match = "Snap", ["/snap/blender/"]
        else:
            self.label, self.match = tilde(exe), [exe, os.path.realpath(exe)]


def blender_candidates():
    h = str(Path.home())
    if IS_MAC:
        apps = []
        for root in ("/Applications", h + "/Applications"):
            apps += sorted(glob.glob(root + "/Blender*.app")) + sorted(glob.glob(root + "/Blender*/Blender*.app"))
        apps.append(h + "/Library/Application Support/Steam/steamapps/common/Blender/Blender.app")
        paths = [a + "/Contents/MacOS/Blender" for a in apps]
    elif IS_WIN:
        paths = []
        for root in filter(None, (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"))):
            paths += sorted(glob.glob(root + r"\Blender Foundation\Blender*\blender.exe"), reverse=True)
            paths.append(root + r"\Steam\steamapps\common\Blender\blender.exe")
    else:
        paths = (sorted(glob.glob(h + "/blender*/blender")) + sorted(glob.glob(h + "/Applications/blender*/blender"))
                 + sorted(glob.glob("/opt/blender*/blender"))
                 + [h + "/.local/share/Steam/steamapps/common/Blender/blender", "/snap/bin/blender"])
    cands = [[p] for p in paths if os.path.isfile(p)]
    if shutil.which("blender"):
        cands.append([shutil.which("blender")])
    if not (IS_MAC or IS_WIN) and shutil.which("flatpak") and run(["flatpak", "info", "org.blender.Blender"]).returncode == 0:
        cands.append(["flatpak", "run", "org.blender.Blender"])
    return cands


def find_blenders(explicit):
    """Blender installs, newest first, one per major.minor version (they share settings)."""
    cands = [[explicit]] if explicit else blender_candidates()
    seen, by_version = set(), {}
    for cmd in cands:
        key = " ".join(cmd) if len(cmd) > 1 else os.path.realpath(cmd[0])
        if key in seen:
            continue
        seen.add(key)
        m = re.search(r"Blender (\d+)\.(\d+)", run(cmd + ["--version"], timeout=60).stdout)
        if m:
            v = (int(m.group(1)), int(m.group(2)))
            by_version.setdefault(v, Blender(cmd, v))
        elif explicit:
            raise InstallError(f"{explicit} doesn't look like a Blender executable.")
    return [by_version[v] for v in sorted(by_version, reverse=True)]


def processes():
    if IS_WIN:
        out = run(["tasklist", "/FO", "CSV", "/NH"]).stdout
        return [line.split('","')[0].strip('"').lower() for line in out.splitlines()]
    return run(["ps", "-A", "-ww", "-o", "command="]).stdout.splitlines()


def is_running(b):
    for line in processes():
        if TEST_MARKER and TEST_MARKER not in line:
            continue
        if IS_WIN:
            if line == "blender.exe":
                return True
        elif any(line == p or line.startswith(p if p.endswith("/") else p + " ") for p in b.match):
            return True
    return False


def launch(b):
    kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if IS_WIN:
        kw["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    subprocess.Popen(b.cmd + (["--", TEST_MARKER] if TEST_MARKER else []), **kw)


def reveal(path):
    """Show the file in Finder / Explorer / the file manager, so it can be dragged."""
    if TEST_MARKER:
        return
    try:
        if IS_MAC:
            run(["open", "-R", str(path)])
        elif IS_WIN:
            subprocess.Popen(["explorer", f"/select,{path}"])
        elif shutil.which("xdg-open"):
            subprocess.Popen(["xdg-open", str(path.parent)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def cli_install(b, zip_path):
    """Install and enable the extension with Blender's command line. Returns an error or None."""
    r = run(b.cmd + ["--background", "--command", "extension", "install-file",
                     "-r", "user_default", "-e", str(zip_path)], timeout=300)
    out = r.stdout + r.stderr
    if re.search(r"^STATUS (Re)?[Ii]nstalled", out, re.M):
        return None
    errors = [l for l in out.splitlines() if l.startswith(("ERROR", "FATAL"))]
    return (errors or [out.strip().splitlines()[-1] if out.strip() else "no output"])[-1]


UPGRADE = '''
import bpy
def _agent3d_upgrade():
    try:
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
            bpy.ops.extensions.package_install_files(filepath=%r, repo="user_default", enable_on_install=True)
    except Exception as e:
        print("3D-Agent MCP for Blender: update failed:", e)
bpy.app.timers.register(_agent3d_upgrade, first_interval=0.3)
print("scheduled")
'''


def wait_connected(version, message, timeout):
    live = wait_until(lambda: (p := probe()) and p[1] == version and p, message, timeout)
    if live:
        ok(f"Blender {live[0]} is connected (add-on v{live[1]})")
    else:
        warn(f"Blender didn't answer on port {PORT} yet. If the add-on is off, turn on "
             "'3D-Agent MCP for Blender' in Edit → Preferences → Add-ons.")
    return bool(live)


def drag_instructions(zip_path):
    info("Drag this file into the Blender window, then click OK:")
    info(bold(tilde(zip_path)))
    info(dim("(or Edit → Preferences → Get Extensions → ⌄ → Install from Disk…)"))


def load_into_open_blender(b, version, zip_path):
    """The add-on is installed, but this Blender was already open. Get it loaded."""
    print()
    warn(f"Blender {b.vstr} is open right now, so it hasn't loaded the add-on yet.")
    choice = choose("How do you want to load it?", [
        ("Restart Blender", "save your work and quit Blender; I'll reopen it and check the connection"),
        ("Load it without restarting", "drag the add-on file into the open Blender window"),
        ("Later", "it loads by itself the next time you start Blender"),
    ], default=1, unattended=3)
    if choice == 1:
        info("Save your work, then quit Blender (⌘Q on Mac, Ctrl+Q elsewhere).")
        info(dim("File → Open Recent brings your file back after the restart."))
        if not wait_until(lambda: not is_running(b), "Waiting for Blender to close…", 30 * 60):
            warn("Stopped waiting. The add-on loads the next time you start Blender.")
            return False
        err = cli_install(b, zip_path)  # again, in case Blender rewrote its settings on quit
        if err:
            warn(f"Couldn't re-check the install ({err}).")
        ok("Blender closed. Reopening it…")
        launch(b)
        return wait_connected(version, "Waiting for Blender to start…", 180)
    if choice == 2:
        reveal(zip_path)
        drag_instructions(zip_path)
        return wait_connected(version, "Waiting for the add-on to start in Blender…", 30 * 60)
    info("The add-on loads by itself the next time you start Blender.")
    return False


def setup_blender(version, zip_path, explicit):
    step(2, "Blender add-on")
    blenders = find_blenders(explicit)
    live = probe()
    if not blenders and not live:
        warn("Blender wasn't found.")
        info("Install Blender 4.2 or newer from https://www.blender.org/download/ and re-run this command,")
        info("or pass its path:  --blender /path/to/blender")
        drag_instructions(zip_path)
        return False
    for b in blenders:
        if b.version < (4, 2):
            warn(f"Blender {b.vstr} is older than 4.2. Use the legacy add-on install: {GUIDE}")
    blenders = [b for b in blenders if b.version >= (4, 2)]

    connected, handled = False, set()
    if live:  # our add-on already runs in an open Blender
        bver, have = live
        handled.add(bver)
        if have == version:
            ok(f"v{version} is already installed and running in the open Blender {bver}")
            connected = True
        elif vtuple(bver) < (4, 2):
            warn(f"The open Blender {bver} runs the legacy add-on v{have}. Update it by hand: {GUIDE}")
        else:
            send(UPGRADE % str(zip_path))
            if wait_until(lambda: (p := probe()) and p[1] == version,
                          f"Updating the add-on in the open Blender {bver} (v{have} → v{version})…", 60):
                ok(f"Updated to v{version} inside the open Blender {bver}, no restart needed")
                connected = True
            else:
                warn("Couldn't update the add-on inside the open Blender.")
                handled.discard(bver)  # fall back to the command-line install below
    elif port_taken():
        warn(f"Another program uses port {PORT}, so the add-on can't listen there. See {GUIDE}")

    installed, waiting = [], []
    for b in blenders:
        if b.vstr in handled:
            continue
        err = cli_install(b, zip_path)
        if err:
            fail(f"Couldn't install into Blender {b.vstr}: {err}")
            drag_instructions(zip_path)
            continue
        ok(f"Installed and enabled in Blender {b.vstr}  {dim(b.label)}")
        installed.append(b)
        if is_running(b):
            waiting.append(b)

    if connected:
        return True
    if waiting:
        return load_into_open_blender(waiting[0], version, zip_path)
    if installed:
        b = installed[0]
        if ask_yes(f"Open Blender {b.vstr} now to check the connection?", default=True, unattended=False):
            launch(b)
            return wait_connected(version, "Waiting for Blender to start…", 180)
    return False


# ---------------------------------------------------------------- 3. AI clients

def add_cli(exe, args_before, args_after, server):
    """For `claude mcp add` and `codex mcp add`: remove any old entry, then add."""
    run([exe, "mcp", "remove", *args_before, NAME], timeout=60)
    r = run([exe, "mcp", "add", *args_before, NAME, *args_after, "--", *server], timeout=60)
    return (True, "") if r.returncode == 0 else (False, ((r.stderr or r.stdout).strip().splitlines() or ["failed"])[-1])


def add_json(path, key, entry, template=None):
    """Put `entry` at data[key][NAME] in a JSON config file, keeping everything else."""
    data = dict(template or {})
    if path.exists() and path.read_text(encoding="utf-8").strip():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            return False, f"couldn't parse {tilde(path)} (does it have comments?). Add the server by hand: {GUIDE}"
        if not isinstance(data, dict) or not isinstance(data.get(key, {}), dict):
            return False, f"unexpected format in {tilde(path)}. Add the server by hand: {GUIDE}"
        shutil.copy2(path, path.with_name(path.name + ".bak"))
    data.setdefault(key, {})[NAME] = entry
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    return True, tilde(path)


def find_clients(uv):
    """[(name, needs_restart, register_function)] for the AI clients on this computer."""
    h, server = Path.home(), [uv, "run", str(HOME / "server.py")]
    env = {"AGENT3D_MCP_PORT": str(PORT)} if PORT != 9876 else {}
    std = {"command": server[0], "args": server[1:], **({"env": env} if env else {})}
    env_flags = lambda flag: [x for k, v in env.items() for x in (flag, f"{k}={v}")]
    found = []

    if exe := shutil.which("claude"):
        found.append(("Claude Code", False, lambda exe=exe: add_cli(exe, ["--scope", "user"], env_flags("-e"), server)))
    if exe := shutil.which("codex"):
        found.append(("Codex CLI", False, lambda exe=exe: add_cli(exe, [], env_flags("--env"), server)))
    if shutil.which("gemini") or (h / ".gemini").is_dir():
        found.append(("Gemini CLI", False, lambda: add_json(h / ".gemini/settings.json", "mcpServers", std)))
    if shutil.which("opencode") or (h / ".config/opencode").is_dir():
        oc = h / ".config/opencode/opencode.json"
        if not oc.exists() and oc.with_suffix(".jsonc").exists():
            oc = oc.with_suffix(".jsonc")
        entry = {"type": "local", "command": server, "enabled": True, **({"environment": env} if env else {})}
        found.append(("opencode", False, lambda: add_json(oc, "mcp", entry, {"$schema": "https://opencode.ai/config.json"})))
    if (h / ".kimi-code").is_dir():
        found.append(("Kimi Code", False, lambda: add_json(h / ".kimi-code/mcp.json", "mcpServers", std)))
    desktop = (h / "Library/Application Support/Claude" if IS_MAC
               else Path(os.environ.get("APPDATA", h)) / "Claude" if IS_WIN else h / ".config/Claude")
    if desktop.is_dir():
        found.append(("Claude Desktop", True, lambda: add_json(desktop / "claude_desktop_config.json", "mcpServers", std)))
    if (h / ".cursor").is_dir():
        found.append(("Cursor", True, lambda: add_json(h / ".cursor/mcp.json", "mcpServers", std)))
    if (h / ".codeium/windsurf").is_dir():
        found.append(("Windsurf", True, lambda: add_json(h / ".codeium/windsurf/mcp_config.json", "mcpServers", std)))
    if (h / ".lmstudio").is_dir():
        found.append(("LM Studio", True, lambda: add_json(h / ".lmstudio/mcp.json", "mcpServers", std)))
    return found, server


def setup_clients(uv):
    step(3, "AI clients")
    found, server = find_clients(uv)
    if not found:
        warn(f"No AI client found. Add this MCP server to yours ({GUIDE}):")
        info(bold(" ".join(f'"{a}"' if " " in a else a for a in server)))
        return []
    info("Found: " + ", ".join(name for name, _, _ in found))
    if not ask_yes(f"Connect 3D-Agent MCP to {'it' if len(found) == 1 else 'them'}?", default=True, unattended=True):
        info(f"Skipped. To connect a client by hand: {GUIDE}")
        return []
    restart = []
    for name, needs_restart, register in found:
        good, note = register()
        if good:
            ok(name + (f"  {dim(note)}" if note else ""))
            if needs_restart:
                restart.append(name)
        else:
            fail(f"{name}: {note}")
    return restart


# ---------------------------------------------------------------- main

def main():
    global INTERACTIVE
    p = argparse.ArgumentParser(description="Install 3D-Agent MCP for Blender.")
    p.add_argument("-y", "--yes", action="store_true", help="don't ask questions; use the defaults")
    p.add_argument("--blender", metavar="PATH", default=os.environ.get("BLENDER"), help="the Blender executable to use")
    p.add_argument("--no-blender", action="store_true", help="skip installing the Blender add-on")
    p.add_argument("--no-clients", action="store_true", help="skip connecting AI clients")
    p.add_argument("--source", metavar="DIR", type=Path, help="install from a local checkout instead of the latest release")
    p.add_argument("--uv", metavar="PATH", default=os.environ.get("AGENT3D_UV"), help="the uv executable to put in client configs")
    args = p.parse_args()
    INTERACTIVE = sys.stdin.isatty() and not args.yes

    here = Path(__file__).resolve().parent
    if args.source is None and (here / "extension/blender_manifest.toml").is_file() and (here / "server.py").is_file():
        args.source = here  # running from a git checkout
    uv = args.uv or shutil.which("uv")
    if not uv:
        raise InstallError("uv was not found. Install it from https://docs.astral.sh/uv/ or use install.sh / install.ps1.")
    uv = os.path.abspath(uv)  # GUI apps often lack ~/.local/bin on PATH, so configs use the full path

    print(f"\n{bold('3D-Agent MCP for Blender')}  {dim('lets your AI agent run Python inside Blender')}")

    step(1, "Download")
    if args.source:
        version, zip_path = from_source(args.source.resolve())
        ok(f"Built v{version} from {tilde(args.source.resolve())}")
    else:
        version, zip_path = fetch_release()
        ok(f"Downloaded v{version}")
    info(dim(f"server.py and the add-on are in {tilde(HOME)}"))

    connected = None if args.no_blender else setup_blender(version, zip_path, args.blender)
    restart = [] if args.no_clients else setup_clients(uv)

    print(f"\n{bold(green('Done.'))}")
    if restart:
        names = ", ".join(restart[:-1]) + " and " + restart[-1] if len(restart) > 1 else restart[0]
        info(f"Restart {names} so {'it loads' if len(restart) == 1 else 'they load'} the new server.")
    if not connected:
        info("Open Blender (the add-on starts with it), then ask your agent:")
    else:
        info("Ask your agent:")
    info(bold('"Make 3 cubes in Blender."'))
    info(dim("Run this command again any time to update."))
    info(dim("While the add-on is on, any program on this computer can run Python in Blender."))
    info(dim("Turn it off in Edit → Preferences → Add-ons when you don't need it."))
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n  Cancelled.")
        sys.exit(130)
    except InstallError as e:
        print()
        fail(str(e))
        sys.exit(1)
