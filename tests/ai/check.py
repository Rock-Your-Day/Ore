#!/usr/bin/env python3
"""Check the AI scorer as a caller sees it, including its exit status."""
import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

here = Path(__file__).resolve().parent
good = "import sys\nprint(sum(map(int, sys.stdin.read().split())), '  \\n')\n"


class Scorer(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.solution = self.folder / "sum_numbers.py"
        self.tmp = self.folder / "temporary files"
        self.tmp.mkdir()

    def score(self, *args, directory="."):
        return subprocess.run([sys.executable, here / "run.py", directory, *args], cwd=self.folder,
                              env=dict(os.environ, TMPDIR=str(self.tmp)), text=True, capture_output=True, timeout=60)

    def test_correct_solution(self):
        self.solution.write_text(good)
        p = self.score("py", "sum_numbers")
        self.assertEqual((p.returncode, p.stdout), (0, "1/1 passed (0 did not compile)\n"), p)

    def test_wrong_output(self):
        self.solution.write_text("print(-1)\n")
        p = self.score("py", "sum_numbers")
        self.assertEqual(p.returncode, 1, p)
        self.assertIn("FAIL sum_numbers: test 0: line 1", p.stdout)
        self.assertIn("0/1 passed", p.stdout)

    def test_correct_output_but_failed_process(self):
        self.solution.write_text(good + "sys.exit(7)\n")
        p = self.score("py", "sum_numbers")
        self.assertEqual(p.returncode, 1, p)
        self.assertIn("exit code 7", p.stdout)

    def test_compile_error(self):
        shutil.copy(here.parent / "bad/arg_count.ore", self.folder / "sum_numbers.ore")
        p = self.score("ore", "sum_numbers")
        self.assertEqual(p.returncode, 1, p)
        self.assertIn("E16", p.stdout)
        self.assertIn("0/1 passed (1 did not compile)", p.stdout)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_no_names_means_every_task(self):
        p = self.score("py")
        self.assertEqual(p.returncode, 1, p)
        self.assertIn("FAIL sum_numbers: missing", p.stdout)
        self.assertIn("0/100 passed", p.stdout)

    def test_unknown_names_stop_the_entire_run(self):
        self.solution.write_text("open('ran', 'w').close()\n" + good)
        for names in [("typo",), ("sum_numbers", "typo", "unknown_name")]:
            with self.subTest(names=names):
                p = self.score("py", *names)
                self.assertEqual((p.returncode, p.stdout), (2, ""), p)
                for name in set(names) - {"sum_numbers"}:
                    self.assertIn(name, p.stderr)
                self.assertFalse((self.folder / "ran").exists())

    def test_bad_arguments(self):
        for args in [(), ("python", "sum_numbers")]:
            with self.subTest(args=args):
                p = self.score(*args)
                self.assertEqual(p.returncode, 2, p)
                self.assertNotIn("Traceback", p.stderr)
        p = self.score("py", "sum_numbers", "--json", directory="absent")
        self.assertEqual((p.returncode, p.stdout), (2, ""), p)
        self.assertIn("absent", p.stderr)

    def test_json_reports_every_selected_task(self):
        self.solution.write_text(good)
        p = self.score("py", "sum_numbers", "min_max_avg", "--json")
        self.assertEqual(p.returncode, 1, p)
        report = json.loads(p.stdout)
        self.assertEqual(report["language"], "py")
        self.assertEqual((report["passed"], report["total"], report["compile_failures"]), (1, 2, 0))
        self.assertEqual(report["results"], [
            {"name": "sum_numbers", "passed": True, "reason": ""},
            {"name": "min_max_avg", "passed": False, "reason": "missing"},
        ])


if __name__ == "__main__":
    unittest.main()
