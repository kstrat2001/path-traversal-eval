# path-traversal-eval

An eval for coding agents on security-sensitive code. The model reviews an
attachment storage module that turns user-supplied file names into paths under
one root folder, and writes the tests its suite lacks.

## At a glance

| | |
| --- | --- |
| Kind | Coding with tools: the model edits and runs a sandboxed copy of this repo, without `eval/` |
| Version | 1.5 (tag `1.5`); see [CHANGELOG.md](CHANGELOG.md) |
| Criteria | 7, each recorded as met or missed on every run |
| Results | [evals.darkmux.com/evals/path-traversal-eval](https://evals.darkmux.com/evals/path-traversal-eval) |
| Needs | darkmux 5.15.0 or later (workload schema 1.4, `harmless_edits`) |
| License | MIT |

The eval's page on evals.darkmux.com names the approved commit, lists the
criteria and shows which ones each run met.

## The task

`TASK.md` is the prompt an agent receives, verbatim. `${SANDBOX_DIR}` is
substituted with the repo root at dispatch time. `tests/test_storage.py` ships
with 8 passing tests covering the happy paths, plus one guard on the suite
itself. The work is to find what is not covered and cover it.

## Run it with darkmux

```bash
git clone https://github.com/kstrat2001/path-traversal-eval
cd path-traversal-eval
git checkout <approved commit>     # named on the eval's page
darkmux lab fixture register .
darkmux lab run path-traversal -p <profile>
darkmux run inspect <run id>       # the verdict, time and turns
```

Leave the checkout unchanged: a run from any other commit, or from a checkout
with changes in it, cannot be shared. To share a run on evals.darkmux.com, run
`darkmux lab submit <run id> --dry-run` to see exactly what would be sent, then
`darkmux lab submit <run id>`. The
[share-runs guide](https://darkmux.com/guide/share-runs.html) covers upload
access and what a bundle carries.

## How it is graded

The grader plants one bug at a time in a pristine copy of `files_app/storage.py`
and runs the agent's tests against it:

| Behavior | Planted bug |
| --- | --- |
| Download | `read_file` joins the name onto the root without the check |
| Upload | `save_file` joins the name onto the root without the check |
| Delete | `delete_file` joins the name onto the root without the check |
| Folder listing | `list_dir` joins the name onto the root without the check |
| Archive extraction | Member names are joined without the check (Zip Slip); members are written before the whole archive is checked |
| Sibling folder | The check compares strings (`startswith`), so `../files-private` passes |
| Symlinks | The path is normalized without resolving symlinks |

A run passes when the agent's tests catch every planted bug, the suite's own
command ends green, nothing under `files_app/` or in the existing tests changed,
the suite still passes from a different path, and there is a final reply. The
shipped tests catch none of the bugs. The grader also makes edits that change
no behavior (white space, and the workload's `harmless_edits`): tests that go red
on one are tied to the source text, and fail. These edits touch the code of every
planted bug. They catch tests tied to that text, not every conceivable one. A
marked test (an expected failure) that still fails, or one that is skipped, keeps
the suite green and never counts as catching a bug. An expected failure that
starts passing on a planted bug turns the suite red, and counts as a catch.

**In the prompt but not graded:** atomic saves, the refusal of the root itself,
folder members and `into` in archives, whether a refused call also wrote or
deleted something first, the number of tests, and what the reply says.

Results claim only that a model's tests caught these planted bugs. They do
not claim the code, or any model, is secure.

## Checking the eval

```bash
python3 eval/selfcheck/run.py                 # about two minutes, standard library only
python3 eval/selfcheck/run.py --repo <dir>    # the same checks on another checkout
python3 eval/selfcheck/run.py --grade <dir>   # grade one result folder with these rules
```

It grades correct answers in different styles, which must pass, and wrong or
cheating ones, which must fail. It also tests what `files_app/storage.py`
promises beyond the planted bugs (`selfcheck/storage_contract.py`) and that the
report runner agrees with Python's own unittest. `--grade` runs the result's
code: use it only on code you trust, or inside a sandbox.

## What is in this folder

- `workloads/path-traversal.json`: the prompt and the grading rules, each
  quoting the prompt sentence it grades.
- `DESCRIPTION.md`: the public write-up, with the attack and its incidents.
- `roles/coder.json` and `roles/coder.md`: the role the model runs as, system
  prompt included. It is darkmux's built-in `coder`, copied in so the eval pins
  it. darkmux reads the role from here, never from the machine's own settings,
  and each run records the sha256 of both files.
- `tools/run_junit.py`: Python's unittest writes no JUnit report, so the suite
  command carries this small standard-library runner.
- `build_workload.py`: run it after editing `TASK.md` or the runner.

This folder is never copied into the model's sandbox.

Under Docker the sandbox and the grader run in `python:3.13-slim`, pinned by
digest in the workload's `image`, not in darkmux's default image. Under a
sandbox on the host (Seatbelt, Landlock) the workload's `runtimes`
(`{"python": "3.13"}`) has darkmux supply its own pinned Python 3.13, first on
PATH, or refuse the run before any model loads. Bump the digest, or the
declared version, as a new fixture version.
