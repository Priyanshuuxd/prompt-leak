# Ghost ID detector
Question: When I open an AI chatbot in a brand-new private window, with no cookies, do outside companies still send an ID that points to me?
In: three network logs (HAR files) of the same chatbot. A and B are two fresh private windows on my computer, C is the same visit from a different computer.
Out: output/result.csv with the columns site, company, category, value, in_A, in_B, in_C, verdict
Check: a value that is the same in A and B but different on C is marked "ghost ID". In the sample logs, fp.adnet-example.test gets gh7Kq2ZpW9xLm4Rt in both private windows and a different value on the other computer, so it must be the only ghost ID. I check a real log the same way by hand: copy a long value from log A and search for it in logs B and C (Ctrl+F in the browser's Network tab).

## In plain English
Deleting cookies is like throwing away a shop's loyalty card. This tool finds out whether a chatbot page still recognises you anyway, from your device (fingerprinting). If the same ID comes back after you wipe everything, someone remembers your computer.

## How it works
1. **Collect**: visit the chatbot 3 times and save the network log each time (`collect.py`, or by hand with F12).
2. **Pick out IDs**: `backend.py` skips the chatbot's own address and keeps only requests to outside companies. From those it takes long values that mix letters and digits.
3. **Compare**: for each value it checks: was it in visit A, in B, in C?
4. **Label**:
   - in A and B, not in C = **ghost ID** (tied to this computer)
   - in A, B and C = **setting** (the same for everyone, harmless)
   - anything else = **one-time ID** (changes every visit, harmless)
5. **Show**: `backend.py` writes `output/result.csv`, and `app.py` shows the answer on a page.

## Run it
Sample data (fictional, `chat.example` is not a real chatbot):
```
uv run python backend.py
uv run streamlit run app.py
```
A real chatbot, automatic: `run.bat https://the-chatbot-address` on Windows, `./run.sh https://the-chatbot-address` on Mac.
It opens a fresh browser twice by itself (visits A and B), types a harmless test sentence, saves the logs in `data/real/`, runs the backend and opens the page.
Visit C has to come from a different computer, for example this repository's Codespace:
```
uv run playwright install chromium
uv run python collect.py https://the-chatbot-address --visit C --headless
```
Download `data/real/visit_C.har` from there into `data/real/` on your laptop and run the script again.

Tests: `uv run python -m unittest -v`

## Limits
- Visit C must be a different machine. A fake "phone" on the same laptop would make a real ghost ID look like a harmless setting.
- IDs that are hashed differently every time, or are only numbers, are not caught.
- If a page asks "are you a robot?", `collect.py` stops. It never tries to get around it.
- Real logs contain cookies and tokens. `data/real/` is in `.gitignore` and is never pushed.
- Only collect your own traffic, on your own devices.

Earlier version of this repository: the prompt leak detector (did trackers receive what I typed?), still in the git history.

Real data I need: three network logs of one real chatbot in guest mode, two from fresh private windows on my laptop and one from a different computer.
