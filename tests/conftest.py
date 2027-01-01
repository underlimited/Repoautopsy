"""Build a tiny project with a known history, so we know every right answer.

pytest runs this file by itself. A test that has "project" in its brackets
gets the folder of this tiny project.
"""
import os
import subprocess

import pytest

# total() has complexity 3: 1 to start, +1 for the "for", +1 for the "if"
# old_discount() has complexity 1, and nobody uses it
CART = """\
def total(prices):
    answer = 0
    for price in prices:
        if price > 0:
            answer += price
    return answer


def old_discount(price):
    return price / 2
"""

MAIN = """\
from shop.cart import total

print(total([10, 20]))
"""


def git(folder, *words, author="Asha", day="2024-01-01"):
    names = {
        "GIT_AUTHOR_NAME": author,
        "GIT_AUTHOR_EMAIL": "student@example.com",
        "GIT_AUTHOR_DATE": day + "T12:00:00+0000",
        "GIT_COMMITTER_NAME": author,
        "GIT_COMMITTER_EMAIL": "student@example.com",
        "GIT_COMMITTER_DATE": day + "T12:00:00+0000",
    }
    subprocess.run(
        ["git", "-c", "commit.gpgsign=false", *words],
        cwd=folder, env={**os.environ, **names}, check=True, capture_output=True,
    )


def save_all(folder, message, author, day):
    git(folder, "add", ".")
    git(folder, "commit", "-m", message, author=author, day=day)


@pytest.fixture(scope="session")
def project(tmp_path_factory):
    folder = tmp_path_factory.mktemp("tiny_project")
    shop = folder / "shop"
    shop.mkdir()
    (folder / "tests").mkdir()
    git(folder, "init")

    # commit 1: Asha starts the project, and the cart is called basket.py
    (shop / "basket.py").write_text(CART, encoding="utf-8")
    (folder / "main.py").write_text(MAIN, encoding="utf-8")
    (folder / "tests" / "test_cart.py").write_text("# TODO: later\n", encoding="utf-8")
    save_all(folder, "Start", "Asha", "2024-01-01")

    # commit 2: Asha renames basket.py to cart.py
    (shop / "basket.py").rename(shop / "cart.py")
    save_all(folder, "Rename basket to cart", "Asha", "2024-01-02")

    # commit 3: Ravi adds a TODO
    with open(shop / "cart.py", "a", encoding="utf-8") as file:
        file.write("\n\n# TODO: add tax\n")
    save_all(folder, "Add a note", "Ravi", "2024-01-03")
    return folder
