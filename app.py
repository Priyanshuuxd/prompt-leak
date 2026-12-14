"""The page. It only reads files (data/runs/*.json, data/hand_check.csv) and computes nothing heavy.
Each run file is written by snapshot.py; values are cut to 4 characters, so no cookie is stored."""
import html
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

HERE = Path(__file__).parent
DATA = HERE / "data"
RUNS = DATA / "runs"
REPO = "https://github.com/Priyanshuuxd/prompt-leak"
WINDOWS = "ABCDE"
WIN = {"A": "Chrome", "B": "Chrome again", "C": "Firefox", "D": "big screen", "E": "New York time"}
ORDER = ["ChatGPT", "Copilot", "Perplexity", "Meta AI", "Gemini"]

FOG, PAPER, INK, MUTED, LINE = "#E8ECF1", "#F7F9FB", "#0E1A2B", "#56667A", "#C9D2DC"
STRONG, WEAK, SAME, FORGOT = "#E2552D", "#F3B19C", "#C98A1B", "#B7C1CC"
CLASSES = ["strong suspect", "weak suspect", "same everywhere", "forgot you"]
COLORS = [STRONG, WEAK, SAME, FORGOT]
STRONG_PATTERN = "AB-DE"  # follows the device through a new screen and a new time zone, but not into Firefox

st.set_page_config(page_title="Ghost ID", page_icon="👻", layout="wide")
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&family=Public+Sans:wght@400;500;600;700&display=swap');
.stApp {{ background:{FOG}; color:{INK}; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ max-width: 1240px; padding-top: 1.6rem; }}
html, body, .stApp, p, li, label, .stMarkdown {{ font-family: 'Public Sans', sans-serif; }}
.top {{ display:flex; justify-content:space-between; align-items:flex-end; gap:24px; flex-wrap:wrap; margin-bottom:18px; }}
.top h1 {{ font-family:'Archivo',sans-serif; font-stretch:75%; font-weight:850; font-size:clamp(2rem,4vw,3.3rem);
          line-height:1; margin:0; color:{INK}; max-width:18ch; }}
.q {{ font-family:'Archivo',sans-serif; font-stretch:75%; font-weight:800; font-size:1.55rem; margin:2.2rem 0 0.5rem 0; color:{INK}; }}
.tile {{ background:{PAPER}; border:1px solid {LINE}; border-radius:8px; padding:14px 16px 12px 16px; height:100%; }}
.tile.hot {{ border-color:{STRONG}; box-shadow: inset 0 4px 0 {STRONG}; }}
.tile h3 {{ font-family:'Archivo',sans-serif; font-stretch:75%; font-weight:800; font-size:1.3rem; margin:0; color:{INK}; padding:0; }}
.tile .big {{ font-family:'Archivo',sans-serif; font-stretch:62%; font-weight:900; font-size:4.6rem; line-height:0.95; margin:6px 0 0 0; }}
.tile .lbl {{ font-size:0.8rem; font-weight:700; color:{MUTED}; margin-bottom:8px; }}
.tile .src {{ font-size:0.72rem; color:{MUTED}; margin-top:4px; }}
.legend {{ display:flex; gap:18px; flex-wrap:wrap; font-size:0.85rem; color:{INK}; margin:4px 0 6px 0; }}
.legend i {{ display:inline-block; width:12px; height:12px; border-radius:3px; margin-right:6px; vertical-align:-1px; }}
.hide {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; }}
.hide div {{ background:{PAPER}; border:1px solid {LINE}; border-radius:8px; padding:14px; font-size:0.86rem; }}
.hide b {{ display:block; font-family:'Archivo',sans-serif; font-stretch:75%; font-size:1.15rem; margin:8px 0 4px 0; }}
.hide span {{ display:block; color:{MUTED}; font-size:0.78rem; margin-top:4px; }}
.stat {{ background:{PAPER}; border:1px solid {LINE}; border-radius:8px; padding:14px 16px; }}
.stat .big {{ font-family:'Archivo',sans-serif; font-stretch:75%; font-weight:850; font-size:2.4rem; line-height:1; }}
.stat p {{ margin:4px 0 0 0; font-size:0.85rem; color:{MUTED}; }}
.two {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; margin:8px 0 0 0; }}
.panel {{ background:{PAPER}; border:1px solid {LINE}; border-radius:8px; padding:12px 16px; position:relative; }}
.panel.hotp {{ border-color:{STRONG}; }}
.panel p {{ margin:4px 0 0 0; font-size:0.95rem; color:{INK}; }}
.tag {{ display:inline-block; background:{INK}; color:{PAPER}; font-size:0.75rem; font-weight:700; padding:2px 10px; border-radius:20px; }}
.steps {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:10px; }}
.steps div {{ background:{PAPER}; border:1px solid {LINE}; border-radius:8px; padding:12px 14px; font-size:0.9rem; color:{INK}; }}
.steps .n {{ border:none; padding:0; background:none; font-family:'Archivo',sans-serif; font-stretch:62%; font-weight:900; font-size:2.4rem; line-height:1; color:{STRONG}; }}
.say {{ font-size:0.86rem; color:{INK}; margin:6px 0 2px 0; min-height:3.6em; }}
.answer {{ background:{INK}; color:{PAPER}; border-radius:8px; padding:20px 24px; }}
.answer .big {{ font-family:'Archivo',sans-serif; font-stretch:75%; font-weight:900; font-size:2.6rem; line-height:1; }}
.answer p {{ color:{PAPER}; font-size:1.05rem; margin:8px 0 0 0; max-width:75ch; }}
@media (max-width: 900px) {{ .two, .steps {{ grid-template-columns:1fr; }} }}
@media (max-width: 900px) {{ .hide {{ grid-template-columns:1fr 1fr; }} }}
</style>""", unsafe_allow_html=True)


def show(markup):
    st.markdown(markup, unsafe_allow_html=True)


def klass(item):
    if item["verdict"] == "one-time ID" or item["pattern"].count("-") >= 4:
        return "forgot you"
    if item["verdict"] == "ghost ID":
        return "strong suspect" if item["pattern"] == STRONG_PATTERN else "weak suspect"
    return "same everywhere"


def day(date):
    try:
        return pd.Timestamp(date).strftime("%-d %b")
    except ValueError:
        return date


# ---------- data ----------
runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(RUNS.glob("*.json"))]
base = lambda r: r["name"].split(" (")[0]
runs.sort(key=lambda r: (ORDER.index(base(r)) if base(r) in ORDER else 99, r["name"]))
measured = [r for r in runs if not r.get("blocked")]


def tally(run):
    counts = {c: 0 for c in CLASSES}
    for item in run["ids"]:
        counts[klass(item)] += 1
    counts["forgot you"] += max(run["counts"].get("one-time ID", 0) - sum(i["verdict"] == "one-time ID" for i in run["ids"]), 0)
    return counts


tallies = {r["name"]: tally(r) for r in measured}


def link_svg(run):
    """Five little windows; lit and joined where a strong suspect was seen."""
    pattern = STRONG_PATTERN if tallies.get(run["name"], {}).get("strong suspect") else ""
    out = ['<svg viewBox="0 0 190 46" width="100%">']
    xs = [6 + n * 37 for n in range(5)]
    for n, w in enumerate(WINDOWS):
        lit = bool(pattern) and pattern[n] != "-"
        out.append(f'<rect x="{xs[n]}" y="4" width="30" height="22" rx="3" fill="{STRONG if lit else PAPER}" '
                   f'stroke="{STRONG if lit else INK}" stroke-width="1.4"/>'
                   f'<text x="{xs[n]+15}" y="20" text-anchor="middle" font-size="11" font-weight="700" '
                   f'fill="{PAPER if lit else INK}" font-family="Public Sans">{w}</text>')
    if pattern:
        seen = [n for n, c in enumerate(pattern) if c != "-"]
        for a, b in zip(seen, seen[1:]):
            out.append(f'<path d="M{xs[a]+15} 28 Q {(xs[a]+xs[b])/2+15} {44 if b - a > 1 else 38} {xs[b]+15} 28" '
                       f'fill="none" stroke="{STRONG}" stroke-width="2"/>')
    out.append("</svg>")
    return "".join(out)


def say(run, t):
    if t["strong suspect"]:
        return (f'{t["strong suspect"]} code{"s" if t["strong suspect"] > 1 else ""} came back in every Chrome window '
                f'but not in Firefox. To check by hand.')
    return "No code followed the device. Every window was a new person to it."


# ---------- top ----------
strong_total = sum(t["strong suspect"] for t in tallies.values())
show(f"""<div class="top"><h1>Does a chatbot recognise me after I clear my cookies?</h1>
<div style="text-align:right"><div style="font-family:Archivo,sans-serif;font-stretch:62%;font-weight:900;font-size:3.6rem;line-height:1;color:{STRONG}">{strong_total}</div>
<div style="font-weight:700;color:{MUTED};font-size:0.85rem">strong suspects across {len(runs)} runs<br>0 confirmed yet</div></div></div>""")

# ---------- what is a ghost ID ----------
show(f"""<div class="two">
<div class="panel"><div class="tag">Normal</div>
<svg viewBox="0 0 420 92" width="100%" font-family="Public Sans">
<rect x="4" y="18" width="70" height="52" rx="6" fill="{PAPER}" stroke="{INK}" stroke-width="2"/><text x="39" y="50" text-anchor="middle" font-size="13" font-weight="700" fill="{INK}">You</text>
<rect x="96" y="30" width="62" height="28" rx="4" fill="{SAME}"/><text x="127" y="49" text-anchor="middle" font-size="12" font-weight="700" fill="{PAPER}">cookie</text>
<path d="M170 44 L214 44" stroke="{MUTED}" stroke-width="2" marker-end="url(#ar)"/>
<text x="250" y="40" font-size="13" fill="{INK}">delete cookies</text><text x="250" y="60" font-size="13" font-weight="800" fill="#1E8C7E">site forgets you</text>
<defs><marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 z" fill="{MUTED}"/></marker></defs></svg>
<p>A cookie is a name tag the site gives you. Delete it and you are a stranger again.</p></div>
<div class="panel hotp"><div class="tag" style="background:{STRONG}">Ghost ID</div>
<svg viewBox="0 0 420 92" width="100%" font-family="Public Sans">
<rect x="4" y="18" width="70" height="52" rx="6" fill="{PAPER}" stroke="{STRONG}" stroke-width="2"/><text x="39" y="40" text-anchor="middle" font-size="10" fill="{MUTED}">screen, GPU,</text><text x="39" y="54" text-anchor="middle" font-size="10" fill="{MUTED}">time zone...</text>
<rect x="96" y="30" width="62" height="28" rx="4" fill="{STRONG}"/><text x="127" y="49" text-anchor="middle" font-size="12" font-weight="700" fill="{PAPER}">x7Kq2Z</text>
<path d="M170 44 L214 44" stroke="{MUTED}" stroke-width="2" marker-end="url(#ar)"/>
<text x="250" y="40" font-size="13" fill="{INK}">delete cookies</text><text x="250" y="60" font-size="13" font-weight="800" fill="{STRONG}">still recognised</text></svg>
<p>A ghost ID is a code built from your device itself. Deleting cookies does not remove it.</p></div></div>""")

# ---------- how the test works ----------
show('<div class="q">How the test works</div>')
steps = [("Open", "the chatbot in a brand-new browser window. No cookies, no login."),
         ("Type", "\u201chello, what is the weather like today\u201d and wait."),
         ("Record", "every message the page sends and receives. Hundreds per visit."),
         ("Repeat", "5 times: Chrome, Chrome again, Firefox, a bigger screen, New York time."),
         ("Compare", "the codes. One that comes back in every Chrome window but not in Firefox follows the device.")]
show('<div class="steps">' + "".join(f'<div><div class="n">{i}</div><b>{a}</b> {b}</div>' for i, (a, b) in enumerate(steps, 1)) + "</div>")

show('<div class="q">What my 5 runs found</div>')
cols = st.columns(len(runs))
for col, run in zip(cols, runs):
    with col:
        where = run.get("network", "cloud, USA")
        if run.get("blocked"):
            show(f'<div class="tile"><h3>{html.escape(run["name"])}</h3><div class="big" style="color:{MUTED};font-size:2.6rem;padding:14px 0 10px 0">BLOCKED</div>'
                 f'<div class="lbl">blocked us as a robot</div>{link_svg(run)}'
                 f'<div class="say">Saw an automated browser and stopped it at a robot check. No result.</div>'
                 f'<div class="src">{where}, {day(run["date"])}</div></div>')
            continue
        t = tallies[run["name"]]
        hot = t["strong suspect"] > 0
        show(f'<div class="tile {"hot" if hot else ""}"><h3>{html.escape(run["name"])}</h3>'
             f'<div class="big" style="color:{STRONG if hot else INK}">{t["strong suspect"]}</div>'
             f'<div class="lbl">strong suspects</div>{link_svg(run)}'
             f'<div class="say">{say(run, t)}</div>'
             f'<div class="src">{where}, {day(run["date"])}<br>{sum(run["requests"].values()):,} requests, '
             f'{len(run["outside_sites"])} outside companies</div></div>')

boxes = "".join(
    f'<rect x="{20+n*70}" y="10" width="54" height="34" rx="4" fill="{STRONG if w != "C" else PAPER}" '
    f'stroke="{STRONG if w != "C" else INK}" stroke-width="1.6"/><text x="{47+n*70}" y="33" text-anchor="middle" '
    f'font-size="15" font-weight="800" fill="{PAPER if w != "C" else INK}">{w}</text><text x="{47+n*70}" y="62" '
    f'text-anchor="middle" font-size="11" fill="{MUTED}">{WIN[w]}</text>' for n, w in enumerate(WINDOWS))
show(f"""<div style="margin-top:14px;background:{PAPER};border:1px solid {LINE};border-radius:8px;padding:10px 14px">
<svg viewBox="0 0 1100 72" width="100%" font-family="Public Sans">{boxes}
<text x="390" y="24" font-size="15" font-weight="700" fill="{INK}">How to read it: 5 fresh windows, no cookies.</text>
<text x="390" y="46" font-size="14" fill="{INK}">A code that comes back in every Chrome window, even with a new screen and time zone,</text>
<text x="390" y="66" font-size="14" fill="{INK}">but not in Firefox, follows <tspan font-weight="800" fill="{STRONG}">the device</tspan>, not the cookies: a strong suspect.</text>
</svg></div>""")

# ---------- chart: what happened to every code ----------
show('<div class="q">What happened to every code the chatbot gave me?</div>')
show('<div class="legend">' + "".join(f'<span><i style="background:{c}"></i>{k}</span>' for k, c in zip(CLASSES, COLORS)) + "</div>")
frame = pd.DataFrame([{"chatbot": name, "class": k, "codes": v, "order": CLASSES.index(k)}
                      for name, t in tallies.items() for k, v in t.items()])
if not frame.empty:
    frame["share"] = frame["codes"] / frame.groupby("chatbot")["codes"].transform("sum")
    bars = alt.Chart(frame).mark_bar(height=26).encode(
        y=alt.Y("chatbot:N", sort=[r["name"] for r in measured], title=None,
                axis=alt.Axis(labelFontSize=14, labelFontWeight=700, labelColor=INK, labelLimit=200)),
        x=alt.X("codes:Q", stack="normalize", title=None, axis=alt.Axis(format="%", grid=False, labelColor=MUTED)),
        color=alt.Color("class:N", scale=alt.Scale(domain=CLASSES, range=COLORS), legend=None),
        order=alt.Order("order:Q"),
        tooltip=["chatbot", "class", alt.Tooltip("codes:Q", format=","), alt.Tooltip("share:Q", format=".1%")],
    ).properties(height=46 * len(tallies), background=PAPER).configure_view(stroke=None)
    st.altair_chart(bars, width="stretch")
    st.caption("Each bar is 100% of the codes one chatbot handed out. Grey is good: a fresh code every time.")

left, right = st.columns(2)
with left:
    show('<div class="q">Who else got my data?</div>')
    outside = pd.DataFrame([{"chatbot": r["name"], "outside companies": len(r["outside_sites"]),
                             "which": ", ".join(r["outside_sites"][:12])} for r in measured])
    if not outside.empty:
        chart = alt.Chart(outside).mark_bar(color=INK, cornerRadiusEnd=4, height=22).encode(
            y=alt.Y("chatbot:N", sort="-x", title=None,
                    axis=alt.Axis(labelFontSize=13, labelFontWeight=700, labelColor=INK, labelLimit=200)),
            x=alt.X("outside companies:Q", title="outside companies contacted",
                    axis=alt.Axis(grid=False, labelColor=MUTED, titleColor=MUTED, tickMinStep=1, format="d")),
            tooltip=["chatbot", "outside companies", "which"])
        text = chart.mark_text(align="left", dx=6, fontSize=13, fontWeight=700, color=INK).encode(text="outside companies:Q")
        st.altair_chart((chart + text).properties(height=230, background=PAPER).configure_view(stroke=None), width="stretch")
with right:
    show('<div class="q">Does every window get the same site?</div>')
    load = pd.DataFrame([{"chatbot": r["name"], "window": f"{w} {WIN[w]}", "requests": r["requests"].get(w, 0)}
                         for r in measured for w in WINDOWS])
    if not load.empty:
        load["vs A"] = load["requests"] / load.groupby("chatbot")["requests"].transform("first").clip(lower=1)
        heat = alt.Chart(load).mark_rect(cornerRadius=4).encode(
            x=alt.X("window:N", sort=[f"{w} {WIN[w]}" for w in WINDOWS], title=None,
                    axis=alt.Axis(labelAngle=0, labelColor=INK, labelFontSize=11, orient="top")),
            y=alt.Y("chatbot:N", sort=[r["name"] for r in measured], title=None,
                    axis=alt.Axis(labelFontSize=13, labelFontWeight=700, labelColor=INK, labelLimit=200)),
            color=alt.Color("vs A:Q", scale=alt.Scale(domain=[0.5, 1, 1.6], range=["#7FA6C9", "#EEF1F5", STRONG], clamp=True, interpolate="rgb"), legend=None),
            tooltip=["chatbot", "window", "requests", alt.Tooltip("vs A:Q", format=".0%")])
        label = heat.mark_text(fontSize=12, fontWeight=700).encode(text="requests:Q", color=alt.value(INK))
        st.altair_chart((heat + label).properties(height=230, background=PAPER).configure_view(stroke=None), width="stretch")
        st.caption("Messages per window. Orange: more than window A, blue: fewer. A different number means a different site.")

# ---------- evidence ----------
show('<div class="q">The evidence: each line is one code, followed across the 5 windows</div>')
if measured:
    best = max(range(len(measured)), key=lambda i: tallies[measured[i]["name"]]["strong suspect"])
    pick = st.radio("Chatbot", [r["name"] for r in measured], horizontal=True, label_visibility="collapsed", index=best)
    run = next(r for r in measured if r["name"] == pick)
    items = sorted((i for i in run["ids"] if klass(i) != "forgot you"), key=lambda i: (CLASSES.index(klass(i)), i["site"]))[:14]
    left_w, col, top, rh = 260, 96, 50, 28
    width, height = left_w + col * 5 + 110, top + rh * max(len(items), 1) + 8
    svg = [f'<svg width="100%" viewBox="0 0 {width} {height}" font-family="Public Sans">']
    for n, w in enumerate(WINDOWS):
        cx = left_w + col * n + col // 2
        svg.append(f'<rect x="{cx-18}" y="4" width="36" height="24" rx="3" fill="{PAPER}" stroke="{INK}" stroke-width="1.4"/>'
                   f'<text x="{cx}" y="21" text-anchor="middle" font-size="12" font-weight="800" fill="{INK}">{w}</text>'
                   f'<text x="{cx}" y="42" text-anchor="middle" font-size="10" fill="{MUTED}">{WIN[w]}</text>')
    for r, item in enumerate(items):
        y = top + rh * r + rh // 2
        color = COLORS[CLASSES.index(klass(item))]
        seen = [n for n, c in enumerate(item["pattern"]) if c != "-"]
        svg.append(f'<text x="0" y="{y+4}" font-size="12" fill="{INK}">{html.escape(item["site"])}</text>'
                   f'<text x="{left_w-12}" y="{y+4}" text-anchor="end" font-size="10.5" fill="{MUTED}">{html.escape(item["where"])}</text>')
        for a, b in zip(seen, seen[1:]):
            svg.append(f'<line x1="{left_w+col*a+col//2}" y1="{y}" x2="{left_w+col*b+col//2}" y2="{y}" '
                       f'stroke="{color}" stroke-width="4" stroke-linecap="round"/>')
        for n in range(5):
            cx = left_w + col * n + col // 2
            svg.append(f'<circle cx="{cx}" cy="{y}" r="7" fill="{color}"/>' if n in seen else
                       f'<circle cx="{cx}" cy="{y}" r="5" fill="none" stroke="{LINE}" stroke-width="1.6"/>')
        svg.append(f'<text x="{left_w+col*5+8}" y="{y+4}" font-size="11" fill="{MUTED}" font-family="monospace">{html.escape(item["value"])}</text>')
    if not items:
        svg.append(f'<text x="0" y="{top+18}" font-size="14" fill="{MUTED}">No code came back in a second window.</text>')
    svg.append("</svg>")
    show(f'<div style="background:{PAPER};border:1px solid {LINE};border-radius:8px;padding:14px 16px">{"".join(svg)}</div>')
    with st.expander("All codes of this run"):
        table = pd.DataFrame(run["ids"])
        if not table.empty:
            table.insert(0, "class", [klass(i) for i in run["ids"]])
        st.dataframe(table, width="stretch", hide_index=True)

# ---------- the decisive test ----------
CATCH = DATA / "catch_results.csv"
if CATCH.exists():
    show('<div class="q">The decisive test: pretend to be another computer</div>')
    pretend = "".join(
        f'<rect x="{20+i*88}" y="8" width="70" height="40" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>'
        f'<text x="{55+i*88}" y="33" text-anchor="middle" font-size="15" font-weight="800" fill="{text}">{w}</text>'
        f'<text x="{55+i*88}" y="66" text-anchor="middle" font-size="11" fill="{MUTED}">{label}</text>'
        for i, (w, label, fill, stroke, text) in enumerate([
            ("A", "my laptop", PAPER, INK, INK), ("F", "fake PC 1", "#DCE7F2", "#5B8DB8", INK), ("B", "my laptop", PAPER, INK, INK),
            ("G", "fake PC 1", "#DCE7F2", "#5B8DB8", INK), ("H", "fake PC 2", "#EFE3F5", "#8E6BB0", INK)]))
    show(f"""<div class="panel" style="margin-bottom:10px"><svg viewBox="0 0 1100 74" width="100%" font-family="Public Sans">{pretend}
<text x="480" y="22" font-size="14" font-weight="700" fill="{INK}">Same browser, same internet, minutes apart. Only the device is faked:</text>
<text x="480" y="42" font-size="13.5" fill="{INK}">13 CPU cores, graphics card "TestGPU 4141", screen 1371x917.</text>
<text x="480" y="62" font-size="13.5" fill="{INK}">A code that is the same for A and B, the same for F and G, but different between them is <tspan font-weight="800" fill="{STRONG}">caught</tspan>.</text>
</svg></div>""")
    results = pd.read_csv(CATCH)
    cells = []
    for _, r in results.iterrows():
        measured_ok = not pd.isna(r["caught"])
        caught = int(r["caught"]) if measured_ok else "?"
        color = (STRONG if caught else "#1E8C7E") if measured_ok else MUTED
        cells.append(f'<div class="tile {"hot" if measured_ok and caught else ""}"><h3>{html.escape(str(r["name"]))}</h3>'
                     f'<div class="big" style="color:{color}">{caught}</div><div class="lbl">ghost IDs caught</div>'
                     f'<div class="say">{html.escape(str(r["note"]))}</div></div>')
    show(f'<div style="display:grid;grid-template-columns:repeat({len(cells)},minmax(0,1fr));gap:12px">{"".join(cells)}</div>')
    st.caption("Proof that the test works: on my fake chatbot it caught both hidden ghost IDs and nothing else (test_demo.py).")

# ---------- the answer ----------
show('<div class="q">So, does a chatbot recognise me after I clear my cookies?</div>')
if CATCH.exists():
    show(f"""<div class="answer"><div class="big" style="color:{STRONG}">One device fingerprint caught.</div>
<p>When my tool pretended to be a different computer, only <b>Cloudflare's bot check on Perplexity</b> sent a code that
follows the device: the same in fresh windows, different on a fake PC. Copilot, Meta AI and Gemini read 8 to 15 device
features, but sent nothing that changes with them. The {strong_total} earlier suspects were page labels, a bot check and noise.
Still unseen: codes kept on their servers, and my internet address.</p></div>""")
else:
    show(f"""<div class="answer"><div class="big" style="color:{STRONG}">Not proven yet.</div>
<p><b>{strong_total} suspicious codes</b> behaved like ghost IDs. Next step: check each one by hand.</p></div>""")

# ---------- where it can still hide ----------
show('<div class="q">Where a ghost ID can still hide</div>')


def icon(body):
    return f'<svg width="44" height="30" viewBox="0 0 44 30">{body}</svg>'


show(f"""<div class="hide">
<div>{icon(f'<rect x="1" y="4" width="18" height="22" rx="3" fill="none" stroke="{INK}" stroke-width="2"/><rect x="26" y="4" width="17" height="22" rx="2" fill="{INK}"/><path d="M19 15 L26 15" stroke="{STRONG}" stroke-width="3"/>')}<b>Sent to the chatbot itself</b>Read since today.<span>Every suspect above came from here.</span></div>
<div>{icon(f'<circle cx="8" cy="15" r="6" fill="{INK}"/><circle cx="36" cy="7" r="5" fill="none" stroke="{INK}" stroke-width="2"/><circle cx="36" cy="23" r="5" fill="none" stroke="{INK}" stroke-width="2"/><path d="M14 13 L31 8 M14 17 L31 22" stroke="{SAME}" stroke-width="2.5"/>')}<b>My internet address</b>Same in all 5 windows.<span>Test: the laptop run from Siegen.</span></div>
<div>{icon(f'<rect x="8" y="1" width="28" height="12" rx="2" fill="{INK}"/><rect x="8" y="17" width="28" height="12" rx="2" fill="{INK}"/><circle cx="31" cy="7" r="2" fill="{STRONG}"/><circle cx="31" cy="23" r="2" fill="{STRONG}"/>')}<b>Inside their server</b>Never sent back.<span>Test: does the free-message limit survive clearing cookies?</span></div>
<div>{icon(f'<circle cx="11" cy="15" r="9" fill="none" stroke="{INK}" stroke-width="2"/><circle cx="33" cy="15" r="9" fill="none" stroke="{INK}" stroke-width="2"/><path d="M20 15 L24 15" stroke="{STRONG}" stroke-width="3"/>')}<b>Meta's account check</b>meta.ai bounced via Instagram and Facebook.<span>Test: log in to Instagram, then open meta.ai.</span></div>
</div>""")

# ---------- can it catch one ----------
show('<div class="q">Can the tool catch a ghost ID at all?</div>')
check = pd.read_csv(DATA / "hand_check.csv") if (DATA / "hand_check.csv").exists() else pd.DataFrame()
matches = int((check["match"].str.lower() == "yes").sum()) if not check.empty else 0
a, b, c = st.columns(3)
a.markdown(f'<div class="stat"><div class="big" style="color:{STRONG}">2 / 2</div><p>planted ghost IDs found on my fake chatbot</p></div>', unsafe_allow_html=True)
b.markdown('<div class="stat"><div class="big">Flagged</div><p>fingerprint.com, a real fingerprinting company</p></div>', unsafe_allow_html=True)
c.markdown(f'<div class="stat"><div class="big">{matches} / {len(check)}</div><p>tool results that matched my own browser, checked by hand</p></div>', unsafe_allow_html=True)
if not check.empty:
    with st.expander("The hand check"):
        st.dataframe(check, width="stretch", hide_index=True)

st.markdown(f"<br>[Code and runs on GitHub]({REPO}) | [How the data was collected]({REPO}/blob/main/data/HOW_COLLECTED.md) "
            f"| [What broke on real data]({REPO}/issues/1)", unsafe_allow_html=True)
