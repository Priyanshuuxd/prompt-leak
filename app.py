"""The page. It only reads files (output/, data/chatbot_summary.csv, data/hand_check.csv) and computes nothing."""
import html
import json
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).parent
OUTPUT = HERE / "output"
DATA = HERE / "data"
REPO = "https://github.com/Priyanshuuxd/prompt-leak"

st.set_page_config(page_title="Ghost ID", page_icon="👻", layout="wide")

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&family=Public+Sans:wght@400;500;600&display=swap');
:root { --fog:#E8ECF1; --paper:#F7F9FB; --ink:#0E1A2B; --muted:#56667A; --line:#C9D2DC;
        --ghost:#E2552D; --clear:#1E8C7E; }
.stApp { background: var(--fog); color: var(--ink); }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1180px; padding-top: 2.2rem; }
html, body, .stApp, p, li, label, .stMarkdown, [data-testid="stCaptionContainer"] {
  font-family: 'Public Sans', sans-serif; }
h1, h2, h3, .g-display { font-family: 'Archivo', sans-serif; font-stretch: 75%; letter-spacing: -0.01em; color: var(--ink); }
.g-hero h1 { font-size: clamp(2.6rem, 5.4vw, 4.6rem); font-weight: 850; line-height: 0.98; margin: 0 0 1rem 0; max-width: 16ch; }
.g-hero p { font-size: 1.15rem; color: var(--muted); max-width: 62ch; margin: 0; }
.g-hero .g-answer { color: var(--ink); font-size: 1.35rem; font-weight: 600; margin: 1.4rem 0 0.4rem 0; max-width: 60ch; }
.g-board { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin: 2.2rem 0 0.6rem 0; }
.g-card { background: var(--paper); border: 1px solid var(--line); border-radius: 6px; padding: 18px 18px 16px 18px; }
.g-card h3 { font-size: 1.35rem; font-weight: 800; margin: 0; }
.g-when { color: var(--muted); font-size: 0.85rem; margin: 2px 0 6px 0; }
.g-zero { font-family: 'Archivo', sans-serif; font-stretch: 62%; font-weight: 900; font-size: 7.2rem; line-height: 0.9;
          color: transparent; -webkit-text-stroke: 2px var(--ink); margin: 4px 0 0 -4px; }
.g-zero.g-found { color: var(--ghost); -webkit-text-stroke: 0; }
.g-zero-label { font-size: 0.95rem; font-weight: 600; margin-bottom: 12px; }
.g-row { border-top: 1px solid var(--line); padding: 8px 0 6px 0; font-size: 0.92rem; }
.g-row b { display: block; font-weight: 600; color: var(--muted); font-size: 0.8rem; margin-bottom: 2px; }
.g-note { color: var(--muted); font-size: 0.82rem; margin-top: 6px; }
.g-section { font-family: 'Archivo', sans-serif; font-stretch: 75%; font-weight: 800; font-size: 2rem; margin: 2.6rem 0 0.2rem 0; }
.g-lead { color: var(--muted); margin: 0 0 1rem 0; max-width: 70ch; }
.g-proof { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.g-big { font-family: 'Archivo', sans-serif; font-stretch: 75%; font-weight: 850; font-size: 2.6rem; line-height: 1; margin: 6px 0; }
.g-check { display: grid; grid-template-columns: 7.5rem 1fr; gap: 14px; background: var(--paper);
           border: 1px solid var(--line); border-radius: 6px; padding: 12px 16px; margin-bottom: 8px; }
.g-badge { font-weight: 700; font-size: 0.9rem; padding: 4px 10px; border-radius: 4px; height: fit-content; text-align: center; }
.g-yes { background: #D5EEEA; color: var(--clear); }
.g-no { background: #FADBD2; color: var(--ghost); }
.g-partly { background: #E4E8EE; color: var(--muted); }
.g-check p { margin: 0 0 4px 0; font-size: 0.92rem; }
.g-check .g-obs { font-weight: 600; font-size: 1rem; }
[data-testid="stMetric"] { background: var(--paper); border: 1px solid var(--line); border-radius: 6px; padding: 10px 14px; }
[data-testid="stMetricValue"] { font-family: 'Archivo', sans-serif; font-stretch: 75%; font-weight: 800; }
a { color: var(--ink); }
@media (max-width: 900px) { .g-board { grid-template-columns: 1fr 1fr; } .g-proof { grid-template-columns: 1fr; } }
@media (max-width: 560px) { .g-board { grid-template-columns: 1fr; } .g-check { grid-template-columns: 1fr; } }
</style>
"""
st.markdown(STYLE, unsafe_allow_html=True)
e = html.escape


def show(markup):
    st.markdown(markup, unsafe_allow_html=True)


# 1. The question and the short answer
summary = pd.read_csv(DATA / "chatbot_summary.csv") if (DATA / "chatbot_summary.csv").exists() else None
if summary is not None:
    found = int(summary["ghost_ids"].sum())
    answer = (f"{len(summary)} chatbots, {found} ghost {'ID' if found == 1 else 'IDs'}. "
              f"But every one of them reads or receives details of your device in a brand-new window.")
else:
    answer = ""
show(f"""<div class="g-hero"><h1>Does a chatbot recognise me after I clear my cookies?</h1>
<p>Each chatbot is opened as a stranger in fresh browsers: twice in Chrome, once in Firefox, once with another
screen size and once with another time zone. A code that follows the device, not the cookies, is a ghost ID.</p>
<p class="g-answer">{e(answer)}</p></div>""")

# 2. The board: one card per chatbot
if summary is not None:
    cards = []
    for row in summary.itertuples():
        count = int(row.ghost_ids)
        cards.append(f"""<div class="g-card"><h3>{e(row.name)}</h3>
<div class="g-when">{e(row.chatbot)}, {e(str(row.last_run))}, {int(row.visits)} fresh visits</div>
<div class="g-zero{' g-found' if count else ''}">{count}</div>
<div class="g-zero-label">ghost {'ID' if count == 1 else 'IDs'}</div>
<div class="g-row"><b>Reads in a fresh window</b>{e(row.reads)}</div>
<div class="g-row"><b>Receives itself</b>{e(row.receives)}</div>
<div class="g-row"><b>Outside companies</b>{e(row.outside)}</div>
{f'<div class="g-note">{e(row.note)}</div>' if isinstance(row.note, str) else ''}</div>""")
    show(f'<div class="g-board">{"".join(cards)}</div>')

# 3. Proof that the tool can see a ghost ID at all
show("""<div class="g-section">Can the tool catch a ghost ID at all?</div>
<p class="g-lead">"No ghost ID" only means something if the tool finds one where it exists. Two checks:</p>
<div class="g-proof">
<div class="g-card"><h3>Demo chatbot with known trackers</h3><div class="g-big">2 of 2 found</div>
<div class="g-row">One tracker builds the code in the browser, one on its server from raw details. The first version
of the tool found only 1 of 2; with the checks for codes that come back and details that leave, it finds both.
This runs as an automatic test.</div></div>
<div class="g-card"><h3>fingerprint.com, a real fingerprinting company</h3><div class="g-big">Flagged</div>
<div class="g-row">12 fingerprinting features, the most of any site, and codes that came back the same in every
visit. Its exact visitor ID travels encrypted, so the tool sees the company, not the ID.</div></div>
</div>""")

# 4. The latest run in detail
if (OUTPUT / "result.csv").exists():
    table = pd.read_csv(OUTPUT / "result.csv")
    about = json.loads((OUTPUT / "about.json").read_text(encoding="utf-8"))
    ghost_sites = about["ghost_sites"]
    possible_sites = about.get("possible_ghost_sites", [])
    detail_sites = about.get("device_detail_sites", [])
    if "where" not in table.columns:  # results made by an older version
        table.insert(4, "where", "sent")
    label = "sample data" if about["sample"] else about["chatbot"]
    show(f'<div class="g-section">Latest run: {e(label)}</div>')
    if ghost_sites:
        st.error(f"Yes. {len(ghost_sites)} {'site' if len(ghost_sites) == 1 else 'sites'} recognised this computer "
                 f"in a brand-new private window: {', '.join(ghost_sites)}.")
    else:
        st.success("No. No site sent or gave back the same ID twice from fresh private windows.")
    if detail_sites:
        st.info(f"Raw device details (screen or window size, time zone, languages or graphics card) were sent to: "
                f"{', '.join(detail_sites)}. A server can build a ghost ID from these without it ever showing.")
    if possible_sites:
        st.warning(f"Check by hand: {', '.join(possible_sites)} sent the same ID in both browsers "
                   "and its scripts used fingerprinting features.")
    cols = st.columns(5)
    for col, (name, verdict) in zip(cols, [("Ghost IDs", "ghost ID"), ("Possible", "possible ghost ID"),
                                           ("Device details", "device details sent"),
                                           ("One-time IDs", "one-time ID"), ("Settings", "setting")]):
        col.metric(name, int((table["verdict"] == verdict).sum()))
    left, right = st.columns(2)
    only_ghosts = left.checkbox("Show only ghost IDs and device details", value=True)
    site = right.selectbox("Company", ["All"] + sorted(table["site"].unique()))
    shown = table
    if only_ghosts:
        shown = shown[shown["verdict"].isin(["ghost ID", "possible ghost ID", "device details sent"])]
    if site != "All":
        shown = shown[shown["site"] == site]
    st.dataframe(shown, hide_index=True, width="stretch")
    st.caption("Ghost ID = the same value in visit A and visit B (two fresh Chromium windows) but a different "
               "one in visit C (Firefox). Possible ghost ID = the same in all three, from a company whose scripts "
               "used 3 or more fingerprinting features. One-time ID = changes every visit. Setting = the same for "
               "everyone. Where: sent = the browser sent it; came back = a server gave it back; device details "
               "sent = this device's own screen or window size, time zone, languages or graphics card were sent.")
    if (OUTPUT / "which_detail.csv").exists():
        detail = pd.read_csv(OUTPUT / "which_detail.csv")
        if len(detail):
            st.markdown("**What is each ghost ID built from?**")
            st.dataframe(detail, hide_index=True, width="stretch")
    requests = about["requests"]
    st.caption(f"Data: network logs of {about['chatbot']}, visit A {requests['A']} requests, "
               f"visit B {requests['B']}, visit C {requests['C']}. "
               + ("Fingerprinting features were watched in every visit." if about.get("feature_logs")
                  else "No fingerprinting-feature lists, so no possible ghost IDs."))
    if about["sample"]:
        st.warning("This is made-up sample data (chat.example is not a real chatbot).")
else:
    st.info("No result yet. Run python backend.py first, then reload this page.")

# 5. The hand check
if (DATA / "hand_check.csv").exists():
    check = pd.read_csv(DATA / "hand_check.csv")
    verdicts = check["match"].str.split(":").str[0].str.split(",").str[0].str.strip().str.lower()
    matched = int((verdicts == "yes").sum())
    show(f"""<div class="g-section">Checked by hand: {matched} of {len(check)} match</div>
<p class="g-lead">Five observations from the automatic run, compared with what my own browser did on the same site.
A mismatch shows where the tool needed a fix.</p>""")
    rows = []
    for (_, row), verdict in zip(check.iterrows(), verdicts):
        kind, word = {"yes": ("g-yes", "match"), "no": ("g-no", "mismatch")}.get(verdict, ("g-partly", "partly"))
        rows.append(f"""<div class="g-check"><div class="g-badge {kind}">{word}</div><div>
<p class="g-obs">{e(row['observation'])}</p>
<p><b>Tool:</b> {e(row['what_the_tool_recorded'])}</p>
<p><b>By hand:</b> {e(row['what_I_found_by_hand'])}</p>
<p><b>Result:</b> {e(row['match'])}</p></div></div>""")
    show("".join(rows))

show(f"""<p class="g-lead" style="margin-top:2rem">Every run and what it taught: <a href="{REPO}/blob/main/RUNS.md">RUNS.md</a>.
What broke on real data: <a href="{REPO}/issues/1">issue #1</a>. How the data was collected:
<a href="{REPO}/blob/main/data/HOW_COLLECTED.md">HOW_COLLECTED.md</a>.</p>""")
