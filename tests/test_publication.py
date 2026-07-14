import ast
import unittest
from pathlib import Path

from src.common.config import PROJECT_ROOT


class PublicationReadinessTests(unittest.TestCase):
    def test_readme_contains_copy_paste_commands(self) -> None:
        readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
        commands = [
            "python -m src.cli generate-demo-data",
            "python -m src.cli run --workflow transaction-pattern-analysis",
            "python -m src.cli run --workflow bank-tax-evidence-reconciliation",
            "python -m src.cli run-all",
            "python -m src.cli privacy-scan",
            "pytest",
        ]
        self.assertTrue(all(command in readme for command in commands))
        self.assertIn('python -m pip install -e ".[dev]"', readme)
        self.assertIn("npm ci", readme)
        self.assertIn(
            "The project does not provide tax, legal, accounting, regulatory, financial, or compliance advice.",
            readme,
        )

    def test_node_runtime_and_lockfile_are_declared(self) -> None:
        package = (PROJECT_ROOT / "package.json").read_text(encoding="utf-8")
        self.assertIn('"node": ">=22 <25"', package)
        self.assertTrue((PROJECT_ROOT / "package-lock.json").is_file())

    def test_public_python_uses_only_declared_runtime_dependencies(self) -> None:
        standard_library = {
            "__future__", "argparse", "collections", "copy", "csv", "dataclasses", "datetime", "decimal",
            "html", "json", "os", "pathlib", "re", "shutil", "subprocess", "sys", "typing",
            "unittest", "xml", "zipfile"
        }
        unexpected: set[str] = set()
        for path in (PROJECT_ROOT / "src").rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    unexpected.update(name.name.split(".")[0] for name in node.names if name.name.split(".")[0] not in standard_library)
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    top_level = node.module.split(".")[0]
                    if top_level not in standard_library and top_level != "src":
                        unexpected.add(top_level)
        self.assertEqual(unexpected, set())

    def test_public_source_has_no_user_specific_absolute_path(self) -> None:
        for directory in ["src", "scripts", "config", "docs"]:
            for path in (PROJECT_ROOT / directory).rglob("*"):
                if path.is_file() and path.suffix.lower() in {".py", ".mjs", ".json", ".md"}:
                    text = path.read_text(encoding="utf-8")
                    self.assertNotIn("/" + "Users/", text, path.as_posix())
                    self.assertNotRegex(text, r"[A-Za-z]:\\\\")


if __name__ == "__main__":
    unittest.main()
