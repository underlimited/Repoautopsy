import re
import subprocess
import sys
import time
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


def find_todo_lines(path):
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    numbers = []
    for number, line in enumerate(text.split("\n"), start=1):
        if PATTERN.search(line):
            numbers.append(number)
    return numbers


def line_times(folder, path):
    # ask git when each line of the file was last changed
    result = subprocess.run(
        ["git", "blame", "-w", "--line-porcelain", "--", path],
        cwd=folder, capture_output=True, encoding="utf-8", errors="ignore",
    )
    times = []
    for line in result.stdout.split("\n"):
        if line.startswith("author-time "):
            times.append(int(line.split()[1]))
    return times


def oldest_age(folder, path, numbers):
    if not numbers:
        return None
    times = line_times(folder, path)
    if not times:
        return None  # git does not know this file yet
    oldest = min(times[number - 1] for number in numbers)
    return int((time.time() - oldest) // 86400)


def build_todos(folder):
    root = Path(folder)
    rows = []
    for f in find_py_files(root):
        path = f.relative_to(root).as_posix()
        numbers = find_todo_lines(f)
        rows.append({
            "path": path,
            "todos": len(numbers),
            "oldest_todo_days": oldest_age(root, path, numbers),
        })
    table = pd.DataFrame(rows)
    # Int64 keeps whole numbers even when some rows are blank
    table["oldest_todo_days"] = table["oldest_todo_days"].astype("Int64")
    return table


if __name__ == "__main__":
    table = build_todos(sys.argv[1])
    print(table.sort_values("todos", ascending=False).head(10))
    table.to_csv("todos.csv", index=False)
    print("Saved", len(table), "rows to todos.csv")