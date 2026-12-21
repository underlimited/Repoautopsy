from pathlib import Path
import pandas as pd
from radon.complexity import cc_visit
from radon.raw import analyze

SKIP = {".venv", "tests", ".git", "__pycache__"}


def find_py_files(folder):
    root = Path(folder)
    files = []
    for f in root.rglob("*.py"):
        parts = f.relative_to(root).parts
        if any(p in SKIP for p in parts):
            continue
        files.append(f)
    return files


def measure_file(path):
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    try:
        scores = [block.complexity for block in cc_visit(text)]
        loc = analyze(text).loc
    except SyntaxError:
        return [], 0
    return scores, loc


def build_table(folder):
    root = Path(folder)
    rows = []
    for f in find_py_files(root):
        scores, loc = measure_file(f)
        if scores:
            average = sum(scores) / len(scores)
        else:
            average = 0
        rows.append({
            "path": f.relative_to(root).as_posix(),
            "complexity": round(average, 2),
            "loc": loc,
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import sys
    table = build_table(sys.argv[1])
    print(table.head(10))
    table.to_csv("complexity.csv", index=False)
    print("Saved", len(table), "rows to complexity.csv")