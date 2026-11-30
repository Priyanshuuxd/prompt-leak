"""Reads only output/result.csv and writes output/report.html."""
import csv
import html
from pathlib import Path

PROJECT_FOLDER = Path(__file__).parent
RESULT = PROJECT_FOLDER / "output" / "result.csv"
REPORT = PROJECT_FOLDER / "output" / "report.html"
QUESTION = "Do AI chatbots send what I type to advertising and tracking companies, and does rejecting cookies change that?"


def cells(row, tag):
    return "".join(f"<{tag}>{html.escape(value)}</{tag}>" for value in row)


def main():
    with RESULT.open(encoding="utf-8", newline="") as file:
        rows = list(csv.reader(file))
    table = f"<tr>{cells(rows[0], 'th')}</tr>" + "".join(f"<tr>{cells(row, 'td')}</tr>" for row in rows[1:])
    REPORT.write_text(f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Prompt leak</title>
<style>body{{font-family:sans-serif;max-width:720px;margin:2em auto}}table{{border-collapse:collapse}}td,th{{border:1px solid #999;padding:4px 10px}}</style>
</head><body>
<h1>{html.escape(QUESTION)}</h1>
<p>Each row is an outside site that received my made-up word, after I accepted cookies and after I rejected them.</p>
<table>{table}</table>
</body></html>
""", encoding="utf-8")
    print("Saved output/report.html")


if __name__ == "__main__":
    main()
