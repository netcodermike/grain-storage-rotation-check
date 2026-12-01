"""Reconcile dated grain movements against available lots."""

import argparse
from datetime import date
import json
from pathlib import Path
import sys


def text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be nonempty text")
    return value.strip()


def day(value):
    if not isinstance(value, str):
        raise ValueError("Dates must use YYYY-MM-DD")
    result = date.fromisoformat(value)
    if value != result.isoformat():
        raise ValueError("Dates must use YYYY-MM-DD")
    return result


def mass(value):
    if type(value) is not int or value <= 0:
        raise ValueError("Quantity must be a positive whole number of kilograms")
    return value


def records(data, name):
    rows = data[name]
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"{name} must be a list of objects")
    ids = [text(row["id"], name + " ID") for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{name} has duplicate IDs")
    return zip(ids, rows)


def reconcile(data):
    lots = {}
    for name, row in records(data, "lots"):
        lots[name] = {"grade": text(row["grade"], "grade"), "received": day(row["received"]),
                      "kg": mass(row["kg"])}
    moves = []
    for name, row in records(data, "usage"):
        grade = text(row["grade"], "grade")
        lot_id = text(row["lot"], "lot ID") if "lot" in row else None
        if lot_id is not None and (lot_id not in lots or lots[lot_id]["grade"] != grade):
            raise ValueError(f"{name} names an unknown lot or a lot of a different grade")
        moves.append((day(row["on"]), name, grade, mass(row["kg"]), lot_id))
    moves.sort(key=lambda move: move[0])

    oldest_first = sorted(lots, key=lambda name: (lots[name]["received"], name))
    remaining = {name: lot["kg"] for name, lot in lots.items()}
    totals = {grade: {"received_kg": 0, "used_kg": 0, "unfilled_kg": 0, "on_hand_kg": 0}
              for grade in sorted({lot["grade"] for lot in lots.values()} | {move[2] for move in moves})}
    for lot in lots.values():
        totals[lot["grade"]]["received_kg"] += lot["kg"]

    activity = []
    for when, name, grade, requested, recorded in moves:
        available = [lot_id for lot_id in oldest_first if
                     lots[lot_id]["grade"] == grade and lots[lot_id]["received"] <= when and remaining[lot_id]]
        sources = [recorded] if recorded in available else []
        if recorded is None:
            sources = available
        unfilled = requested
        allocations = {}
        for lot_id in sources:
            supplied = min(unfilled, remaining[lot_id])
            remaining[lot_id] -= supplied
            allocations[lot_id] = supplied
            unfilled -= supplied
            if not unfilled:
                break
        report = {"id": name, "date": when.isoformat(), "grade": grade, "allocations_kg": allocations,
                  "unfilled_kg": unfilled}
        if recorded in allocations and recorded != available[0]:
            report["older_available_lot"] = available[0]
        activity.append(report)
        totals[grade]["used_kg"] += requested - unfilled
        totals[grade]["unfilled_kg"] += unfilled

    for grade in totals.values():
        grade["on_hand_kg"] = grade["received_kg"] - grade["used_kg"]
    return {"grade_balance": totals, "movements": activity, "lot_balance_kg": remaining}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        report = reconcile(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"Invalid input: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
