# Ghost ID detector
Question: When I open an AI chatbot in a brand-new private window, with no cookies, does anyone still send or get back an ID that points to me?
In: three visits to the same chatbot, made automatically on one laptop: A and B in two fresh Chromium windows, C in fresh Firefox. For each visit, the network log (HAR file), a list of which scripts used fingerprinting features, and what the browser reports about the device (screen size, time zone, languages, graphics card).
Out: output/result.csv with the columns site, company, category, value, where, in_A, in_B, in_C, fingerprint_features, verdict
Check: a value that is the same in A and B but different on C is marked "ghost ID". In the sample logs, fp.adnet-example.test gets gh7Kq2ZpW9xLm4Rt in both Chromium windows and a different value in Firefox, so it is a ghost ID. api.visitor-id.test never gets an ID from the browser, only screen size and time zone, but gives back vX3kP9mQ2rT7wZ5n in both Chromium windows: also a ghost ID, where = came back. I check a real log the same way by hand: copy a long value from log A and search for it in logs B and C (Ctrl+F in the browser's Network tab).

## In plain English
Deleting cookies is like throwing away a shop's loyalty card. This tool finds out whether a chatbot page still recognises you anyway, from your device (fingerprinting). If the same ID comes back after you wipe everything, someone remembers your computer.

## How it works
1. **Collect** (`collect.py`): opens the chatbot three times in brand-new browsers, types a harmless test sentence, and saves every message the browser sent. It also watches which scripts use browser features that fingerprinting relies on: canvas drawing, WebGL, audio, screen size, plugins and more. Fully automatic, one laptop.
2. **Pick out IDs** (`backend.py`): keeps long values that mix letters and digits, in three places:
   - **sent**: what the browser sends to outside companies (the chatbot's own session codes are skipped)
   - **came back**: what servers send back (cookies, headers, short answers), also cookies from the chatbot itself. This is the only way to see an ID that a server builds from raw details.
   - **device details sent**: the device's own screen size, time zone, languages or graphics card, found in what was sent, also to the chatbot itself
3. **Compare**: for each value, was it in visit A, B, C?
4. **Label**:
   - in A and B, not in C = **ghost ID** (tied to this browser on this laptop)
   - in A, B and C, and that company's scripts used 3 or more fingerprinting features = **possible ghost ID** (check by hand)
   - in A, B and C otherwise = **setting** (the same for everyone)
   - anything else = **one-time ID** (changes every visit)
   - raw device details found in what was sent = **device details sent** (the ingredients of a ghost ID leaving)
5. **Which detail?** (`which_detail.py`, after `collect.py --all --vary`): two extra visits in the same Chromium, D with another screen size and E with another time zone. A ghost ID that changes in D is built from the screen size, one that changes in E from the time zone, one that stays from something else (graphics card, fonts, internet address).
6. **Show** (`app.py`): a page with the answer, the counts, the table and, after `--vary`, what each ghost ID is built from.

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
4. Run `.\run.bat https://the-chatbot-address` on Windows, or `./run.sh https://the-chatbot-address` on Mac. To type your own message, add it in quotes after the address.

The first time, it installs Chromium and Firefox. Then it opens five fresh browsers one after another (visits A, B and C, plus D with another screen size and E with another time zone), types a harmless test sentence in each, runs the backend and opens the result page. Stop the page with Ctrl+C in the terminal. If a site shows a robot check or a cookie screen, solve it or make your choice yourself in the window; the tool waits up to 3 minutes and never gets around a check.

To rebuild the fictional sample data:
```
uv run python data/make_samples.py
uv run python backend.py
uv run streamlit run app.py
```
Tests: `uv run python -m unittest -v` (`test_demo.py` drives real browsers and takes about a minute)

Demo chatbot with made-up trackers whose ghost IDs are known, to check that the tool finds them:
```
uv run python demo/demo_site.py
uv run python collect.py http://chat.localhost:8765 --all
uv run python backend.py --site chat.localhost --a data/real/visit_A.har --b data/real/visit_B.har --c data/real/visit_C.har
```

Optional, stronger visit C: run `uv run python collect.py https://the-chatbot-address --visit C --headless` on a different computer (for example this repository's Codespace) and copy `data/real/visit_C.har` and `visit_C_apis.json` here.

## Tested
Every real run, with the false alarms found and fixed on the way, is in [RUNS.md](RUNS.md).

Demo chatbot (`demo/demo_site.py`) with three made-up trackers: one builds a code in the browser from canvas, WebGL and screen and sends it; one sends only raw details and its server builds the code and gives it back in a cookie; one is harmless (a random code per visit and a fixed site key).
- Before "came back" and "device details sent" existed, the tool found 1 of the 2 ghost IDs. The server-built one was invisible.
- Now it finds both (where = sent and where = came back), sees screen size and time zone leaving, and calls the harmless codes one-time ID and setting. `test_demo.py` checks this on every test run.
- With `--vary`, `which_detail.py` reports that both demo ghost IDs are built from screen size and time zone, which is how the demo trackers are written.

Real run on chatgpt.com (Dec 7, my laptop, visible browsers): no ghost ID. All 148 cookie codes it gave back were different in every fresh window, its own deviceId was random each time, and my time zone was sent with my message. Its own scripts read 9 fingerprinting features (WebGL, screen, time zone, CPU cores, memory and more).

Real fingerprinting company (fingerprint.com/demo, Dec 7, Codespace): the page itself showed the same visitor ID in both fresh Chromium windows (jA5kRtZe6Ta0beHeMvV0) and a different one in Firefox, so a real ghost ID exists there. The tool flagged fingerprint.com as "possible ghost ID" with 12 fingerprinting features, the most of any site so far, with codes that were sent and came back the same in every visit. But the visitor ID itself never appeared readable in the Chromium logs or in browser storage: it travels encrypted and only exists inside the page. So the tool catches the company and its stable codes, not the exact ID of a commercial service.

## Limits
- One laptop has one internet address and one graphics card. An ID built only from those can survive the switch to Firefox; it then shows as "possible ghost ID" if the company fingerprints, or as "setting" if not.
- "Possible ghost ID" is a hint, not proof. Site keys in a script's address (like clarity.ms/tag/xb4wsyn0y3, a false alarm on Copilot) are now left out, but other fixed keys from a fingerprinting company can still get this label.
- `--vary` changes only screen size and time zone. An ID built from other details (graphics card, fonts, internet address) shows as "neither", without saying which one.
- IDs that are scrambled differently every time, or are only numbers, are not caught.
- To avoid false alarms found on real sites, file names (scripts, styles, images), the headers of static files and answers served from a cache do not count; only the cookies they set do. An ID hidden in one of those places would be missed.
- Raw details are only recognised when they are specific: screen size, a time zone like Europe/Berlin, a list of several languages, the graphics card name. CPU cores and memory are plain small numbers and are not searched for. Details sent encrypted (as commercial fingerprinting services do) are not seen; then only the ID that comes back can show it.
- IDs the browser sends to the chatbot itself are not compared (its own session codes would flood the table); only its cookies and the device details sent to it are.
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
