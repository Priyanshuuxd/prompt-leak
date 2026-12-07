# Ghost ID detector
Question: When I open an AI chatbot in a brand-new private window, with no cookies, do outside companies still send an ID that points to me?
In: three visits to the same chatbot, made automatically on one laptop: A and B in two fresh Chromium windows, C in fresh Firefox. For each visit, the network log (HAR file) and a list of which scripts used fingerprinting features.
Out: output/result.csv with the columns site, company, category, value, in_A, in_B, in_C, fingerprint_features, verdict
Check: a value that is the same in A and B but different on C is marked "ghost ID". In the sample logs, fp.adnet-example.test gets gh7Kq2ZpW9xLm4Rt in both Chromium windows and a different value in Firefox, so it is a ghost ID. I check a real log the same way by hand: copy a long value from log A and search for it in logs B and C (Ctrl+F in the browser's Network tab).

## In plain English
Deleting cookies is like throwing away a shop's loyalty card. This tool finds out whether a chatbot page still recognises you anyway, from your device (fingerprinting). If the same ID comes back after you wipe everything, someone remembers your computer.

## How it works
1. **Collect** (`collect.py`): opens the chatbot three times in brand-new browsers, types a harmless test sentence, and saves every message the browser sent. It also watches which scripts use browser features that fingerprinting relies on: canvas drawing, WebGL, audio, screen size, plugins and more. Fully automatic, one laptop.
2. **Pick out IDs** (`backend.py`): skips the chatbot's own address and keeps long values that mix letters and digits, sent to outside companies.
3. **Compare**: for each value, was it in visit A, B, C?
4. **Label**:
   - in A and B, not in C = **ghost ID** (tied to this browser on this laptop)
   - in A, B and C, and that company's scripts used 3 or more fingerprinting features = **possible ghost ID** (check by hand)
   - in A, B and C otherwise = **setting** (the same for everyone)
   - anything else = **one-time ID** (changes every visit)
5. **Show** (`app.py`): a page with the answer, the counts and the table.

## How to run it
### Quick look with sample data (in a Codespace)
Open this repository in a Codespace (Code, Codespaces, Create codespace), then type in the terminal:
```
uv run python backend.py
uv run python -m unittest -v
uv run streamlit run app.py
```
The page opens on port 8501 (Ports tab, globe icon). The data is made up and the page says so.

### A real chatbot, fully automatic, on one laptop
1. Install uv once. Windows, in PowerShell: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`. Mac, in Terminal: `curl -LsSf https://astral.sh/uv/install.sh | sh`. Then close the window and open a new one.
2. Download this repository: Code, Download ZIP, and unzip it.
3. Open a terminal in that folder. On Windows: right-click the folder and choose Open in Terminal.
4. Run `.\run.bat https://the-chatbot-address` on Windows, or `./run.sh https://the-chatbot-address` on Mac.

The first time, it installs Chromium and Firefox. Then it opens three fresh browsers one after another (visits A, B and C), types a harmless test sentence in each, runs the backend and opens the result page. Stop the page with Ctrl+C in the terminal. If a site shows a robot check, the run stops: try another chatbot.

To rebuild the fictional sample data:
```
uv run python data/make_samples.py
uv run python backend.py
uv run streamlit run app.py
```
Tests: `uv run python -m unittest -v`

Optional, stronger visit C: run `uv run python collect.py https://the-chatbot-address --visit C --headless` on a different computer (for example this repository's Codespace) and copy `data/real/visit_C.har` and `visit_C_apis.json` here.

## Tested
On a local test page with a fake tracker that really fingerprints (canvas and WebGL), the whole chain ran on one machine: the tracker sent the same ID from both Chromium windows and a different one from Firefox, and the tool marked it as a ghost ID with 5 fingerprinting features.

## Limits
- One laptop has one internet address and one graphics card. An ID built only from those can survive the switch to Firefox; it then shows as "possible ghost ID" if the company fingerprints, or as "setting" if not.
- "Possible ghost ID" is a hint, not proof: a fixed site key from a fingerprinting company gets the same label.
- IDs that are scrambled differently every time, or are only numbers, are not caught.
- Fingerprinting features used before the page's scripts can be watched, or inside some sandboxed frames, can be missed.
- If a page asks "are you a robot?", `collect.py` stops. It never tries to get around it.
- Real logs contain cookies and tokens. `data/real/` is in `.gitignore` and is never pushed.
- Only collect your own traffic, on your own devices.

## Built on these ideas
- DuckDuckGo Tracker Radar Collector (github.com/duckduckgo/tracker-radar-collector): records which scripts call fingerprinting browser features. `collect.py` watches the same kind of features.
- OpenWPM (github.com/openwpm/OpenWPM): the web privacy measurement framework from Princeton and Mozilla, which records JavaScript calls of fingerprinting interest.
- FP-Inspector (Iqbal, Englehardt and Shafiq, IEEE S&P 2021): fingerprinting scripts can be recognised by the browser features they use.
- Next step: DuckDuckGo's Tracker Radar data gives every tracker domain a fingerprinting score from 0 to 3, which could replace the small tracker list in `data/`.

Earlier version of this repository: the prompt leak detector (did trackers receive what I typed?), still in the git history.

Real data I need: one automatic run on one real chatbot in guest mode, on my own laptop.
