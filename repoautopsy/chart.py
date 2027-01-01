import sys

import pandas as pd
import plotly.express as px

FONT = dict(family="Cambria, Georgia, serif", size=16, color="#2B2B2B")
RED = "#8B1A1A"
# light to dark red: a darker dot means more authors
REDS = ["#E3A9A2", "#C0504D", "#8B1A1A", "#4A0D0D"]


def style(fig):
    fig.update_layout(
        font=FONT, title_font_size=22, plot_bgcolor="white", paper_bgcolor="white"
    )
    fig.update_xaxes(gridcolor="#E8E4E1", zeroline=False)
    fig.update_yaxes(gridcolor="#E8E4E1", zeroline=False)
    return fig


def hotspot_chart(table):
    fig = px.scatter(
        table,
        x="commits",
        y="complexity",
        size="loc",
        color="authors",
        color_continuous_scale=REDS,
        hover_name="path",
        title="Hotspots: files that are complex AND change often",
    )
    return style(fig)


def top_files_chart(table):
    top = table.sort_values("risk", ascending=False).head(10)
    top = top.sort_values("risk")  # so the biggest bar is at the top
    fig = px.bar(
        top,
        x="risk",
        y="path",
        orientation="h",
        color_discrete_sequence=[RED],
        title="Top 10 riskiest files (complexity x commits)",
    )
    return style(fig)


if __name__ == "__main__":
    table = pd.read_csv("combined.csv")
    # to see only one folder: python repoautopsy/chart.py src/
    if len(sys.argv) > 1:
        table = table[table["path"].str.startswith(sys.argv[1])]
    hotspot_chart(table).write_html("hotspots.html")
    top_files_chart(table).write_html("top_files.html")
    print("Saved hotspots.html and top_files.html")
