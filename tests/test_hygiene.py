"""Rules that keep the code tidy. They read the sources and start nothing."""

import ast
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TREES = {path.relative_to(ROOT): ast.parse(path.read_text(encoding="utf-8"))
         for folder in ("atelier", "tools", "tests") for path in sorted((ROOT / folder).glob("*.py"))}


def nodes(tree, *kinds):
    return (node for node in ast.walk(tree) if isinstance(node, kinds))


class HygieneTests(unittest.TestCase):
    def none(self, found):
        self.assertEqual(list(found), [])

    def test_every_import_is_used(self):
        for path, tree in TREES.items():
            used = {node.id for node in nodes(tree, ast.Name)}
            for node in nodes(tree, ast.Import, ast.ImportFrom):
                self.none(f"{path}:{node.lineno} {a.name}" for a in node.names if (a.asname or a.name).split(".")[0] not in used)

    def test_every_constant_and_function_is_used(self):
        words = Counter(re.findall(r"\w+", "\n".join(
            path.read_text(encoding="utf-8") for folder in ("atelier", "tools", "tests")
            for path in (ROOT / folder).iterdir() if path.suffix in (".py", ".qml", ".js"))))
        methods = re.compile(r"[a-z]+_[a-z]+")  # metrics.py finds these from the name of the measurement
        for path, tree in TREES.items():
            for node in tree.body:
                names = [t.id for t in node.targets if isinstance(t, ast.Name)] if isinstance(node, ast.Assign) else \
                    [node.name] if isinstance(node, (ast.FunctionDef, ast.ClassDef)) else []
                self.none(f"{path}:{node.lineno} {n}" for n in names if words[n] == 1 and not n.endswith("Tests"))
            for node in nodes(tree, ast.ClassDef):
                self.none(f"{path}:{f.lineno} {f.name}" for f in node.body if isinstance(f, ast.FunctionDef)
                          and words[f.name] == 1 and not f.name.startswith("test_") and not f.name.endswith(("Event", "eventFilter", "nextCheckState", "__"))
                          and not (path.name == "metrics.py" and methods.fullmatch(f.name)))

    def test_programs_and_requests_have_a_time_limit(self):
        for path, tree in TREES.items():
            for node in nodes(tree, ast.Call):
                name, given = ast.unparse(node.func), {k.arg for k in node.keywords}
                if path.parts[0] == "atelier" and re.fullmatch(r"subprocess\.(run|check_\w+)|urllib\.request\.urlopen", name):
                    self.assertIn("timeout", given, f"{path}:{node.lineno}")
                self.assertNotIn(name, ("eval", "exec", "os.system", "pickle.loads", "tempfile.mktemp"), f"{path}:{node.lineno}")
                self.assertNotIn("shell", given, f"{path}:{node.lineno}")

    def test_no_error_is_hidden_without_naming_it(self):
        for path, tree in TREES.items():
            self.none(f"{path}:{n.lineno}" for n in nodes(tree, ast.ExceptHandler)
                      if n.type is None or len(n.body) == 1 and isinstance(n.body[0], ast.Pass)
                      and ast.unparse(n.type) in ("Exception", "BaseException"))

    def test_lines_and_translations_are_written_once_and_short(self):
        for path, tree in TREES.items():
            for i, line in enumerate((ROOT / path).read_text(encoding="utf-8").splitlines(), 1):
                self.assertEqual(line, line.rstrip(), f"{path}:{i}")
                self.assertTrue(len(line) <= 160 or path.name == "language.py", f"{path}:{i} {len(line)}")
            for node in nodes(tree, ast.Dict):
                keys = Counter(k.value for k in node.keys if isinstance(k, ast.Constant))
                self.none(f"{path}:{node.lineno} {key}" for key, count in keys.items() if count > 1)

    def test_every_translation_is_used(self):
        """A text is written whole, or starts with a constant such as “Center ”."""
        table = Path("atelier/language.py")
        texts = {node.value for path, tree in TREES.items() if path.parts[0] == "atelier" and path != table
                 for node in nodes(tree, ast.Constant) if isinstance(node.value, str)}
        starts = tuple(text for text in texts if len(text) > 5 and text.endswith(" "))
        drawn = "".join(path.read_text(encoding="utf-8") for path in (ROOT / "atelier").iterdir() if path.suffix in (".qml", ".js"))
        french = next(node.value for node in TREES[table].body
                      if isinstance(node, ast.Assign) and node.targets[0].id == "FRENCH")
        self.none(key.value for key in french.keys
                  if key.value not in texts and not key.value.startswith(starts) and f'"{key.value}"' not in drawn)

    def test_every_resource_is_packaged(self):
        script = (ROOT / "packaging/install-files.sh").read_text(encoding="utf-8")
        self.none(p.name for p in (ROOT / "atelier").iterdir()
                  if p.is_file() and p.suffix not in (".py", ".pyc") and p.name not in script)


if __name__ == "__main__":
    unittest.main()
