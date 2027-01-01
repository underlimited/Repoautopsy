import pandas as pd

LIMIT = 80  # flag a file if one person made more than this % of its commits
MIN_COMMITS = 5  # skip files with too few commits to judge


def build_ownership(people):
    # authors are listed biggest first, so keep the first row of each file
    top = people.drop_duplicates("path").copy()
    total = people.groupby("path")["commits"].sum()
    top["total"] = top["path"].map(total)
    top["one_owner"] = (top["share"] > LIMIT) & (top["total"] >= MIN_COMMITS)
    top = top.rename(columns={"share": "top_share"})
    return top[["path", "author", "total", "top_share", "one_owner"]]


if __name__ == "__main__":
    table = build_ownership(pd.read_csv("authors.csv"))
    flagged = table[table["one_owner"]]
    print(flagged.sort_values("top_share", ascending=False).to_string(index=False))
    print(len(flagged), "of", len(table), "files have one main owner")
    # report.py already has the author and the commit count
    table = table[["path", "top_share", "one_owner"]]
    table.to_csv("ownership.csv", index=False)
    print("Saved", len(table), "rows to ownership.csv")
