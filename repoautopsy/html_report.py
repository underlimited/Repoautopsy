"""Put the results of every check into one HTML page.

collect() gathers the results, and docx_report.py uses it too.

cli.py runs this at the end. To rebuild only the page from the saved CSV files:
    python repoautopsy/html_report.py ../flask
"""
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from jinja2 import Environment, FileSystemLoader

from chart import hotspot_chart, top_files_chart
from ownership import LIMIT, MIN_COMMITS
from todos import find_todo_lines, line_times

TEAM = "Group 4: Akhilesh, Ajinkya, Amey and Aman"
TEMPLATES = Path(__file__).parent / "templates"


def last_commit(folder):
    result = subprocess.run(
        ["git", "log", "-1", "--format=%h, %cs"],
        cwd=folder, capture_output=True, encoding="utf-8", errors="ignore",
    )
    return result.stdout.strip()


def nice_age(days):
    if days >= 365:
        return f"{days / 365.25:.1f} years"
    return f"{days} days"


def todo_notes(folder, table):
    # todos.csv only has counts, so read the words of each note here
    notes = []
    for path in table.loc[table["todos"] > 0, "path"]:
        file = Path(folder) / path
        lines = file.read_text(encoding="utf-8", errors="ignore").split("\n")
        times = line_times(folder, path)
        for number in find_todo_lines(file):
            days = None
            if times:
                changed = pd.Timestamp(times[number - 1], unit="s")
                days = (pd.Timestamp.now("UTC").tz_localize(None) - changed).days
            notes.append({
                "path": path,
                "line": number,
                "text": lines[number - 1].strip(),
                "days": days,
                "age": nice_age(days) if days is not None else "not saved in git yet",
            })
    return sorted(notes, key=lambda note: note["days"] or 0, reverse=True)


def chart_html(fig, first=False):
    # the page has its own headings, so drop the chart titles
    fig.update_layout(title=None, margin=dict(t=20, l=10, r=10))
    # the first chart carries the plotly code, so the page works with no internet
    return fig.to_html(
        full_html=False,
        include_plotlyjs=first,
        default_height="560px",
        config={"displayModeBar": False, "responsive": True},
    )


def collect(folder, only=""):
    # everything a report needs, in one dictionary
    table = pd.read_csv("combined.csv")
    people = pd.read_csv("authors.csv")
    ownership = pd.read_csv("ownership.csv")

    table = table[table["path"].str.startswith(only)]
    people = people[people["path"].str.startswith(only)]
    ownership = ownership[ownership["path"].str.startswith(only)]
    if table.empty:
        raise SystemExit(f"No files found under {only}")

    table = table.sort_values("risk", ascending=False)
    table["dead_names"] = table["dead_names"].fillna("")
    # files that git does not know yet have no author or date
    table["top_author"] = table["top_author"].fillna("nobody yet")
    table["last_changed"] = table["last_changed"].fillna("not saved in git yet")

    one_owner = ownership[ownership["one_owner"]]
    # authors.csv lists the biggest author of each file first
    biggest = people.drop_duplicates("path")[["path", "author"]]
    one_owner = one_owner.merge(biggest, on="path")
    one_owner = one_owner.sort_values("top_share", ascending=False)

    return dict(
        table=table,
        team=TEAM,
        project=Path(folder).resolve().name,
        only=only,
        today=date.today().isoformat(),
        commit=last_commit(folder),
        files=table.to_dict("records"),
        complex_files=table.nlargest(10, "complexity").to_dict("records"),
        busy_files=table.nlargest(10, "commits").to_dict("records"),
        dead_files=table[table["dead_items"] > 0].to_dict("records"),
        dead_total=int(table["dead_items"].sum()),
        author_total=people["author"].nunique(),
        owned_files=one_owner.to_dict("records"),
        owned_checked=len(ownership),
        limit=LIMIT,
        min_commits=MIN_COMMITS,
        notes=todo_notes(folder, table),
    )


def build_report(folder, only=""):
    results = collect(folder, only)
    table = results["table"]
    page = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
    return page.get_template("report.html").render(
        **results,
        top_files=chart_html(top_files_chart(table), first=True),
        hotspots=chart_html(hotspot_chart(table)),
    )


def save_report(folder, only="", output="report.html"):
    Path(output).write_text(build_report(folder, only), encoding="utf-8")
    print("Saved", output)


if __name__ == "__main__":
    save_report(*sys.argv[1:])
