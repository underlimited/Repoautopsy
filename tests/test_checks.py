"""Test each check on its own."""
from datetime import date

import pandas as pd

from complexity import build_table, measure_file
from deadcode import build_deadcode
from history import build_history
from ownership import build_ownership
from todos import build_todos, find_todo_lines


def row_for(table, path):
    # the one row of the table that is about this file
    return table.set_index("path").loc[path]


# ---------- complexity ----------

def test_complexity_is_the_average_of_the_functions(project):
    row = row_for(build_table(project), "shop/cart.py")
    assert row["complexity"] == 2  # (3 + 1) / 2


def test_files_in_the_tests_folder_are_skipped(project):
    assert sorted(build_table(project)["path"]) == ["main.py", "shop/cart.py"]


def test_a_file_with_broken_code_does_not_crash(tmp_path):
    broken = tmp_path / "broken.py"
    broken.write_text("def oops(:\n", encoding="utf-8")
    assert measure_file(broken) == ([], 0)


# ---------- history ----------

def test_history_is_kept_when_a_file_is_renamed(project):
    history, people = build_history(str(project))
    row = row_for(history, "shop/cart.py")
    assert row["commits"] == 3  # 1 of them was made when it was basket.py
    assert row["authors"] == 2
    assert row["top_author"] == "Asha"
    assert row["last_changed"] == date(2024, 1, 3)
    assert "shop/basket.py" not in list(history["path"])


def test_each_author_gets_the_right_share(project):
    history, people = build_history(str(project))
    cart = people[people["path"] == "shop/cart.py"]
    assert list(cart["author"]) == ["Asha", "Ravi"]
    assert list(cart["share"]) == [66.7, 33.3]  # 2 of 3 commits, and 1 of 3


# ---------- ownership ----------

def test_one_owner_needs_over_80_percent_and_5_commits():
    people = pd.DataFrame(
        [
            ["owned.py", "Asha", 9, 90.0],
            ["owned.py", "Ravi", 1, 10.0],
            ["exactly_80.py", "Asha", 8, 80.0],
            ["exactly_80.py", "Ravi", 2, 20.0],
            ["too_new.py", "Asha", 4, 100.0],
            ["just_enough.py", "Asha", 5, 100.0],
        ],
        columns=["path", "author", "commits", "share"],
    )
    table = build_ownership(people)
    flagged = table[table["one_owner"]]
    assert list(flagged["path"]) == ["owned.py", "just_enough.py"]


# ---------- TODO comments ----------

def test_only_real_todo_comments_are_found(tmp_path):
    file = tmp_path / "notes.py"
    file.write_text(
        "# TODO: fix this\n"
        "todo = 'TODO is not in a comment here'\n"
        "x = 1  # FIXME\n",
        encoding="utf-8",
    )
    assert find_todo_lines(file) == [1, 3]


def test_todo_age_comes_from_git(project):
    row = row_for(build_todos(project), "shop/cart.py")
    days = (date.today() - date(2024, 1, 3)).days
    assert row["todos"] == 1
    assert abs(row["oldest_todo_days"] - days) <= 1  # the hour can move it by 1


# ---------- dead code ----------

def test_only_the_unused_function_is_dead(project):
    row = row_for(build_deadcode(project), "shop/cart.py")
    assert row["dead_items"] == 1
    assert row["dead_names"] == "old_discount (line 9)"
