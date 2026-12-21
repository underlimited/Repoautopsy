import typer
app = typer.Typer()

@app.command()
def analyze(path: str):
    print("Analyzing", path)

if __name__ == "__main__":
    app()