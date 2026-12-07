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

Ghost ID detector: does an AI chatbot page let outside companies recognise my device after I clear my cookies? See README.md for the question, input, output and check.

- backend.py reads three network logs (visits A, B, C) and, if present, the fingerprinting-feature lists beside them, and writes output/result.csv and output/about.json. test_backend.py checks this part.
- app.py is the user interface (Streamlit). It only reads output/result.csv and output/about.json and computes nothing.
- collect.py makes visits A and B (Chromium) and C (Firefox) with Playwright on one laptop, and with --vary D (other screen size) and E (other time zone). It watches which scripts use fingerprinting features and saves what the browser reports about the device. It only watches, waits for the person on robot checks and cookie screens, and never tries to get around them.
- backend.py looks in three places: IDs sent, IDs that came back from servers, and raw device details sent. which_detail.py compares ghost IDs with visits D and E.
- demo/demo_site.py is a made-up chatbot with trackers whose ghost IDs are known; test_demo.py must keep finding them.
- The sample logs in data/ are fictional and made by data/make_samples.py. Real logs go in data/real/, which is never committed.

## Rules
- We use uv. Packages are added with "uv add", never pip.
- Never change backend.py or the tests when working on app.py.
- Never change a test to make it pass.
