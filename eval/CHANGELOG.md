# Changelog

## 1.5 (2026-12)

**What was wrong in 1.4**

- `files_app/storage.py` had defects nobody planted. `save_file` staged its data
  in `<name>.partial`: a name for the root itself wrote beside the root, a link
  planted at that path was written through, a user's own `<name>.partial` was
  destroyed, two saves of one name collided, a failed save left the file behind,
  and a 250-character name failed. `extract_archive` skipped folder members
  without checking them, and never checked `into` when no file was written.
- The suite had to end green, and the prompt did not say so. A model that wrote
  a correct test for one of those defects ended red and failed.
- The report runner was fed through standard input, so a correct test that starts
  a process with `multiprocessing` failed under the grader only.
- The project README, which the model can read, described the grading.
- Two criteria said "writes nothing" and "deletes nothing", which no planted bug tests.

**Who it affected**

- Wrongly failed: answers with correct tests for the unplanted defects, and
  answers that start processes. Three local runs of one model failed for the
  first reason. No published result is known to be wrong.
- Wrongly passed: none known. Tests that only compare the source text could pass
  if they ignored white space; no run did.

**What changed**

- `storage.py` keeps its promises, and says what it does with `into`, folder
  members, damaged members and links. The 8 planted bugs are the same.
- The prompt states the rule for `into`, folder members and the root itself, and
  that the full suite must be left passing, with real bugs marked as expected
  failures and reported.
- Eight harmless edits to `storage.py`, one or more at the code of every planted
  bug, must leave the tests green. They catch tests tied to the source text, not
  every conceivable one. This needs darkmux 5.15.0 or later.
- A new test file no longer has to contain the words `unittest` and `TestCase`,
  which failed correct tests that take their base class from a helper file. Only
  tests that Python's unittest runs count, as before.
- The runner runs from a file. The two criteria claim only what is tested.
- The README is a plain project README; everything about the eval is in `eval/`.
- `eval/selfcheck/run.py` checks the eval itself.

**Results of earlier versions** cannot be regraded on 1.5, in either direction.
The prompt and the code under test both changed: an expected-failure marker that
was right on 1.4 turns the suite red on 1.5, and a test of the old defects that
failed on 1.4 now passes. Results from 1.4 stand as results of 1.4; 1.5 needs new runs.
