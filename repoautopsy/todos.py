import re
import sys
from pathlib import Path

import pandas as pd

SKIP = {".venv", "tests", ".git", "__pycache__"}
PATTERN = re.compile(r"#.*\b(TODO|FIXME|HACK|XXX)\b")


def find_py_files(folder):
    root = Path(folder)
    files = []
    for f in root.rglob("*.py"):
        parts = f.relative_to(root).parts
        if any(p in SKIP for p in parts):
            continue
        files.append(f)
    return files


def count_todos(path):
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    count = 0
    for line in text.splitlines():
        if PATTERN.search(line):
            count += 1
    return count


def build_todos(folder):
    root = Path(folder)
    rows = []
    for f in find_py_files(root):
        rows.append({
            "path": f.relative_to(root).as_posix(),
            "todos": count_todos(f),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    table = build_todos(sys.argv[1])
    print(table.sort_values("todos", ascending=False).head(10))
    table.to_csv("todos.csv", index=False)
    print("Saved", len(table), "rows to todos.csv")