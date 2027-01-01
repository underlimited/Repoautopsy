"""Put the results of every check into one Word document.

cli.py runs this at the end. To rebuild only the document from the saved CSV files:
    python repoautopsy/docx_report.py ../flask
"""
import logging
import sys
from io import BytesIO

import matplotlib

matplotlib.use("Agg")  # draw to a picture, do not open a window
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from html_report import collect

RED = "#8B1A1A"
FONT = "Cambria"
PAGE_WIDTH = 17  # cm between the margins of an A4 page

# use the first font this computer has, without a warning about the others
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
plt.rcParams["font.family"] = [FONT, "Caladea", "DejaVu Serif"]
plt.rcParams["font.size"] = 9.5


# ---------- charts ----------

def clean_axes(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)


def to_picture(fig):
    picture = BytesIO()
    fig.savefig(picture, format="png", dpi=200)
    plt.close(fig)
    picture.seek(0)
    return picture


def top_files_picture(table):
    top = table.head(10).iloc[::-1]  # so the biggest bar is at the top
    fig, ax = plt.subplots(figsize=(6.7, 2.4), layout="constrained")
    bars = ax.barh(top["path"], top["risk"], color=RED, height=0.65)
    ax.bar_label(bars, fmt="%.0f", padding=4)
    ax.set_xlabel("Risk (complexity x changes)")
    ax.tick_params(axis="y", length=0)
    clean_axes(ax)
    return to_picture(fig)


def hotspot_picture(table):
    fig, ax = plt.subplots(figsize=(6.7, 3.3), layout="constrained")
    ax.scatter(
        table["commits"], table["complexity"],
        s=45, color=RED, alpha=0.6, edgecolors="white",
    )
    # number the riskiest files, because full names would cover each other
    for place, file in enumerate(table.head(3).itertuples(), start=1):
        ax.annotate(
            str(place), (file.commits, file.complexity),
            xytext=(0, 6), textcoords="offset points",
            ha="center", fontsize=12, fontweight="bold",
        )
    ax.set_xlabel("Changes")
    ax.set_ylabel("Complexity")
    ax.set_ylim(bottom=0, top=table["complexity"].max() * 1.12 or 1)
    ax.grid(color="#E8E4E1")
    clean_axes(ax)
    return to_picture(fig)


# ---------- parts of the document ----------

def set_font(style, size, color=None, bold=None):
    style.font.name = FONT
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    # headings follow the theme font unless these are removed
    for name in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn("w:" + name), None)
    fonts.set(qn("w:hAnsi"), FONT)
    style.font.size = Pt(size)
    if color:
        style.font.color.rgb = RGBColor.from_string(color.lstrip("#"))
    if bold is not None:
        style.font.bold = bold


def new_document():
    doc = Document()
    page = doc.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = Cm(2)
    page.top_margin = page.bottom_margin = Cm(2)

    set_font(doc.styles["Normal"], 11.5)
    doc.styles["Normal"].paragraph_format.space_after = Pt(8)
    set_font(doc.styles["Title"], 28, RED, bold=True)
    set_font(doc.styles["Heading 1"], 18, RED, bold=True)
    doc.styles["Heading 1"].paragraph_format.space_before = Pt(14)
    doc.styles["Heading 1"].paragraph_format.space_after = Pt(6)
    border = doc.styles["Title"].element.pPr.find(qn("w:pBdr"))
    if border is not None:
        doc.styles["Title"].element.pPr.remove(border)

    footer = page.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("Made with RepoAutopsy by Group 4. Page ")
    number = OxmlElement("w:fldSimple")
    number.set(qn("w:instr"), "PAGE")
    footer._p.append(number)
    return doc


def set_borders(table):
    # only thin lines between the rows
    borders = OxmlElement("w:tblBorders")
    for side in ("bottom", "insideH"):
        line = OxmlElement("w:" + side)
        line.set(qn("w:val"), "single")
        line.set(qn("w:sz"), "4")
        line.set(qn("w:color"), "D9CFCA")
        borders.append(line)
    # Word wants the borders before the layout setting
    table._tbl.tblPr.find(qn("w:tblLayout")).addprevious(borders)


def shade(cell, color):
    fill = OxmlElement("w:shd")
    fill.set(qn("w:val"), "clear")
    fill.set(qn("w:fill"), color.lstrip("#"))
    cell._tc.get_or_add_tcPr().append(fill)


def add_table(doc, headings, rows, widths, numbers=()):
    # widths are in cm, and numbers says which columns to align right
    doc.paragraphs[-1].paragraph_format.keep_with_next = True  # the text above it
    table = doc.add_table(rows=1 + len(rows), cols=len(headings))
    table.autofit = False
    set_borders(table)
    for column, width in zip(table.columns, widths):
        column.width = Cm(width)

    for r, row in enumerate([headings] + rows):
        table_row = table.rows[r]
        row_settings = table_row._tr.get_or_add_trPr()
        row_settings.append(OxmlElement("w:cantSplit"))
        if r == 0:
            row_settings.append(OxmlElement("w:tblHeader"))  # repeat on each page
        for c, (cell, value) in enumerate(zip(table_row.cells, row)):
            cell.width = Cm(widths[c])
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_before = Pt(3)
            paragraph.paragraph_format.space_after = Pt(3)
            # keep the first rows together, and the last rows, so that
            # a page never starts or ends with one lonely row
            if r < 3 or len(rows) - 3 < r < len(rows):
                paragraph.paragraph_format.keep_with_next = True
            if c in numbers:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            run = paragraph.add_run(str(value))
            run.font.size = Pt(10)
            if r == 0:
                run.font.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
                shade(cell, RED)
    gap = doc.add_paragraph()
    gap.paragraph_format.space_after = Pt(0)
    gap.paragraph_format.line_spacing = Pt(8)


def add_picture(doc, picture, description):
    shape = doc.add_picture(picture, width=Cm(PAGE_WIDTH))
    shape._inline.docPr.set("descr", description)  # read aloud by screen readers


# ---------- the report ----------

def build_docx(folder, only=""):
    data = collect(folder, only)
    files = data["files"]
    top = files[0]
    doc = new_document()

    doc.add_paragraph("RepoAutopsy report: " + data["project"], style="Title")
    doc.add_paragraph(data["team"]).paragraph_format.space_after = Pt(0)
    made = f"Made on {data['today']}"
    if data["commit"]:
        made += f" from the project as of its last commit ({data['commit']})"
    made += "."
    if only:
        made += f" Only files under {only} are shown."
    doc.add_paragraph(made)

    doc.add_heading("Start here", 1)
    if top["risk"] > 0:
        people = "person" if top["authors"] == 1 else "different people"
        text = doc.add_paragraph("Look at ")
        text.add_run(top["path"]).bold = True
        text.add_run(
            f" first. It has the highest risk score, and it was changed "
            f"{top['commits']} times by {top['authors']} {people}."
        )
        add_table(
            doc,
            ["Riskiest files", "Risk", "Complexity", "Changes", "Who to ask"],
            [[f["path"], f["risk"], f["complexity"], f["commits"], f["top_author"]]
             for f in files[:5]],
            [6.4, 2, 2.5, 2.1, 4], numbers=(1, 2, 3),
        )
        doc.add_paragraph("“Who to ask” is the person who changed the file most often.")
    else:
        doc.add_paragraph("No file stands out as risky.")

    add_table(
        doc,
        ["The project in numbers", ""],
        [
            ["Python files checked", len(files)],
            ["People in the history", data["author_total"]],
            ["Files with one main author", len(data["owned_files"])],
            ["TODO comments", len(data["notes"])],
            ["Possibly unused items", data["dead_total"]],
        ],
        [13, 4], numbers=(1,),
    )

    doc.add_heading("Hotspots: complex and always changing", 1)
    doc.add_paragraph(
        "Risk is complexity multiplied by the number of changes. A messy file nobody "
        "touches can wait. A messy file that keeps changing should be fixed first."
    )
    add_picture(
        doc, top_files_picture(data["table"]),
        f"Bar chart of the riskiest files. {top['path']} is highest at {top['risk']}.",
    )
    names = ", ".join(f"{i} is {f['path']}" for i, f in enumerate(files[:3], start=1))
    names = "The riskiest files are numbered: " + names + "."
    text = doc.add_paragraph(
        "In the next chart each dot is one file. Files near the top right are both "
        "complex and often changed. " + names
    )
    text.paragraph_format.keep_with_next = True
    add_picture(
        doc, hotspot_picture(data["table"]),
        "Scatter chart of every file, by number of changes and complexity.",
    )

    doc.add_heading("Complexity: how hard is each file to follow?", 1)
    doc.add_paragraph(
        "Every if, loop or similar branch adds a point to a function. A file’s score is "
        "the average of its functions. Around 1 to 5 is simple, and above 10 is getting "
        "hard to follow. These are the highest scores."
    )
    add_table(
        doc, ["File", "Average complexity"],
        [[f["path"], f["complexity"]] for f in data["complex_files"]],
        [12.5, 4.5], numbers=(1,),
    )

    doc.add_heading("History: which files change most?", 1)
    doc.add_paragraph(
        "This counts the commits (saved changes) that touched each file. If a file was "
        "renamed or moved, its older changes still count."
    )
    add_table(
        doc, ["File", "Changes", "Authors", "Last changed"],
        [[f["path"], f["commits"], f["authors"], f["last_changed"]]
         for f in data["busy_files"]],
        [8.5, 2.5, 2.5, 3.5], numbers=(1, 2, 3),
    )

    doc.add_heading("Authors: which files depend on one person?", 1)
    skipped = f"Files with fewer than {data['min_commits']} changes are not flagged."
    if data["owned_files"]:
        doc.add_paragraph(
            f"{len(data['owned_files'])} of {data['owned_checked']} files, tests included, "
            f"have one person behind more than {data['limit']}% of the changes. If that "
            f"person leaves, few others know the file well. {skipped}"
        )
        add_table(
            doc, ["File", "Main author", "Share of changes"],
            [[f["path"], f["author"], f"{f['top_share']}%"] for f in data["owned_files"]],
            [9, 4.5, 3.5], numbers=(2,),
        )
    else:
        doc.add_paragraph(
            f"None. In all {data['owned_checked']} files we checked, no one person made "
            f"more than {data['limit']}% of the changes. {skipped}"
        )

    doc.add_heading("TODO comments: what was left unfinished?", 1)
    if data["notes"]:
        doc.add_paragraph(
            "These comments contain TODO, FIXME, HACK or XXX. The age is the time since "
            "that line was last edited."
        )
        add_table(
            doc, ["Age", "Comment", "Where"],
            [[n["age"], n["text"], f"{n['path']}, line {n['line']}"] for n in data["notes"]],
            [2.4, 8.1, 6.5],
        )
    else:
        doc.add_paragraph(
            f"None found. We looked for TODO, FIXME, HACK and XXX in the comments of "
            f"{len(files)} files."
        )

    doc.add_heading("Dead code: is anything never used?", 1)
    if data["dead_files"]:
        doc.add_paragraph(
            "We found no use of these functions, methods and classes anywhere in the "
            "project. Check before deleting one, because other programs may still use it."
        )
        add_table(
            doc, ["File", "Possibly unused"],
            [[f["path"], f["dead_names"]] for f in data["dead_files"]],
            [8, 9],
        )
    else:
        doc.add_paragraph(f"None found in the {len(files)} files we checked.")

    doc.add_heading("What this report can’t tell you", 1)
    doc.add_paragraph(
        "A high score means a file is risky, not that it is broken. Only Python files are "
        "read, and test files are left out of everything except the authors check. Someone "
        "who commits under two names is counted as two people."
    )

    doc.add_heading("All files, riskiest first", 1)
    add_table(
        doc, ["File", "Risk", "Complexity", "Changes", "Authors", "Main author"],
        [[f["path"], f["risk"], f["complexity"], f["commits"], f["authors"], f["top_author"]]
         for f in files],
        [5.8, 1.8, 2.4, 1.9, 1.8, 3.3], numbers=(1, 2, 3, 4),
    )

    doc.core_properties.title = "RepoAutopsy report: " + data["project"]
    doc.core_properties.author = "Group 4"
    doc.core_properties.comments = ""
    return doc


def save_docx(folder, only="", output="report.docx"):
    build_docx(folder, only).save(output)
    print("Saved", output)


if __name__ == "__main__":
    save_docx(*sys.argv[1:])
