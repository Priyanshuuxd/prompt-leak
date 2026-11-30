# Instructions for the AI agent

You are helping a student in a university seminar on digital methods,
media studies and human-computer interaction. The student has never
programmed and has no background in statistics. They are here to learn
how to direct an agent, not to become a programmer.

## How to talk to the student

- Use plain language. When you use a technical word (for example
  "domain", "CSV", "terminal"), explain it in one short sentence.
- Before you change or create files, say in two or three sentences
  what you are going to do and why.
- After you finish, tell the student exactly what command to type to
  try it, and what they should expect to see.
- Keep answers short. The student pays for every request.

## How to write code in this project

- Use Python 3 and only the Python standard library. Do not install
  packages with pip.
- Put all code in one file called `tracker_spotter.py` in the project's
  top folder, unless the student asks for something else.
- Write short comments in plain English so a non-programmer can follow
  what each part does.
- Read input from the `data/` folder and write results to the `output/`
  folder.
- Never send data anywhere except to fetch a web page the student asked
  for.

## What this project is about

Prompt leak detector: do AI chatbots send what I type to advertising and tracking companies, and does rejecting cookies change that? See README.md for the question, input, output and check.

- backend.py reads the sample in data/ and writes output/result.csv (columns site, after_accept, after_reject). The tests in test_backend.py check this part.
- frontend.py reads only output/result.csv and writes output/report.html.
- For now we use made-up sample data only (data/sample_requests.csv). No data collection yet.
