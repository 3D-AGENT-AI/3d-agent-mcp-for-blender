"""Verify the README banner and three badges offline. Requires Python 3.10+."""

import argparse
import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

IMAGE = ".github/banner.png"
DIGEST = "d8b1bc32976fca027cbb3fd7ec5d9e0b56a15cb77b8cd7a6957f9826ebfb0796"
ORANGE = "DB582C"
URL = (
    "https://raw.githubusercontent.com/3D-AGENT-AI/3d-agent-mcp-for-blender/main/"
    + IMAGE
)
BADGES = {
    "PyPI": "/pypi/v/3d-agent-mcp-for-blender",
    "Blender": "/badge/Blender-",
    "license": "/badge/license-",
}


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.duplicates = False
        self.code = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"pre", "code"}:
            self.code += 1
        elif tag == "img" and not self.code:
            if len({k for k, _ in attrs}) != len(attrs):
                self.duplicates = True
            self.images.append(dict(attrs))

    def handle_endtag(self, tag):
        if tag in {"pre", "code"} and self.code:
            self.code -= 1

    def handle_data(self, text):
        if self.code:
            return
        for match in re.finditer(r"(?<!\\)!\[([^\]\n]*)\]\((https://[^\s)]+)\)", text):
            self.images.append({"alt": match[1], "src": match[2]})


def introduction(text):
    """Read the top-level introduction, stopping before instructions or examples."""
    lines = []
    for line in text.expandtabs(4).splitlines():
        if re.match(r"^ *(?:## |`{3}|~{3})", line):
            break
        if not line.startswith("    "):
            lines.append(line)
    # A code span may cross line breaks. Only a run of matching length closes it.
    return re.sub(
        r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", "", "\n".join(lines), flags=re.DOTALL
    )


def regular_file(root, file):
    return (
        file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(root)
    )


def inspect(root):
    banner_file = root / IMAGE
    if (
        not regular_file(root, banner_file)
        or hashlib.sha256(banner_file.read_bytes()).hexdigest() != DIGEST
    ):
        yield "R003", "Restore the approved 2560 × 800 Obsidian banner."
    readme = root / "README.md"
    if not regular_file(root, readme):
        yield "R113", "Missing README.md."
        return
    parser = Images()
    parser.feed(introduction(readme.read_text(encoding="utf-8")))
    parser.close()
    if parser.duplicates:
        yield "R113", "Remove duplicate image attributes."
    banner, *badges = parser.images or [{}]
    if banner.get("src") != URL or banner.get("width") != "100%" or "height" in banner:
        yield "R113", "Use the approved banner URL at 100% width with automatic height."
    if "3D-Agent MCP for Blender" not in (banner.get("alt") or ""):
        yield "R103", "Name the integration in the banner text alternative."
    if len(badges) != len(BADGES):
        yield "R113", "Keep the PyPI, Blender and license badges in the introduction."
        return
    missing = set(BADGES)
    for attrs in badges:
        try:
            url = urlsplit(attrs.get("src") or "")
        except ValueError:
            yield "R113", "Fix the malformed badge URL."
            continue
        if url.scheme != "https" or url.netloc != "img.shields.io":
            yield "R113", "Use HTTPS badges from img.shields.io."
            continue
        if url.path == BADGES["PyPI"]:
            name, fallback = "PyPI", ""
        else:
            name = next(
                (
                    name
                    for name in ("Blender", "license")
                    if url.path.startswith(BADGES[name])
                ),
                None,
            )
            if not name:
                continue
            text, _, fallback = url.path[len(BADGES[name]) :].rpartition("-")
            if not text or not fallback:
                yield "R113", f"Keep both the {name} badge text and color."
                continue
        missing.discard(name)
        colors = parse_qs(url.query, keep_blank_values=True).get("color", [fallback])
        if len(colors) != 1 or colors[0].upper() != ORANGE:
            yield "R010", f"Use #{ORANGE} on the {name} badge."
    if missing:
        yield "R113", "Missing badge(s) for " + ", ".join(sorted(missing)) + "."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, nargs="?", default=Path.cwd())
    findings = list(inspect(parser.parse_args().checkout.resolve()))
    for rule, message in findings:
        print(rule, message)
    if findings:
        raise SystemExit(1)
    print("Verified the README banner, alternative text and three orange badges.")


if __name__ == "__main__":
    main()
