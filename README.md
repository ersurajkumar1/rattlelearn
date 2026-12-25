# RattleLearn checks

Test cases for the code in the lessons on [RattleLearn](https://rattlelearn.com), a free tutorial for the
[Rattle](https://github.com/anthropics/rattle) programming language. Each case is built with a real Rattle compiler.

**Status: in progress.** Tested so far: the setup commands, most of Part 0, Part 1 (language basics), Part 4 (the Rust dialect),
Part 5 (AnTT), Part 6 (contracts), Part 7 (proofs), and the five projects of the course. The other lessons come next.

RattleLearn is an independent community project. It isn't affiliated with or endorsed by Anthropic.

## How it works

Each folder in `cases/` is a small crate with a `case.json` that says what should happen:

| `expect` | It passes when |
|---|---|
| `proved` | The crate builds, with its proofs checked |
| `refused` | The build fails, and the log has each text in `message` |
| `output` | The program builds, runs and prints exactly `stdout` |

A broken example has to fail for the right reason, so a missing file doesn't count as "refused".

Each folder in `projects/` is a whole project, put together from the code in its lessons. Its `checks.json` lists the
builds: the project itself, answers to tasks, and planted bugs that Rattle has to refuse. `projects.py` runs them.
The text in `message` shows where a planted bug was caught: an open goal, or the line of the proof that no longer fits.

The other folders in `projects/` test lessons and commands:

| Folder | What it tests |
|---|---|
| `part-0-first-steps`, `part-1-basics`, `part-2-ownership`, `part-3-traits`, `part-4-rust-dialect` | Our own code in these parts: the broken and the fixed version of each common mistake, the answers to the tasks, and the results we predict |
| `setup-commands`, `antt-tools` | The commands in the setup lessons, run in Rattle's own folder |
| `part-5-antt`, `part-6-contracts`, `part-7-proofs` | The same for AnTT, contracts and proofs. Part 5 is checked with the `antt` command itself |
| `repository-code`, `repository-examples`, `repository-proofs`, `repository-types` | The code that the lessons quote from Rattle's repository, and planted bugs in it |

Changes are tried on the branch `try` first.

GitHub Actions runs the checks on each push. The compiler comes from
[setup-rattle](https://github.com/CS21B043/setup-rattle), an unofficial build of upstream commit `3237c1496`. The action
checks its SHA-256 against the one that several people reported from their own builds
([anthropics/rattle#13](https://github.com/anthropics/rattle/issues/13)).

A passing case says that this code builds with this compiler. It doesn't say that the contract is the right one.

## Found a mistake?

Open an issue here, or use the [contact page](https://rattlelearn.com/contact).

## License

Apache License 2.0. Some cases are adapted from Rattle; see [NOTICE](NOTICE).
