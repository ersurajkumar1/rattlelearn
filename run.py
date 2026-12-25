"""Builds each case and compares the result with its case.json.

python3 run.py                     every case (needs Bazel and RATTLE_WORKSPACE)
python3 run.py max hello           only these cases
python3 run.py --lessons FOLDER    checks that lesson code here still matches the lessons
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent
EXPECTED = {"proved", "refused", "output"}


def load(names: list[str]) -> dict[str, dict]:
    folders = [ROOT / "cases" / name for name in names] or sorted((ROOT / "cases").iterdir())
    cases = {f.name: json.loads((f / "case.json").read_text()) for f in folders if f.is_dir()}
    for name, case in cases.items():
        assert case["expect"] in EXPECTED, f"{name}: unknown result {case['expect']!r}"
        assert case["expect"] != "refused" or case["message"], f"{name}: needs a message"
        assert case["expect"] != "output" or "stdout" in case, f"{name}: needs stdout"
    return cases


def problem(case: dict, code: int, log: str, stdout: str | None) -> str | None:
    """Says what is wrong, or None. A build that fails for another reason isn't a pass."""
    if case["expect"] == "refused":
        if code == 0:
            return "it built, but it should be refused"
        missing = [part for part in case["message"] if part not in log]
        return f"it failed without the message {missing}" if missing else None
    if code != 0:
        return "it didn't build"
    missing = [part for part in case.get("message", []) if part not in log]
    if missing:
        return f"it passed without the text {missing}"
    if case["expect"] == "output" and stdout != case["stdout"]:
        return f"it printed {stdout!r}"
    return None


def bazel(command: str, *args: str) -> subprocess.CompletedProcess[str]:
    override = f"--override_module=rattle={os.environ['RATTLE_WORKSPACE']}"
    return subprocess.run(["bazel", command, override, *args], cwd=ROOT, capture_output=True, text=True)


def run(name: str, case: dict) -> str | None:
    label = f"//cases/{name}:{case['target']}"
    start = time.monotonic()
    build = bazel("build", label)
    log = build.stdout + build.stderr
    stdout = None
    if build.returncode == 0 and case["expect"] == "output":
        files = bazel("cquery", "--output=files", label).stdout.split()
        program = subprocess.run([ROOT / files[0]], capture_output=True, text=True, timeout=60)
        stdout = program.stdout if program.returncode == 0 else f"exit status {program.returncode}"
    wrong = problem(case, build.returncode, log, stdout)
    print(f"{'FAIL' if wrong else 'ok':4} {name} ({time.monotonic() - start:.0f} s) {wrong or ''}", flush=True)
    if wrong or case["expect"] == "refused":
        print(f"::group::{name}: log\n{log}\n::endgroup::", flush=True)
    return wrong


def compare(cases: dict[str, dict], lessons: Path) -> list[str]:
    changed = []
    for name, case in cases.items():
        for file in case.get("from_lesson", []):
            code = (ROOT / "cases" / name / file).read_text().strip()
            if code not in (lessons / f"{case['lesson']}.mdx").read_text():
                changed.append(f"{name}/{file} differs from {case['lesson']}")
    return changed


def main() -> int:
    args = sys.argv[1:]
    if args[:1] == ["--lessons"]:
        failures = compare(load(args[2:]), Path(args[1]))
        print("\n".join(failures) or "ok   the code matches the lessons")
    else:
        failures = [name for name, case in load(args).items() if run(name, case)]
        print(f"\n{len(failures)} failed: {', '.join(failures)}" if failures else "\nall passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
