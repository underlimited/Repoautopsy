# RepoAutopsy

Course project by Group 4: Akhilesh, Ajinkya, Amey and Aman.

RepoAutopsy checks a Python project and its git history, then points to the files that need attention first. It puts every check into one report, saved as an HTML page and as a Word document.

## Run it

```
pip install -r requirements.txt
python repoautopsy/cli.py ../flask
```

This saves `report.html` and `report.docx` in the current folder. The HTML page opens in any browser, without internet. The Word document is the one to send to people.

Options:

- `--only src/` shows only the files under that folder
- `--output flask.html` changes the name of the report (the Word one becomes `flask.docx`)

Reading the history is the slow part, and can take several minutes on a big project. To rebuild only the reports from the CSV files of the last run:

```
python repoautopsy/html_report.py ../flask
python repoautopsy/docx_report.py ../flask
```

## What it checks

| Check | Script | Saves |
| --- | --- | --- |
| Complexity | complexity.py | complexity.csv |
| History and authors | history.py | history.csv, authors.csv |
| Files with one main author | ownership.py | ownership.csv |
| TODO comments | todos.py | todos.csv |
| Dead code | deadcode.py | deadcode.csv |
| Hotspots | chart.py | charts in the report |

`report.py` joins these by file path into `combined.csv`. `html_report.py` and `docx_report.py` turn that into the two reports.

The CSV files in this repository are from Flask.

## Test it

```
python -m pytest
```

This takes a few seconds and does not touch your reports or CSV files. The tests build a tiny project with three commits in a temporary folder, where we already know every right answer. Then they check that RepoAutopsy finds the same answers.

- `tests/conftest.py` builds the tiny project
- `tests/test_checks.py` tests each check on its own
- `tests/test_full_run.py` runs the whole program and opens both reports
