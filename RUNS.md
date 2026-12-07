# Runs: what I tested and what came out

All runs on 7 December 2026. Visits: A and B = two fresh Chromium windows, C = fresh Firefox; with `--vary` also D (Chromium, other screen size) and E (Chromium, other time zone). Real network logs are not in this repository: they contain cookies.

| Run | Site | Where | Result | Valid? |
|---|---|---|---|---|
| 1 | chatgpt.com | Codespace, headless | 3 "ghost IDs", all from a hidden Cloudflare bot check | No |
| 2 | copilot.microsoft.com | Codespace, headless | no ghost ID; 1 possible ghost ID that was Clarity's site key (false alarm, now fixed) | Yes |
| 3 | perplexity.ai | Codespace, headless | no ghost ID from outside companies | Yes |
| 4 | gemini.google.com | Codespace, headless | stopped at the EU cookie screen | No |
| 5 | chatgpt.com | my laptop, visible browsers, I handled the checks | no ghost ID | Yes |
| 6 | demo chatbot with made-up trackers | local and Codespace | old tool found 1 of 2 ghost IDs, new tool 2 of 2 | Yes, proof test |
| 7 | fingerprint.com/demo, a real fingerprinting company | Codespace, headless | company flagged with 12 fingerprinting features; exact ID travels encrypted | Yes, real-world check |
| 8 | copilot.microsoft.com, all checks + `--vary` | Codespace, headless | no ghost ID; Copilot itself receives the screen size | Yes |
| 9 | www.perplexity.ai, all checks + `--vary` | Codespace, headless | no ghost ID; Perplexity itself receives the screen size (Firefox) | Yes |

## Run 1: chatgpt.com, failed but useful
Both Chromium visits got a Cloudflare bot check (Turnstile, in a hidden frame) instead of the chatbot; Firefox did not. The 3 "ghost IDs" were the check's own codes. Fixes: the tool now detects bot checks by their frames and the title "Just a moment", skips bot-check companies, and with `--wait-for-me` pauses so that I can solve the check myself. It never gets around a check.

## Run 2: copilot.microsoft.com
52/53/53 requests. 29 ID-like values to outside companies: 27 settings, 1 one-time ID, 1 possible ghost ID. Checked by hand: that value, xb4wsyn0y3, only appears in https://www.clarity.ms/tag/xb4wsyn0y3, Microsoft Clarity's site key, the same for everyone. Since this run, codes in a script's address are left out. Real finding: Clarity read 5 device features in a brand-new window (time zone, memory, CPU cores, languages, colour depth).

## Run 3: perplexity.ai
1,324/1,346/562 requests. 75 ID-like values to outside companies (Datadog, Google, Eppo, Cloudflare analytics): 70 one-time IDs, 5 settings, no ghost ID. Only Perplexity's own analytics (count.perplexity.ai) read device features.

## Run 4: gemini.google.com
Google's EU cookie screen covered the chat box and the tool does not click consent banners. Fix: with `--wait-for-me` the tool now waits until the person makes the choice.

## Run 5: chatgpt.com on my laptop
366/367/368 requests, my own question sent in all three visits. In both Chromium visits, every request went to chatgpt.com: no outside company at all. ChatGPT's own scripts read 9 device features (WebGL, screen, colour depth, time zone, languages, CPU cores, memory, plugins). Re-checked with the new checks: 148 cookie codes came back from chatgpt.com, all different in every fresh window; its own deviceId was random each time; the only raw device detail sent was my time zone (Europe/Berlin), with my message. No ghost ID.

## Run 6: proof test on a demo chatbot (`demo/demo_site.py`, `test_demo.py`)
Three made-up trackers whose behaviour I know: one builds a code in the browser and sends it, one sends only raw details and its server builds the code and gives it back in a cookie, one is harmless. The first version of the tool only read what the browser sends, and found 1 of the 2 ghost IDs. With the new checks (what comes back, raw device details leaving) it finds both, sees screen size and time zone leaving, and still calls the harmless codes one-time ID and setting. With `--vary` it reports that both IDs are built from screen size and time zone, which is exactly how the demo trackers are written. This runs on every test run.

## Run 7: fingerprint.com/demo
The page itself showed the same visitor ID in both fresh Chromium windows (jA5kRtZe6Ta0beHeMvV0) and a different one in Firefox: a real ghost ID. The tool flagged fingerprint.com as possible ghost ID with 12 fingerprinting features, the most of any site, with codes that came back the same in every visit. The visitor ID itself was not readable in the Chromium logs or in browser storage: it travels encrypted. So the tool catches a commercial fingerprinter and its stable codes, not its exact encrypted ID.

## Runs 8 and 9: Copilot and Perplexity again, with every check
Five visits each (A, B, C, plus D with another screen size and E with another time zone).

The first pass flagged new "ghost IDs". I checked every one by hand, and each was a false alarm of a new kind, so each became a rule and a test:
- **Script file names** (Copilot, office.net): Chromium and Firefox get different versions of the same script, like `unauth-mcm-faq-48dfb92981.js`, and the name then shows up in other requests. File names are now left out everywhere.
- **Headers of static files** (Copilot): a CDN gives everyone the same cached image or font, `x-ms-request-id` included. For scripts, styles, images, fonts and media, only the cookies they set count.
- **Cached answers** (Perplexity, eppo.cloud): an A/B-testing config was served from a cache (`hits: 56`), so both Chromium windows got the same `x-cloud-trace-context`. Answers with `Age` or a cache hit count only for their cookies.
- **File names inside answers** (Perplexity, google.com): `google-logo_40` was an image name in Google's sign-in config, which only Chromium loads.

Final result after these rules:
- **Copilot** (53/53/53 requests): no ghost ID. 1 possible ghost ID at clarity.ms, checked by hand: `Request-Context: appId=cid-v1:a449a586-...`, the ID of Microsoft's server application, the same for everyone. Copilot itself receives the screen size (1280x720 in Chromium, 1366x768 in Firefox).
- **Perplexity** (1,517/1,579/574 requests): no ghost ID, 13,100 one-time IDs. Perplexity itself receives the screen size (seen in the Firefox visit).
- `which_detail.py` had no ghost IDs left to explain on either chatbot. On the demo site it correctly says both demo IDs are built from screen size and time zone.

## What this means
- None of the three chatbots showed a ghost ID, neither from outside companies nor from themselves, also with the stricter checks and five visits per chatbot.
- Copilot and Perplexity receive the screen size, ChatGPT the time zone: raw ingredients of a fingerprint go to the chatbots themselves, but no lasting ID based on them was visible.
- All three read typical fingerprinting features in a fresh window: Clarity on Copilot, the chatbot's own scripts on Perplexity and ChatGPT.
- The tool can find ghost IDs that are sent or come back readable (proof test), and strongly flags a real commercial fingerprinter, but it cannot read an ID that is encrypted.
- Most work went into false alarms: on real sites, things that look like ghost IDs are mostly browser-specific file versions and caches. Each one found became a rule with a test.
- Gemini still needs a run on my laptop (its EU cookie screen needs a person).
