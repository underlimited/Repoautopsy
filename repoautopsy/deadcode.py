import sys
from pathlib import Path

import pandas as pd
import vulture

SKIP_REPORT = {"tests"}
SKIP_ALL = {".venv", ".git", "__pycache__"}
KINDS = {"function", "method", "class"}


def find_py_files(folder, skip):
    root = Path(folder)
    files = []
    for f in root.rglob("*.py"):
        parts = f.relative_to(root).parts
        if any(p in skip for p in parts):
            continue
        files.append(f)
    return files


def build_deadcode(folder):
    root = Path(folder).resolve()
    # read all files (tests too), so code used only by tests is not called dead
    v = vulture.Vulture()
    v.scavenge([str(f) for f in find_py_files(root, SKIP_ALL)])

    names = {}  # path -> the unused things found in that file
    for item in v.get_unused_code():
        if item.typ not in KINDS:
            continue
        path = Path(item.filename).resolve().relative_to(root).as_posix()
        names.setdefault(path, []).append(f"{item.name} (line {item.first_lineno})")

    # one row for every file we report on, same as complexity.csv
    rows = []
    for f in find_py_files(root, SKIP_ALL | SKIP_REPORT):
        path = f.relative_to(root).as_posix()
        found = names.get(path, [])
        rows.append({
            "path": path,
            "dead_items": len(found),
            "dead_names": ", ".join(found),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    table = build_deadcode(sys.argv[1])
    print(table.sort_values("dead_items", ascending=False).head(10))
    table.to_csv("deadcode.csv", index=False)
    print("Saved", len(table), "rows to deadcode.csv")
