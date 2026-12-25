# RattleLearn checks

Test cases for the code in the lessons on [RattleLearn](https://rattlelearn.com), a free tutorial for the
[Rattle](https://github.com/anthropics/rattle) programming language. Each case is built with a real Rattle compiler.

**Status: in progress.** It has six small cases, and the five projects of the course. Most lessons aren't tested yet.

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
