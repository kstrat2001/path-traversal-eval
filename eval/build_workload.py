"""Rebuild workloads/path-traversal.json from TASK.md (the prompt) and tools/run_junit.py (the suite command).

The grader runs the suite command inside a copy of the result, where this
folder does not exist, so the runner travels inside the command itself. It is
written next to the report and run as a file, so a test may start processes.
Edit either source, then run: python3 eval/build_workload.py
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
script = (HERE / "tools" / "run_junit.py").read_text()
assert "DARKMUX_GRADE" not in script
command = (
    'runner="$(dirname ${REPORT})/run_junit.py"\n'
    "cat > \"$runner\" <<'DARKMUX_GRADE'\n" + script + "DARKMUX_GRADE\n"
    'python3 "$runner" ${REPORT}\n'
)

path = HERE / "workloads" / "path-traversal.json"
doc = json.loads(path.read_text())
doc["workload"]["prompt"] = (HERE.parent / "TASK.md").read_text().rstrip("\n")
doc["workload"]["verify"]["grade"]["suite"]["command"] = command
path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
print(f"updated {path.name}: suite command is {len(command)} bytes")
