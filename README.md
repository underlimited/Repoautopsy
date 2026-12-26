# RepoAutopsy

Course project, Group 4.

RepoAutopsy checks a Python project and its git history, then points to the files that need attention first. It puts every check into one HTML page.

## Run it

```
pip install -r requirements.txt
python repoautopsy/cli.py ../flask
```

This saves `report.html` in the current folder. Open it in any browser. It works without internet.

Options:

- `--only src/` shows only the files under that folder
- `--output flask.html` changes the name of the report

Reading the history is the slow part, and can take several minutes on a big project. To rebuild only the page from the CSV files of the last run:

```
python repoautopsy/html_report.py ../flask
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

`report.py` joins these by file path into `combined.csv`. `html_report.py` turns that into the page.

The CSV files in this repository are from Flask.
