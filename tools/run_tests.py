"""Run unittest under Xvfb, keeping a machine-readable list of problems."""
import json
from pathlib import Path
import sys
import unittest


def main(out, keyword, patterns):
    suite = unittest.TestSuite()
    loader = unittest.TestLoader()
    if keyword:
        loader.testNamePatterns = [f"*{keyword}*"]
    for pattern in patterns:
        tests = loader.discover("tests", pattern=pattern)
        if not tests.countTestCases():
            sys.exit(f"Aucun test trouvé pour {pattern} {keyword}")
        suite.addTests(tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    problems = [test.id() for test, _ in result.errors + result.failures + result.skipped]
    problems.extend(test.id() for test in result.unexpectedSuccesses)
    data = dict(count=result.testsRun, skipped=len(result.skipped), problems=problems)
    (out / "tests.json").write_text(json.dumps(data, indent=2) + "\n")
    if result.skipped:
        print("Contrôle incomplet · tests ignorés", file=sys.stderr)
    return 0 if result.wasSuccessful() and not result.skipped else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), sys.argv[2], sys.argv[3:]))
