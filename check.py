"""Exercise the runnable sample and edge cases."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sample = json.loads((ROOT / "sample.json").read_text(encoding="utf-8"))


def invoke(*args, success=True):
    command = [sys.executable, "app.py", *args]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=30)
    if success:
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)
    assert result.returncode == 2 and result.stderr.startswith("Invalid input:"), result


report = invoke("sample.json")

from app import reconcile

assert report["lot_balance_kg"] == {"HR-17": 0, "HR-21": 0, "SW-03": 0, "HR-30": 700}
assert report["movements"][0]["older_available_lot"] == "HR-17"
assert report["movements"][1]["allocations_kg"] == {"HR-17": 800, "HR-21": 100}
assert [move["unfilled_kg"] for move in report["movements"]] == [0, 0, 25, 50]
assert report["grade_balance"]["Hard red"] == {
    "received_kg": 2150, "used_kg": 1450, "on_hand_kg": 700, "unfilled_kg": 50,
}
early = reconcile({"lots": sample["lots"], "usage": [
    {"id": "early", "on": "2026-11-03", "grade": "Hard red", "kg": 2, "lot": "HR-21"},
]})
assert early["movements"][0]["unfilled_kg"] == 2
assert early["lot_balance_kg"]["HR-21"] == 650
with TemporaryDirectory() as directory:
    path = Path(directory) / "bad.json"
    path.write_text('{"lots": [{"id": "missing grade"}], "usage": []}', encoding="utf-8")
    invoke(str(path), success=False)

print("Sample and edge cases passed.")
