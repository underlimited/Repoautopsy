import pandas as pd
import plotly.express as px
FONT = dict(family="Segoe UI, Arial, sans-serif", size=16)

def hotspot_chart(table):
    fig = px.scatter(
        table,
        x="commits",
        y="complexity",
        size="loc",
        color="authors",
        hover_name="path",
        title="Hotspots: files that are complex AND change often",
    )
    fig.update_layout(font=FONT, title_font_size=22)
    return fig

def top_files_chart(table):
    # risk score = how complex a file is x how often it changes
    table = table.copy()
    table["risk"] = (table["complexity"] * table["commits"]).round(1)
    top = table.sort_values("risk", ascending=False).head(10)
    top = top.sort_values("risk")  # so the biggest bar is at the top
    fig = px.bar(
        top,
        x="risk",
        y="path",
        orientation="h",
        title="Top 10 riskiest files (complexity x commits)",
    )
    fig.update_layout(font=FONT, title_font_size=22)
    return fig

if __name__ == "__main__":
    table = pd.read_csv("combined.csv")
    table = table[table["path"].str.startswith("src/")]
    hotspot_chart(table).write_html("hotspots.html")
    top_files_chart(table).write_html("top_files.html")
    print("Saved hotspots.html and top_files.html")