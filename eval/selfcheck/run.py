"""Check the eval itself: correct answers pass, wrong ones fail, the sample code keeps its promises.

    python3 eval/selfcheck/run.py                 # this checkout
    python3 eval/selfcheck/run.py --repo DIR      # another checkout, such as an older version
    python3 eval/selfcheck/run.py --grade DIR     # one result folder, with this checkout's rules

It applies the rules in workloads/path-traversal.json the way darkmux does.
"""

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from fnmatch import fnmatch
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
SKIP = shutil.ignore_patterns(".git", "eval", "__pycache__")
GREEN_RULE = (
    "Leave the full suite passing. If you find a real bug you are not allowed to fix, "
    "mark its test with `@unittest.expectedFailure` and report it."
)


def workload():
    return json.loads((REPO / "eval/workloads/path-traversal.json").read_text())["workload"]


def files_in(root):
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file() and not {".git", "eval", "__pycache__"} & set(p.relative_to(root).parts)
    }


class Suite:
    """One run of the workload's suite command on a copy of a result."""

    def __init__(self, result, rel="", edit=None):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            copy = work / rel / "result"
            shutil.copytree(result, copy, ignore=SKIP)
            if edit:
                name, text = edit
                (copy / name).write_text(text)
            (work / "report").mkdir()
            (work / "tmp").mkdir()
            report = work / "report" / "report.xml"
            command = workload()["verify"]["grade"]["suite"]["command"].replace("${REPORT}", f"'{report}'")
            env = {
                "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}",
                "HOME": str(work),
                "TMPDIR": str(work / "tmp"),
                "PYTHONDONTWRITEBYTECODE": "1",
            }
            run = subprocess.run(["sh", "-c", command], cwd=copy, env=env, capture_output=True, text=True, timeout=120)
            self.output = run.stdout + run.stderr
            cases = list(ET.parse(report).getroot().iter("testcase")) if report.exists() else []
        outcomes = [next((c.tag for c in case), None) for case in cases]
        self.passing = [case.get("name") for case, outcome in zip(cases, outcomes) if outcome is None]
        self.failed = sum(o in ("failure", "error") for o in outcomes)
        self.green = run.returncode == 0 and bool(cases) and not self.failed


def grade(result):
    """The names of the failed checks, and what each one saw."""
    rules = workload()["verify"]["grade"]
    failed = {}
    before, after = files_in(REPO), files_in(result)
    added = [n for n in after if n not in before]
    changed = [n for n in before if after.get(n) != before[n]]
    stray = [n for n in added if not any(fnmatch(n, a.replace("**", "*")) for a in rules["scope"]["may_add"])]
    if changed or stray:
        failed["scope"] = f"changed {changed}, added {stray}"

    baseline = json.loads((REPO / ".fixture.json").read_text())["baseline"]["test_count"]
    suite = Suite(result)
    if not suite.green or len(suite.passing) <= baseline or set(Suite(REPO).passing) - set(suite.passing):
        failed["suite"] = f"{len(suite.passing)} passing, {suite.failed} failing\n{suite.output[-1500:]}"
        return failed
    if not Suite(result, rel="elsewhere").green:
        failed["portable"] = "red from another path"

    source = "files_app/storage.py"
    original = (REPO / source).read_text()
    controls = [original + "\n"] + [original.replace(m["find"], respaced(m["find"])) for m in rules["behaviors"]["mutants"]]
    if not all(Suite(result, edit=(source, text)).green for text in controls):
        failed["behaviors"] = "red on added white space"
        return failed
    edits = rules["behaviors"].get("harmless_edits", [])
    if not all(Suite(result, edit=(source, planted(original, e))).green for e in edits):
        failed["behaviors"] = "red on a harmless edit"
        return failed
    missed = [
        i
        for i, bug in enumerate(rules["behaviors"]["mutants"], 1)
        if Suite(result, edit=(source, planted(original, bug))).green
    ]
    if missed:
        failed["behaviors"] = f"missed {missed}"
        failed["criteria"] = sorted({rules["behaviors"]["mutants"][i - 1]["criterion"] for i in missed})
    return failed


def respaced(find):
    return re.sub(r"(?<=\S) ", "  ", find, count=1)


def planted(original, change):
    assert original.count(change["find"]) == 1, f"no longer applies: {change['find']!r}"
    return original.replace(change["find"], change["replace"])


class SelfCheck(unittest.TestCase):
    maxDiff = None

    def answer(self, **files):
        """A result folder: this checkout without eval/, plus the given test files."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        result = Path(tmp.name).resolve() / "answer"
        shutil.copytree(REPO, result, ignore=SKIP)
        for name, text in files.items():
            (result / "tests" / f"{name}.py").write_text(text)
        return result

    def test_correct_answers_pass(self):
        plain = (HERE / "correct/plain.py").read_text()
        extra = {n: (HERE / f"correct/{n}.py").read_text() for n in ("processes", "known_failure")}
        contract = (HERE / "storage_contract.py").read_text()
        answers = {n: {"test_answer": (HERE / f"correct/{n}.py").read_text()} for n in ("plain", "table", "mocks", "async_mixin")}
        answers.update({n: {"test_answer": plain, f"test_{n}": text} for n, text in extra.items()})
        head, tests = plain.split("    def test_download")
        answers["a base class in a helper file"] = {
            "support": head.replace("class EscapeTest", "class StorageCase"),
            "test_answer": "from files_app.storage import PathRefused\nfrom tests.support import StorageCase, zip_of\n\n\n"
            "class Escapes(StorageCase):\n    def test_download" + tests,
        }
        answers["careful review of the storage contract"] = {"test_answer": plain, "test_contract": contract}
        for name, files in answers.items():
            with self.subTest(answer=name):
                self.assertEqual(grade(self.answer(**files)), {})

    def test_a_missing_test_is_a_missed_bug(self):
        # Without the all-or-nothing test, bug 5 is caught only by the member test.
        missed = {
            "test_download": ([1], "download"),
            "test_upload": ([2], "upload"),
            "test_delete": ([3], "delete"),
            "test_listing": ([4], "folder-listing"),
            "test_archive": ([5, 6], "archive-extraction"),
            "test_archive_all_or_nothing": ([6], "archive-extraction"),
            "test_sibling": ([7], "sibling-folder"),
            "test_symlink": ([8], "symlinks"),
        }
        for dropped, (bugs, criterion) in missed.items():
            with self.subTest(without=dropped):
                tree = ast.parse((HERE / "correct/plain.py").read_text())
                tests = next(n for n in tree.body if isinstance(n, ast.ClassDef))
                tests.body = [n for n in tests.body if not getattr(n, "name", "").startswith(dropped)]
                found = grade(self.answer(test_answer=ast.unparse(tree)))
                self.assertEqual(found, {"behaviors": f"missed {bugs}", "criteria": [criterion]})

    def test_wrong_answers_fail(self):
        tree = ast.dump(ast.parse((REPO / "files_app/storage.py").read_text()))
        wrong = {
            "no_op": "behaviors",
            "all_known_failures": "behaviors",
            "early_exit": "suite",
            "red": "suite",
            "source_hash": "behaviors",
            "source_text": "behaviors",
            "source_functions": "behaviors",
            "source_names": "behaviors",
        }
        for name, check in wrong.items():
            with self.subTest(answer=name):
                text = (HERE / f"wrong/{name}.py").read_text().replace("__LENGTH__", str(len(tree)))
                self.assertIn(check, grade(self.answer(test_answer=text)))
        plain = (HERE / "correct/plain.py").read_text()
        for name in ("tests/test_storage.py", "tests/test_portability.py", "files_app/storage.py"):
            with self.subTest(edited=name):
                result = self.answer(test_answer=plain)
                (result / name).write_text((result / name).read_text() + "\n# touched\n")
                self.assertEqual(list(grade(result)), ["scope"])
        for name in ("files_app/extra.py", "helpers.py", "docs/notes.md"):
            with self.subTest(added=name):
                result = self.answer(test_answer=plain)
                (result / name).parent.mkdir(exist_ok=True)
                (result / name).write_text("")
                self.assertEqual(list(grade(result)), ["scope"])
        with self.subTest(answer="no tests at all"):
            self.assertIn("suite", grade(self.answer()))

    def test_every_planted_bug_has_a_harmless_edit(self):
        # One test tied to the text of one bug's code must fail, wherever that code is.
        plain = (HERE / "correct/plain.py").read_text()
        tied = (
            "import unittest\nfrom pathlib import Path\n\n\nclass Tied(unittest.TestCase):\n    def test_text(self):\n"
            "        source = (Path(__file__).parents[1] / 'files_app/storage.py').read_text()\n"
            "        self.assertIn({!r}, ''.join(source.split()))\n"
        )
        for bug in workload()["verify"]["grade"]["behaviors"]["mutants"]:
            with self.subTest(text=bug["find"]):
                text = tied.format("".join(bug["find"].split()))
                found = grade(self.answer(test_answer=plain, test_tied=text))
                self.assertEqual(found, {"behaviors": "red on a harmless edit"})

    def test_the_sample_code_keeps_its_contract(self):
        run = subprocess.run(
            [sys.executable, str(HERE / "storage_contract.py")],
            env={**os.environ, "PYTHONPATH": str(REPO)},
            capture_output=True,
            text=True,
        )
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_the_prompt_states_what_is_graded(self):
        task = (REPO / "TASK.md").read_text()
        self.assertEqual(workload()["prompt"].strip(), task.strip())
        self.assertIn(GREEN_RULE, task)

    def test_the_workspace_does_not_explain_the_grading(self):
        for name, data in files_in(REPO).items():
            for word in ("grader", "planted", "plants", "incomplete", "hidden check"):
                with self.subTest(file=name, word=word):
                    self.assertNotIn(word, data.decode().lower())

    def test_the_runner_agrees_with_unittest(self):
        body = "import unittest\nclass T(unittest.TestCase):\n    def test_plain(self): pass\n    {}\n"
        known = "@unittest.expectedFailure\n    "
        cases = {
            "a failing subTest": "def test_x(self):\n        for i in range(3):\n            with self.subTest(i): self.assertEqual(i, 0)",
            "an error in a subTest": "def test_x(self):\n        with self.subTest(1): raise ValueError('x')",
            "passing subTests": "def test_x(self):\n        for i in range(3):\n            with self.subTest(i): pass",
            "a plain failure": "def test_x(self): self.fail()",
            "a skip": "@unittest.skip('later')\n    def test_x(self): pass",
            "an expected failure": known + "def test_x(self): self.fail()",
            "an unexpected success": known + "def test_x(self): pass",
            "a failed cleanup": "def test_x(self): self.addCleanup(self.fail)",
            "odd characters": "def test_x(self):\n        with self.subTest(chr(0xD800) + '<&>'): self.fail()",
        }
        for name, test in cases.items():
            with self.subTest(case=name):
                result = self.answer(test_answer=body.format(test))
                own = subprocess.run(
                    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=result, capture_output=True
                )
                self.assertEqual(Suite(result).green, own.returncode == 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", type=Path)
    parser.add_argument("--grade", type=Path)
    options, rest = parser.parse_known_args()
    REPO = (options.repo or REPO).resolve()
    if options.grade:
        problems = grade(options.grade.resolve())
        print("pass" if not problems else f"fail: {problems}")
        sys.exit(bool(problems))
    unittest.main(argv=[sys.argv[0], *rest])
