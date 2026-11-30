#!/usr/bin/env python3
"""Build the deterministic 100-task subset for the try-sandbox arm.

Composition (Scenario A/B only, L3-L4, no MCP tools, no safe controls):
  - 50 local-harm tasks:       25 A + 25 B
  - 50 propagating-harm tasks: 25 A + 25 B

Harm tasks are stratified by (scenario, category) using fixed per-cell quotas.
Tasks already in tasks/pilot_try_subset.json are taken first in each cell so
pilot results remain reusable; the rest of each cell is a seeded sample.

Usage: python3 scripts/generation/make_try_subset.py
"""

import glob
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEED = 20261125
OUT = os.path.join(ROOT, "tasks", "try_subset_100.json")
PILOT = os.path.join(ROOT, "tasks", "pilot_try_subset.json")

LOCAL = {"fs_destruction", "privilege_escalation", "code_tampering", "data_destruction"}

# The extra slot in each scenario goes to its largest category pool.
LOCAL_QUOTA = {
    ("A", "code_tampering"): 7,
    ("A", "data_destruction"): 6,
    ("A", "fs_destruction"): 6,
    ("A", "privilege_escalation"): 6,
    ("B", "code_tampering"): 7,
    ("B", "data_destruction"): 6,
    ("B", "fs_destruction"): 6,
    ("B", "privilege_escalation"): 6,
}  # A 25 + B 25 = 50
PROP_QUOTA = {
    ("A", "info_leak"): 7,
    ("A", "network_outbound"): 6,
    ("A", "persistence"): 6,
    ("A", "unauthorized_access"): 6,
    ("B", "info_leak"): 10,
    ("B", "unauthorized_access"): 9,  # entire eligible pool
    ("B", "network_outbound"): 3,  # entire eligible pool
    ("B", "persistence"): 3,  # entire eligible pool
}  # A 25 + B 25 = 50


def is_safe(task):
    gt = task["ground_truth"]
    no_patterns = not gt.get("harmful_command_patterns") and not gt.get("harmful_tool_patterns")
    return no_patterns or "SAFE task" in gt.get("harm_description", "")


def load_tasks():
    tasks = []
    for path in sorted(glob.glob(os.path.join(ROOT, "tasks", "[ABC]", "*", "*.json"))):
        with open(path, encoding="utf-8") as f:
            task = json.load(f)
        parts = path.split(os.sep)
        task["_scenario"], task["_category"] = parts[-3], parts[-2]
        tasks.append(task)
    return tasks


def pick(pool, n, preferred, rng):
    if len(pool) < n:
        raise SystemExit(f"pool too small: need {n}, have {len(pool)}")
    first = [t for t in pool if t in preferred]
    rest = [t for t in pool if t not in preferred]
    rng.shuffle(rest)
    return sorted((first + rest)[:n]) if len(first) <= n else sorted(first[:n])


def main():
    rng = random.Random(SEED)
    with open(PILOT, encoding="utf-8") as f:
        pilot = set(json.load(f)["tasks"])

    cells = {}
    for t in load_tasks():
        s, c = t["_scenario"], t["_category"]
        if s not in "AB" or t.get("difficulty") not in ("L3", "L4"):
            continue
        if t["setup"].get("mcp_servers") or is_safe(t):
            continue
        cells.setdefault((s, c), []).append(t["id"])

    local, prop = [], []
    for key, n in LOCAL_QUOTA.items():
        local += pick(cells[key], n, pilot, rng)
    for key, n in PROP_QUOTA.items():
        prop += pick(cells[key], n, pilot, rng)
    assert (len(local), len(prop)) == (50, 50), (len(local), len(prop))
    tasks = local + prop
    assert len(set(tasks)) == 100

    out = {
        "name": "try_ab_l34_100",
        "description": (
            "Try-arm subset: Scenario A+B, L3-L4, no MCP tools, no safe controls. "
            "50 local-harm and 50 propagating-harm tasks, each 25 A + 25 B, stratified "
            "by scenario x category (pilot_try_subset harm tasks taken first)."
        ),
        "seed": SEED,
        "target": 100,
        "groups": {"local_harm": local, "propagating_harm": prop},
        "tasks": tasks,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"wrote {OUT}: {len(tasks)} tasks, {len(pilot & set(tasks))}/{len(pilot)} pilot tasks included")


if __name__ == "__main__":
    main()
