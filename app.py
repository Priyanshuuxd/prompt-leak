"""The page. It only reads output/result.csv and output/about.json, and computes nothing."""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

OUTPUT = Path(__file__).parent / "output"
QUESTION = "Ghost ID: does a chatbot recognise me after I clear my cookies?"

st.set_page_config(page_title="Ghost ID", page_icon="👻")
st.title(QUESTION)

if not (OUTPUT / "result.csv").exists():
    st.info("No result yet. Run python backend.py first, then reload this page.")
    st.stop()

table = pd.read_csv(OUTPUT / "result.csv")
about = json.loads((OUTPUT / "about.json").read_text(encoding="utf-8"))
ghost_sites = about["ghost_sites"]
possible_sites = about.get("possible_ghost_sites", [])
detail_sites = about.get("device_detail_sites", [])
if "where" not in table.columns:  # results made by an older version
    table.insert(4, "where", "sent")

# 1. The answer
if ghost_sites:
    st.error(f"Yes. {len(ghost_sites)} {'site' if len(ghost_sites) == 1 else 'sites'} recognised this computer "
             f"in a brand-new private window: {', '.join(ghost_sites)}.")
else:
    st.success("No. No site sent or gave back the same ID twice from fresh private windows.")
if detail_sites:
    st.info(f"Raw device details (screen size, time zone, languages or graphics card) were sent to: "
            f"{', '.join(detail_sites)}. A server can build a ghost ID from these without it ever showing.")
if possible_sites:
    st.warning(f"Check by hand: {', '.join(possible_sites)} sent the same ID in both browsers "
               "and its scripts used fingerprinting features.")
cols = st.columns(5)
for col, (label, verdict) in zip(cols, [("Ghost IDs", "ghost ID"), ("Possible", "possible ghost ID"),
                                        ("Device details", "device details sent"),
                                        ("One-time IDs", "one-time ID"), ("Settings", "setting")]):
    col.metric(label, int((table["verdict"] == verdict).sum()))

# 2. Controls (at most two)
left, right = st.columns(2)
only_ghosts = left.checkbox("Show only ghost IDs and device details", value=True)
site = right.selectbox("Company", ["All"] + sorted(table["site"].unique()))

# 3. Details
shown = table
if only_ghosts:
    shown = shown[shown["verdict"].isin(["ghost ID", "possible ghost ID", "device details sent"])]
if site != "All":
    shown = shown[shown["site"] == site]
st.dataframe(shown, hide_index=True, width="stretch")
st.caption("Ghost ID = the same value in visit A and visit B (two fresh Chromium windows) but a different "
           "one in visit C (Firefox, or another computer). Possible ghost ID = the same in all three, from a "
           "company whose scripts used 3 or more fingerprinting features (canvas, WebGL, audio, screen and more). "
           "One-time ID = changes every visit, harmless. Setting = the same for everyone. "
           "Where: sent = the browser sent it; came back = a server gave it back (cookie or answer), "
           "the only way to see a code a server builds itself; device details sent = this device's own "
           "screen size, time zone, languages or graphics card were found in what was sent.")

# 4. Which detail is it built from? (only after collect.py --vary and which_detail.py)
if (OUTPUT / "which_detail.csv").exists():
    detail = pd.read_csv(OUTPUT / "which_detail.csv")
    if len(detail):
        st.subheader("What is each ghost ID built from?")
        st.dataframe(detail, hide_index=True, width="stretch")
        st.caption("Two extra visits in the same Chromium, each with one detail changed: D another screen size, "
                   "E another time zone. If the ID changes, it is built from that detail.")

# 5. Where the data comes from
requests = about["requests"]
st.caption(f"Data: network logs of {about['chatbot']}, visit A {requests['A']} requests, "
           f"visit B {requests['B']}, visit C {requests['C']}. "
           + ("Fingerprinting features were watched in every visit." if about.get("feature_logs")
              else "No fingerprinting-feature lists, so no possible ghost IDs."))
if about["sample"]:
    st.warning("This is made-up sample data (chat.example is not a real chatbot).")
