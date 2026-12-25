import json
import unittest

from projects import ROOT, apply
from run import load, problem


class Problem(unittest.TestCase):
    def test_a_refused_case_needs_the_right_message(self) -> None:
        case = {"expect": "refused", "message": ["goal returns"]}
        self.assertIsNone(problem(case, 1, "goal returns : ...", None))
        self.assertIn("without the message", problem(case, 1, "no such target", None))
        self.assertIn("should be refused", problem(case, 0, "goal returns", None))

    def test_output_is_compared_exactly(self) -> None:
        case = {"expect": "output", "stdout": "1\n"}
        self.assertIsNone(problem(case, 0, "", "1\n"))
        self.assertIn("printed", problem(case, 0, "", "1"))
        self.assertIn("didn't build", problem(case, 1, "", None))

    def test_every_case_is_well_formed(self) -> None:
        self.assertTrue(load([]))


class Projects(unittest.TestCase):
    def test_every_change_fits_its_project(self) -> None:
        for file in ROOT.glob("*/checks.json"):
            sources = {str(p.relative_to(file.parent)): p.read_text() for p in file.parent.rglob("*") if p.suffix in {".rt", ".antt"}}
            for check in json.loads(file.read_text())["checks"]:
                changed = apply(sources, check["changes"])
                self.assertTrue(changed != sources or not check["changes"], check["name"])


if __name__ == "__main__":
    unittest.main()
