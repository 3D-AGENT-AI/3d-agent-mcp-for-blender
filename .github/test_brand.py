"""Regression tests for the supported README introduction formats."""

import shutil
import tempfile
import unittest
from pathlib import Path

import check_brand as brand


class Introduction(unittest.TestCase):
    def test_visible_images(self):
        banner = f'<img src="{brand.URL}" width="100%" alt="3D-Agent MCP for Blender">'
        badges = [
            f"https://img.shields.io/{part}"
            for part in (
                "pypi/v/3d-agent-mcp-for-blender?color=DB582C",
                "badge/Blender-4.2%2B-DB582C",
                "badge/license-GPL--3.0-DB582C",
            )
        ]
        html = "\n".join([banner, *(f'<img src="{url}">' for url in badges)])
        markdown = "\n\n".join(
            [banner, *(f"![Badge]({url})" for url in reversed(badges))]
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / ".github").mkdir()
            shutil.copyfile(brand.IMAGE, root / brand.IMAGE)

            def rules(text):
                (root / "README.md").write_text(text, encoding="utf-8")
                return {rule for rule, _ in brand.inspect(root)}

            self.assertFalse(rules(html))
            self.assertFalse(rules(markdown))
            for example in [
                html.replace("width=", 'width="10" width='),
                html.replace("src=", 'src="other" src='),
                "\n".join("    " + line for line in html.splitlines()),
                "~~~html\n" + html + "\n~~~",
                "`" + "\n" + html + "\n" + "`",
                "``" + "\n" + html + "\n" + "``",
                "<pre>" + html + "</pre>",
                "<!--" + html + "-->",
            ]:
                with self.subTest(example=example):
                    self.assertIn("R113", rules(example))
            self.assertIn("R010", rules(markdown.replace("DB582C", "FF0000")))
