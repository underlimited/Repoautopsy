"""Test the whole program, the same way a person runs it."""
import pandas as pd
import pytest
from docx import Document
from typer.testing import CliRunner

from cli import app
from conftest import git


@pytest.fixture
def run(tmp_path, monkeypatch):
    # work in an empty folder, so our real CSV files and reports are not changed
    monkeypatch.chdir(tmp_path)

    def run_cli(*words):
        return CliRunner().invoke(app, [str(word) for word in words])

    return run_cli


def test_full_run_saves_both_reports(run, project, tmp_path):
    result = run(project)
    assert result.exit_code == 0, result.output

    table = pd.read_csv("combined.csv").set_index("path")
    assert table.loc["shop/cart.py", "risk"] == 6  # complexity 2 x 3 commits

    page = (tmp_path / "report.html").read_text(encoding="utf-8")
    assert "shop/cart.py" in page
    assert "old_discount" in page
    assert "TODO: add tax" in page

    assert "RepoAutopsy" in word_text("report.docx")


def test_only_shows_one_folder(run, project, tmp_path):
    result = run(project, "--only", "shop/", "--output", "shop.html")
    assert result.exit_code == 0, result.output
    page = (tmp_path / "shop.html").read_text(encoding="utf-8")
    assert "shop/cart.py" in page
    assert "main.py" not in page
    assert (tmp_path / "shop.docx").exists()


def test_a_folder_without_git_gives_a_clear_message(run, tmp_path):
    result = run(tmp_path)
    assert result.exit_code == 1
    assert "is not a git project" in result.output


def test_a_project_with_no_commits_gives_a_clear_message(run, tmp_path):
    git(tmp_path, "init")
    (tmp_path / "main.py").write_text("x = 1\n", encoding="utf-8")
    result = run(tmp_path)
    assert result.exit_code == 1
    assert "has been committed to git yet" in result.output


def word_text(name):
    return "\n".join(paragraph.text for paragraph in Document(name).paragraphs)
