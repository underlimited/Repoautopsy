import pandas as pd


def merge_tables():
    complexity = pd.read_csv("complexity.csv")
    history = pd.read_csv("history.csv")
    todos = pd.read_csv("todos.csv")
    deadcode = pd.read_csv("deadcode.csv")
    ownership = pd.read_csv("ownership.csv")

    # keep every file from complexity.csv, and add the other columns
    table = complexity.merge(history, on="path", how="left")
    table = table.merge(todos, on="path", how="left")
    table = table.merge(deadcode, on="path", how="left")
    table = table.merge(ownership, on="path", how="left")

    # files with no history get 0 commits, and no TODOs get 0
    table["commits"] = table["commits"].fillna(0).astype(int)
    table["authors"] = table["authors"].fillna(0).astype(int)
    table["todos"] = table["todos"].fillna(0).astype(int)
    table["dead_items"] = table["dead_items"].fillna(0).astype(int)
    table["dead_names"] = table["dead_names"].fillna("")
    # a file with no history has no owner
    table["one_owner"] = table["one_owner"].eq(True)
    table["oldest_todo_days"] = table["oldest_todo_days"].astype("Int64")

    # risk score = how complex a file is x how often it changes
    table["risk"] = (table["complexity"] * table["commits"]).round(1)
    return table


if __name__ == "__main__":
    table = merge_tables()
    print(table.head(10))
    table.to_csv("combined.csv", index=False)
    print("Saved", len(table), "rows to combined.csv")
    print("Files with no history:", int((table["commits"] == 0).sum()))
