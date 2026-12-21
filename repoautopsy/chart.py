import pandas as pd
import plotly.express as px

table = pd.read_csv("combined.csv")
fig = px.scatter(
    table,
    x="commits",
    y="complexity",
    size="loc",
    hover_name="path",
    title="Hotspots: files that are complex AND change often",
)
fig.write_html("hotspots.html")
print("Saved hotspots.html")