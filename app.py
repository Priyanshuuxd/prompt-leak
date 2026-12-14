"""The page. It only reads files (data/runs/*.json, data/hand_check.csv) and computes nothing.
Each run file is written by snapshot.py; values are cut to 4 characters, so no cookie is stored."""
import html
import json
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).parent
DATA = HERE / "data"
RUNS = DATA / "runs"
REPO = "https://github.com/Priyanshuuxd/prompt-leak"
WINDOWS = "ABCDE"
WINDOW_NAMES = {"A": "Chrome", "B": "Chrome again", "C": "Firefox", "D": "other screen", "E": "New York time"}
ORDER = ["ChatGPT", "Copilot", "Perplexity", "Meta AI", "Gemini"]

FOG, PAPER, INK, MUTED, LINE = "#E8ECF1", "#F7F9FB", "#0E1A2B", "#56667A", "#C9D2DC"
GHOST, SAME, FORGOT = "#E2552D", "#C98A1B", "#AEB8C4"

st.set_page_config(page_title="Ghost ID", page_icon="👻", layout="wide")
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&family=Public+Sans:wght@400;500;600;700&display=swap');
.stApp {{ background:{FOG}; color:{INK}; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ max-width: 1180px; padding-top: 2rem; }}
html, body, .stApp, p, li, label, .stMarkdown {{ font-family: 'Public Sans', sans-serif; }}
.d {{ font-family:'Archivo',sans-serif; font-stretch:75%; letter-spacing:-0.01em; color:{INK}; }}
.hero h1 {{ font-family:'Archivo',sans-serif; font-stretch:75%; font-size:clamp(2.4rem,5vw,4.2rem); font-weight:850;
           line-height:0.98; margin:0 0 1.2rem 0; max-width:17ch; color:{INK}; }}
.sec {{ font-family:'Archivo',sans-serif; font-stretch:75%; font-weight:800; font-size:2rem; margin:2.8rem 0 0.8rem 0; color:{INK}; }}
.legend {{ display:flex; gap:22px; flex-wrap:wrap; font-size:0.95rem; color:{INK}; margin:0.4rem 0 1rem 0; }}
.legend span {{ display:inline-flex; align-items:center; gap:8px; }}
.row {{ display:grid; grid-template-columns: 11rem 1fr 9rem; gap:18px; align-items:center; background:{PAPER};
        border:1px solid {LINE}; border-radius:6px; padding:14px 18px; margin-bottom:10px; }}
.row h3 {{ font-family:'Archivo',sans-serif; font-stretch:75%; font-weight:800; font-size:1.5rem; margin:0; color:{INK}; }}
.row .where {{ color:{MUTED}; font-size:0.8rem; margin-top:2px; }}
.num {{ font-family:'Archivo',sans-serif; font-stretch:62%; font-weight:900; font-size:3.4rem; line-height:0.9; text-align:right; }}
.num small {{ display:block; font-family:'Public Sans',sans-serif; font-size:0.78rem; font-weight:600; color:{MUTED}; }}
.blocked {{ color:{INK}; font-size:0.95rem; }}
.cards {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; }}
.card {{ background:{PAPER}; border:1px solid {LINE}; border-radius:6px; padding:16px; }}
.card h4 {{ font-family:'Archivo',sans-serif; font-stretch:75%; font-weight:800; font-size:1.25rem; margin:10px 0 6px 0; color:{INK}; }}
.card p {{ font-size:0.88rem; margin:0 0 8px 0; color:{INK}; }}
.card .test {{ color:{MUTED}; font-size:0.82rem; border-top:1px solid {LINE}; padding-top:8px; margin:0; }}
.badges {{ display:flex; gap:8px; flex-wrap:wrap; }}
.badge {{ font-weight:700; font-size:0.85rem; padding:6px 12px; border-radius:4px; }}
.yes {{ background:#D5EEEA; color:#1E8C7E; }} .no {{ background:#FADBD2; color:{GHOST}; }} .partly {{ background:#E4E8EE; color:{MUTED}; }}
@media (max-width: 900px) {{ .cards {{ grid-template-columns:1fr 1fr; }} .row {{ grid-template-columns:1fr; }} .num {{ text-align:left; }} }}
</style>""", unsafe_allow_html=True)


def show(markup):
    st.markdown(markup, unsafe_allow_html=True)


def dot(color, hollow=False, r=5):
    fill, stroke = ("none", color) if hollow else (color, color)
    return f'<svg width="{2*r+4}" height="{2*r+4}"><circle cx="{r+2}" cy="{r+2}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/></svg>'


def kind(item):
    if item["verdict"] == "ghost ID":
        return "candidate"
    if item["verdict"] in ("setting", "possible ghost ID"):
        return "same"
    return "forgot"


# ---------- data ----------
runs = {}
for path in sorted(RUNS.glob("*.json")):
    run = json.loads(path.read_text(encoding="utf-8"))
    runs.setdefault(run["name"].split(" (")[0], []).append(run)
names = [n for n in ORDER if n in runs] + sorted(n for n in runs if n not in ORDER)


def dot_field(run, width=640):
    """One dot per ID. Grey: forgot you. Amber: the same in every window. Orange ring: a ghost ID candidate."""
    counts = run.get("counts", {})
    groups = [("candidate", counts.get("ghost ID", 0), GHOST, True),
              ("same", counts.get("setting", 0) + counts.get("possible ghost ID", 0), SAME, False),
              ("forgot", counts.get("one-time ID", 0), FORGOT, False)]
    step, per_row, cap = 11, width // 11, {"candidate": 60, "same": 60, "forgot": 120}
    x = y = 0
    parts = []
    for label, count, color, hollow in groups:
        drawn = min(count, cap[label])
        for _ in range(drawn):
            if x >= per_row:
                x, y = 0, y + 1
            cx, cy = 6 + x * step, 6 + y * step
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="4" fill="{"none" if hollow else color}" stroke="{color}" stroke-width="1.6"/>')
            x += 1
        if count > drawn:
            if x >= per_row - 6:
                x, y = 0, y + 1
            parts.append(f'<text x="{6 + x * step}" y="{10 + y * step}" font-size="11" font-weight="700" fill="{color}" '
                         f'font-family="Public Sans, sans-serif">+{count - drawn:,}</text>')
            x += 7
        if drawn:
            x, y = 0, y + 1  # each colour starts a new line
    height = 6 + y * step
    return f'<svg width="100%" viewBox="0 0 {width} {max(height, 14)}" preserveAspectRatio="xMinYMin meet">{"".join(parts)}</svg>'


def threads(run, limit=12):
    """Every ID seen in more than one window, as a thread across the five windows."""
    rows = [i for i in run["ids"] if i["verdict"] != "one-time ID" and sum(c != "-" for c in i["pattern"]) > 1]
    rows.sort(key=lambda i: ({"candidate": 0, "same": 1}.get(kind(i), 2), i["site"]))
    rows = rows[:limit]
    left, col, top, rh = 250, 90, 54, 26
    width, height = left + col * 5 + 90, top + rh * max(len(rows), 1) + 10
    out = [f'<svg width="100%" viewBox="0 0 {width} {height}" font-family="Public Sans, sans-serif">']
    for n, w in enumerate(WINDOWS):
        cx = left + col * n + col // 2
        out.append(f'<rect x="{cx-16}" y="6" width="32" height="22" rx="3" fill="{PAPER}" stroke="{INK}" stroke-width="1.4"/>'
                   f'<line x1="{cx-16}" y1="12" x2="{cx+16}" y2="12" stroke="{INK}" stroke-width="1.2"/>'
                   f'<text x="{cx}" y="25" text-anchor="middle" font-size="10" font-weight="700" fill="{INK}">{w}</text>'
                   f'<text x="{cx}" y="44" text-anchor="middle" font-size="10" fill="{MUTED}">{WINDOW_NAMES[w]}</text>'
                   f'<line x1="{cx}" y1="{top-4}" x2="{cx}" y2="{height-4}" stroke="{LINE}" stroke-dasharray="2 4"/>')
    for r, item in enumerate(rows):
        y = top + rh * r + rh // 2
        color = {"candidate": GHOST, "same": SAME}.get(kind(item), FORGOT)
        seen = [n for n, c in enumerate(item["pattern"]) if c != "-"]
        label = html.escape(f'{item["site"]}, {item["where"]}')[:38]
        out.append(f'<text x="0" y="{y+4}" font-size="11.5" fill="{INK}">{label}</text>')
        for a, b in zip(seen, seen[1:]):
            out.append(f'<line x1="{left+col*a+col//2}" y1="{y}" x2="{left+col*b+col//2}" y2="{y}" stroke="{color}" stroke-width="3" opacity="0.85"/>')
        for n in range(5):
            cx = left + col * n + col // 2
            if n in seen:
                out.append(f'<circle cx="{cx}" cy="{y}" r="6" fill="{color}"/>')
            else:
                out.append(f'<circle cx="{cx}" cy="{y}" r="5" fill="{PAPER}" stroke="{LINE}" stroke-width="1.5"/>')
        out.append(f'<text x="{left+col*5+6}" y="{y+4}" font-size="11" fill="{MUTED}">{html.escape(item["value"])}</text>')
    if not rows:
        out.append(f'<text x="0" y="{top+16}" font-size="13" fill="{MUTED}">No ID appeared in more than one window.</text>')
    out.append("</svg>")
    return "".join(out), len([i for i in run["ids"] if i["verdict"] != "one-time ID" and sum(c != "-" for c in i["pattern"]) > 1])


def day(date):
    try:
        return pd.Timestamp(date).strftime("%-d %b")
    except ValueError:
        return date


# ---------- hero ----------
def method_picture():
    w, col = 860, 150
    out = [f'<svg width="100%" viewBox="0 0 {w} 178" font-family="Public Sans, sans-serif">']
    for n, win in enumerate(WINDOWS):
        x = 30 + n * col
        out.append(f'<rect x="{x}" y="20" width="110" height="74" rx="5" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>'
                   f'<line x1="{x}" y1="34" x2="{x+110}" y2="34" stroke="{INK}" stroke-width="1.5"/>'
                   f'<text x="{x+55}" y="72" text-anchor="middle" font-size="26" font-weight="800" fill="{INK}" '
                   f'font-family="Archivo, sans-serif">{win}</text>'
                   f'<text x="{x+55}" y="116" text-anchor="middle" font-size="13" fill="{MUTED}">{WINDOW_NAMES[win]}</text>')
    out.append(f'<path d="M85 124 C 85 168, 235 168, 235 124" fill="none" stroke="{GHOST}" stroke-width="4"/>'
               f'<text x="160" y="176" text-anchor="middle" font-size="12.5" font-weight="700" fill="{GHOST}">same code = recognised</text>'
                              f'<text x="0" y="12" font-size="12" fill="{MUTED}">five brand-new windows, no cookies, one after another</text>')
    out.append("</svg>")
    return "".join(out)


show('<div class="hero"><h1>Does a chatbot recognise me after I clear my cookies?</h1></div>')
show(method_picture())
show(f"""<div class="legend">
<span>{dot(FORGOT)} forgot you: new code in every window</span>
<span>{dot(SAME)} same in every window: a fixed code, or tied to your network</span>
<span>{dot(GHOST, hollow=True)} ghost ID candidate: same in A and B, gone in Firefox</span>
<span>{dot(GHOST)} confirmed by hand</span></div>""")

# ---------- five chatbots ----------
show('<div class="sec">Five chatbots, run today</div>')
for name in names:
    for run in runs[name]:
        where = run.get("network") or "cloud computer, USA"
        if run.get("blocked"):
            show(f'<div class="row"><div><h3>{html.escape(run["name"])}</h3><div class="where">{where}, {day(run["date"])}</div></div>'
                 f'<div class="blocked"><b>Stopped by a robot check.</b> {html.escape(run["blocked"])}</div>'
                 f'<div class="num" style="color:{MUTED}">?<small>not measured</small></div></div>')
            continue
        candidates = run["counts"].get("ghost ID", 0)
        show(f'<div class="row"><div><h3>{html.escape(run["name"])}</h3><div class="where">{where}, {day(run["date"])}<br>'
             f'{sum(run["requests"].values()):,} requests in 5 windows</div></div>'
             f'<div>{dot_field(run)}</div>'
             f'<div class="num" style="color:{GHOST if candidates else INK}">{candidates:,}<small>ghost ID candidates</small></div></div>')

# ---------- one chatbot up close ----------
show('<div class="sec">Follow the codes across the windows</div>')
measured = [r for n in names for r in runs[n] if not r.get("blocked")]
if measured:
    pick = st.radio("Chatbot", [r["name"] for r in measured], horizontal=True, label_visibility="collapsed")
    run = next(r for r in measured if r["name"] == pick)
    picture, total = threads(run)
    show(f'<div style="background:{PAPER};border:1px solid {LINE};border-radius:6px;padding:16px 18px">{picture}</div>')
    if total > 12:
        st.caption(f"Showing 12 of {total} codes that appeared in more than one window, candidates first.")
    with st.expander("Every code of this run as a table"):
        st.dataframe(pd.DataFrame(run["ids"]), width='stretch', hide_index=True)

# ---------- where it hides ----------
ICONS = {
    "net": f'<svg width="56" height="36"><circle cx="10" cy="18" r="7" fill="{INK}"/><circle cx="46" cy="8" r="6" fill="none" stroke="{INK}" stroke-width="2"/><circle cx="46" cy="28" r="6" fill="none" stroke="{INK}" stroke-width="2"/><line x1="16" y1="15" x2="40" y2="9" stroke="{SAME}" stroke-width="2.5"/><line x1="16" y1="21" x2="40" y2="27" stroke="{SAME}" stroke-width="2.5"/></svg>',
    "home": f'<svg width="56" height="36"><rect x="2" y="6" width="22" height="24" rx="3" fill="none" stroke="{INK}" stroke-width="2"/><rect x="34" y="6" width="20" height="24" rx="2" fill="{INK}"/><path d="M24 18 L34 18" stroke="{GHOST}" stroke-width="3"/></svg>',
    "server": f'<svg width="56" height="36"><rect x="12" y="2" width="32" height="14" rx="2" fill="{INK}"/><rect x="12" y="20" width="32" height="14" rx="2" fill="{INK}"/><circle cx="38" cy="9" r="2.5" fill="{GHOST}"/><circle cx="38" cy="27" r="2.5" fill="{GHOST}"/></svg>',
    "meta": f'<svg width="56" height="36"><circle cx="14" cy="18" r="11" fill="none" stroke="{INK}" stroke-width="2"/><circle cx="42" cy="18" r="11" fill="none" stroke="{INK}" stroke-width="2"/><path d="M25 18 L31 18" stroke="{GHOST}" stroke-width="3"/></svg>',
}
show('<div class="sec">Where the ghost ID can still hide</div>')
show(f"""<div class="cards">
<div class="card">{ICONS["home"]}<h4>Sent to the chatbot itself</h4>
<p>Until today the tool only read what went to outside companies. A chatbot's own script can build a device code and send it home.</p>
<p class="test">Now read with --first-party. The orange rings above are what it found: candidates, still to check by hand.</p></div>
<div class="card">{ICONS["net"]}<h4>Your internet address</h4>
<p>All five windows used the same connection. A code tied to it looks the same even in Firefox, so it lands in the amber pile.</p>
<p class="test">Test: same chatbot from my laptop in Siegen. An amber code that changes there was tied to the network.</p></div>
<div class="card">{ICONS["server"]}<h4>Inside their server</h4>
<p>A server can compute the code from raw details and never send it back. Then nothing on the wire shows it, only its effect.</p>
<p class="test">Test: use up the free messages, clear cookies, open a new window. If the limit stays, it knew me.</p></div>
<div class="card">{ICONS["meta"]}<h4>Meta's account check</h4>
<p>meta.ai redirected through instagram.com and facebook.com before it loaded. That is how Meta checks if you are logged in there.</p>
<p class="test">Test: log in to Instagram, then open meta.ai logged out, and see if it greets me.</p></div>
</div>""")

# ---------- proof and hand check ----------
show('<div class="sec">Can the tool catch one at all?</div>')
show(f"""<div class="cards" style="grid-template-columns:1fr 1fr">
<div class="card"><h4>My fake chatbot with planted ghost IDs</h4><div class="d" style="font-size:2.6rem;font-weight:850">2 of 2 found</div>
<p>One sent by the browser, one sent back by the server.</p></div>
<div class="card"><h4>fingerprint.com, a real fingerprinting company</h4><div class="d" style="font-size:2.6rem;font-weight:850">Flagged</div>
<p>Same code in both Chrome windows, but its ID travels encrypted, so the value itself stays hidden.</p></div></div>""")

if (DATA / "hand_check.csv").exists():
    check = pd.read_csv(DATA / "hand_check.csv")
    style = {"yes": "yes", "no": "no"}
    matches = (check["match"].str.lower() == "yes").sum()
    show(f'<div class="sec">Checked by hand: {matches} of {len(check)} match</div>')
    show('<div class="badges">' + "".join(
        f'<span class="badge {style.get(str(m).lower(), "partly")}" title="{html.escape(str(r))}">'
        f'{html.escape(str(o).split(":")[0])}: {html.escape(str(m))}</span>'
        for o, m, r in zip(check["observation"], check["match"], check["what_I_found_by_hand"])) + "</div>")
    with st.expander("What I found by hand"):
        st.dataframe(check, width='stretch', hide_index=True)

st.markdown(f"[Code and every run on GitHub]({REPO}) | [How the data was collected]({REPO}/blob/main/data/HOW_COLLECTED.md) "
            f"| [What broke on real data]({REPO}/issues/1)")
