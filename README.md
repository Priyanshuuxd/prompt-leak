# Hello World: Tracker Spotter

When you open a news website, your browser quietly contacts many other
companies: advertisers, analytics services, data brokers. This project
is a tiny tool that makes those companies visible.

You will **not** write the code yourself. You will ask an AI agent to
build the tool, run it, and check whether the result is true.

## What the finished tool does

1. It reads a web page (the saved example page in `data/`, or a real
   website address you give it).
2. It finds every outside address the page loads scripts, images or
   frames from.
3. It looks each address up in `data/known_trackers.csv`, a small list
   of advertising and tracking companies.
4. It prints a short summary and saves a table to
   `output/trackers.csv`.

## What is in this folder

| File | What it is |
|---|---|
| `AGENTS.md` | Instructions the AI agent reads before it starts. You can edit them. |
| `data/sample_news_site.html` | A fictional news page with real ad-tech code in it. |
| `data/known_trackers.csv` | A short list of ad-tech companies and their web addresses. |
| `output/` | Where the tool saves its results. |
| `.devcontainer/` | Settings that tell Codespaces which software to prepare. You can ignore it. |

Follow the step-by-step guide in `WALKTHROUGH.md`.
