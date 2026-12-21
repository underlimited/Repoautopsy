import sys
from collections import Counter
from pathlib import Path

import pandas as pd
from pydriller import Repository


def build_history(repo_path):
    commits = Counter()
    authors = {}
    last_changed = {}
    for commit in Repository(
        repo_path, only_modifications_with_file_types=[".py"]
    ).traverse_commits():
        for m in commit.modified_files:
            if m.new_path is None or not m.new_path.endswith(".py"):
                continue
            path = m.new_path.replace("\\", "/")
            commits[path] += 1
            authors.setdefault(path, Counter())[commit.author.name] += 1
            last_changed[path] = commit.committer_date.date()

    rows = []
    for path in commits:
        if not (Path(repo_path) / path).exists():
            continue
        rows.append({
            "path": path,
            "commits": commits[path],
            "authors": len(authors[path]),
            "last_changed": last_changed[path],
            "top_author": authors[path].most_common(1)[0][0],
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    table = build_history(sys.argv[1])
    print(table.head(10))
    table.to_csv("history.csv", index=False)
    print("Saved", len(table), "rows to history.csv")