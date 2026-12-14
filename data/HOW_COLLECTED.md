# How the data was collected

## Automatic collection, 14 December 2026
- Where: GitHub Codespace (a cloud computer in the US), headless browsers from Playwright: Chromium for visits A, B, D, E and Firefox for visit C. Visit D had another screen size (2560x1440), visit E another time zone (America/New_York).
- Logged in: no. Every visit started as a stranger: a fresh browser window with no cookies and no history.
- What the tool did on each site: opened the start page, waited 12 seconds, typed "hello, what is the weather like today" into the chat box if one was there, pressed Enter and waited again. It did not click any cookie banner or robot check.
- Sites: www.meta.ai and copilot.microsoft.com.
- Commands:
  ```
  uv run python collect.py https://www.meta.ai --all --vary --headless --wait 12 --out /tmp/r14/www.meta.ai/logs
  uv run python collect.py https://copilot.microsoft.com --all --vary --headless --wait 12 --out /tmp/r14/copilot.microsoft.com/logs
  uv run python backend.py --site <site> --a <logs>/visit_A.har --b <logs>/visit_B.har --c <logs>/visit_C.har --output <out>
  uv run python which_detail.py --site <site> --logs <logs> --output <out>
  ```
- The raw network logs are not in this repository: they contain cookies and tokens. Only the hand check (hand_check.csv) and this description are.

## Hand check, 14 December 2026
- Browser: the built-in browser of the Claude desktop app on my Windows laptop in Siegen (Chromium based, visible window, screen 1440x810, window 1024x768, time zone Europe/Berlin), logged out of Microsoft and Meta.
- What I did on meta.ai: opened it twice, typed the same test sentence as the tool and pressed Enter. Meta then showed a "Welcome to Meta AI" terms screen; I did not click Continue, so no terms were accepted and no cookies were accepted or rejected. I recorded what the page sent (its own analytics) and which addresses it contacted.
- What I did on Copilot: opened copilot.microsoft.com, which redirected to copilot.com and showed a sign-in page; I did not sign in or click anything, and recorded which addresses it contacted.
- For each of five observations from the automatic run I compared what the tool recorded with what this real browser did.
- Result: data/hand_check.csv, one row per observation.
