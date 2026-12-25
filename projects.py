"""Builds the projects of the course, then plants bugs in them and compares each result with checks.json.

python3 projects.py                             every project (needs Bazel and RATTLE_WORKSPACE)
python3 projects.py small-bank                  only this project
python3 projects.py small-bank bank task-count  only these checks of it
python3 projects.py --lessons FOLDER            checks that the code here still matches the lessons
"""

import json
import os
import re
import subprocess
import sys
import textwrap
import time
from pathlib import Path

from run import problem

ROOT = Path(__file__).parent / "projects"


def apply(files: dict[str, str], changes: list[list[str | None]]) -> dict[str, str]:
    """Each change is a file, the old text (None adds to the end) and the new text."""
    result = dict(files)
    for file, old, new in changes:
        if old is None:
            result[file] = result.get(file, "") + new
        else:
            assert old in result[file], f"{file} doesn't have {old!r}"
            result[file] = result[file].replace(old, new, 1)
    return result


def shell(command: list[str] | str, folder: Path, timeout: int) -> subprocess.CompletedProcess[str]:
    program = "/bin/bash" if isinstance(command, str) else None
    return subprocess.run(
        command, shell=bool(program), executable=program, cwd=folder, capture_output=True, text=True, errors="replace", timeout=timeout
    )


def annotate(kind: str, title: str, text: str) -> None:
    """Shows the text on the public page of the run. GitHub cuts long ones, so this keeps the start."""
    escaped = text[:3800].replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::{kind} title={title}::{escaped}", flush=True)


def report(kind: str, title: str, lines: list[str]) -> None:
    """Splits the lines over several annotations, since each one is cut at 4096 characters."""
    part = ""
    for line in lines:
        if len(part) + len(line) > 3000:
            annotate(kind, title, part)
            part = ""
        part += f"{line[:700]}\n"
    if part:
        annotate(kind, title, part)


def clean(log: str) -> str:
    noise = re.compile(r"^(INFO|Loading|Analyzing|Computing|DEBUG|\[|\s*$|Use --|Target |FAILED: |found \d|Starting|  bazel-bin/|ERROR: |info: |  Downloaded|   Compiling|Extracting|\d{4}/|\s+currently)")
    log = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", log)
    return "\n".join(line for line in log.splitlines() if not noise.match(line))


def own_files(project: Path) -> dict[str, str]:
    found = [p for p in project.rglob("*") if p.suffix in {".rt", ".rs", ".antt", ".bazel"} and "bazel-" not in str(p)]
    return {str(p.relative_to(project)): p.read_text() for p in found if p.is_file()}


def run(name: str, only: list[str]) -> list[str]:
    """A check with "in_rattle" works in Rattle's own folder, and one with a "command" runs that in place of a build."""
    project, rattle = ROOT / name, Path(os.environ["RATTLE_WORKSPACE"])
    spec = json.loads((project / "checks.json").read_text())
    own = own_files(project)
    failed, summary, seen, shown = [], [], [], []
    for check in [c for c in spec["checks"] if not only or c["name"] in only]:
        start = time.monotonic()
        folder = rattle if check.get("in_rattle") else project
        files = {file: (rattle / file).read_text() for file, *_ in check["changes"]} if check.get("in_rattle") else own
        try:
            for file, text in apply(files, check["changes"]).items():
                if files.get(file) != text:
                    (folder / file).parent.mkdir(exist_ok=True)
                    (folder / file).write_text(text)
            override = [] if check.get("in_rattle") else [f"--override_module=rattle={rattle}"]
            build = shell(check.get("command") or ["bazel", "build", *override, *check["target"].split()], folder, 5400)
            stdout = None
            if build.returncode == 0 and check["expect"] == "output":
                stdout = shell(check["run"], folder, 120).stdout if "run" in check else build.stdout
        finally:
            for file, text in files.items():
                (folder / file).write_text(text)
            for file in {change[0] for change in check["changes"]} - files.keys():
                (folder / file).unlink()
        log = clean(build.stdout + build.stderr)
        wrong = problem(check, build.returncode, build.stdout + build.stderr, stdout)
        line = f"{'FAIL' if wrong else 'ok':4} {check['name']} ({time.monotonic() - start:.0f} s) {wrong or ''}"
        print(line, flush=True)
        summary.append(line)
        if wrong or check["expect"] == "refused":
            print(f"::group::{name}/{check['name']}: log\n{log}\n::endgroup::", flush=True)
        if check.get("show"):
            shown.append(f"== {check['name']}\n{log[:2500]}")
        if wrong:
            failed.append(f"{name}/{check['name']}")
            if log not in seen:
                annotate("error", f"{name}/{check['name']}", f"{wrong}\n{log}")
            seen.append(log)
        elif check["expect"] == "refused":
            reasons = re.findall(r"^error: .*$|^    goal [^,\n]+", log, re.M)
            summary.append("     " + " | ".join(reason.strip()[:110] for reason in dict.fromkeys(reasons)))
    report("warning", name, [f"FAILED: {', '.join(failed) or 'none'}", *summary])
    report("notice", f"{name} output", "\n".join(shown).splitlines())
    return failed


def blocks(lesson: str) -> list[tuple[str, str]]:
    """The code blocks that name a file, as pairs of the file and the code."""
    found = re.findall(r'^```\w+ title="([^"]+)"[^\n]*\n(.*?)^```', lesson, re.M | re.S)
    return [(file, textwrap.dedent(code).strip()) for file, code in found]


def compare(name: str, lessons: Path) -> list[str]:
    """Each line of a lesson's block has to be in the file, in the same order. Imports may be merged."""
    folder, missing = ROOT / name, []
    for lesson in json.loads((folder / "checks.json").read_text())["lessons"]:
        for file, code in blocks((lessons / f"{lesson}.mdx").read_text()):
            if not (folder / file).exists():
                continue
            text = "\n".join(line.strip() for line in (folder / file).read_text().splitlines())
            for part in re.split(r"\n\s*\n", code):
                lines = "\n".join(line.strip() for line in part.splitlines())
                if lines.removesuffix("\n}") not in text and not re.match(r"(//!.*\n)?(from|use) ", lines):
                    missing.append(f"{name}/{file} differs from {lesson}: {lines[:70]!r}")
    return missing


def main() -> int:
    args = sys.argv[1:]
    if args[:1] == ["--lessons"]:
        failed = [line for folder in sorted(ROOT.iterdir()) if folder.is_dir() for line in compare(folder.name, Path(args[1]))]
        print("\n".join(failed) or "ok   the projects match the lessons")
    else:
        names = args[:1] or sorted(f.name for f in ROOT.iterdir() if f.is_dir())
        failed = [line for name in names for line in run(name, args[1:])]
        print(f"\n{len(failed)} failed: {', '.join(failed)}" if failed else "\nall passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
