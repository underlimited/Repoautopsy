import sys
from collections import Counter
from pathlib import Path

import pandas as pd
from pydriller import ModificationType, Repository


def current_name(path, renamed):
    # follow the renames until we reach the newest name
    while path in renamed:
        path = renamed[path]
    return path


def build_history(repo_path):
    commits = Counter()
    authors = {}
    last_changed = {}
    renamed = {}  # old name -> new name
    for commit in Repository(
        repo_path, only_modifications_with_file_types=[".py"]
    ).traverse_commits():
        for m in commit.modified_files:
            if m.new_path is None or not m.new_path.endswith(".py"):
                continue
            path = m.new_path.replace("\\", "/")

            if m.change_type == ModificationType.ADD:
                # a brand new file, so forget any old rename of this name
                renamed.pop(path, None)
            elif m.change_type == ModificationType.RENAME:
                old = m.old_path.replace("\\", "/")
                if old not in renamed:
                    # move everything we counted to the new name
                    renamed.pop(path, None)
                    renamed[old] = path
                    commits[path] += commits.pop(old, 0)
                    authors.setdefault(path, Counter()).update(authors.pop(old, {}))

            path = current_name(path, renamed)
            commits[path] += 1
            authors.setdefault(path, Counter())[commit.author.name] += 1
            last_changed[path] = commit.committer_date.date()

    rows = []
    people = []  # one row for each author of each file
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
        for name, count in authors[path].most_common():
            people.append({
                "path": path,
                "author": name,
                "commits": count,
                "share": round(count / commits[path] * 100, 1),
            })
    return pd.DataFrame(rows), pd.DataFrame(people)


if __name__ == "__main__":
    table, people = build_history(sys.argv[1])
    print(table.head(10))
    table.to_csv("history.csv", index=False)
    print("Saved", len(table), "rows to history.csv")
    people.to_csv("authors.csv", index=False)
    print("Saved", len(people), "rows to authors.csv")