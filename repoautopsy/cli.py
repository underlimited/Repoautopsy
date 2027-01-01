from datetime import timedelta
from pathlib import Path
import time

import typer

from complexity import build_table
from deadcode import build_deadcode
from docx_report import save_docx
from history import build_history
from html_report import save_report
from ownership import build_ownership
from report import merge_tables
from todos import build_todos

app = typer.Typer()


@app.command()
def analyze(
    path: Path = typer.Argument(help="Folder of the project to check"),
    only: str = typer.Option("", help="Only show files under this folder, like src/"),
    output: str = typer.Option("report.html", help="Name of the HTML report"),
):
    """Run every check on a project and save one report, as HTML and as Word."""
    if not (path / ".git").exists():
        print(path, "is not a git project (it has no .git folder)")
        raise typer.Exit(1)

    start = time.time()
    print("1/5 Complexity")
    complexity = build_table(path)
    if complexity.empty:
        print("No Python files found in", path)
        raise typer.Exit(1)
    complexity.to_csv("complexity.csv", index=False)

    print("2/5 TODO comments")
    build_todos(path).to_csv("todos.csv", index=False)

    print("3/5 Dead code")
    build_deadcode(path).to_csv("deadcode.csv", index=False)

    print("4/5 History and authors (slow on projects with many commits)")
    history, people = build_history(str(path))
    if history.empty:
        print("No Python file in", path, "has been committed to git yet")
        raise typer.Exit(1)
    history.to_csv("history.csv", index=False)
    people.to_csv("authors.csv", index=False)
    ownership = build_ownership(people)
    ownership[["path", "top_share", "one_owner"]].to_csv("ownership.csv", index=False)

    print("5/5 Report")
    merge_tables().to_csv("combined.csv", index=False)
    save_report(path, only, output)
    save_docx(path, only, str(Path(output).with_suffix(".docx")))
    print("Finished in", timedelta(seconds=round(time.time() - start)))


if __name__ == "__main__":
    app()
