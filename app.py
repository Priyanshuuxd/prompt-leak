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

# 1. The answer
if ghost_sites:
    st.error(f"Yes. {len(ghost_sites)} outside "
             f"{'company' if len(ghost_sites) == 1 else 'companies'} recognised this computer "
             f"in a brand-new private window: {', '.join(ghost_sites)}.")
else:
    st.success("No. No outside company sent the same ID twice from fresh private windows.")
if possible_sites:
    st.warning(f"Check by hand: {', '.join(possible_sites)} sent the same ID in both browsers "
               "and its scripts used fingerprinting features.")
cols = st.columns(4)
for col, (label, verdict) in zip(cols, [("Ghost IDs", "ghost ID"), ("Possible", "possible ghost ID"),
                                        ("One-time IDs", "one-time ID"), ("Settings", "setting")]):
    col.metric(label, int((table["verdict"] == verdict).sum()))

# 2. Controls (at most two)
left, right = st.columns(2)
only_ghosts = left.checkbox("Show only ghost IDs", value=True)
site = right.selectbox("Company", ["All"] + sorted(table["site"].unique()))

# 3. Details
shown = table
if only_ghosts:
    shown = shown[shown["verdict"] == "ghost ID"]
if site != "All":
    shown = shown[shown["site"] == site]
st.dataframe(shown, hide_index=True, width="stretch")
st.caption("Ghost ID = the same value in visit A and visit B (two fresh Chromium windows) but a different "
           "one in visit C (Firefox, or another computer). Possible ghost ID = the same in all three, from a "
           "company whose scripts used 3 or more fingerprinting features (canvas, WebGL, audio, screen and more). "
           "One-time ID = changes every visit, harmless. Setting = the same for everyone.")

# 4. Where the data comes from
requests = about["requests"]
st.caption(f"Data: network logs of {about['chatbot']}, visit A {requests['A']} requests, "
           f"visit B {requests['B']}, visit C {requests['C']}. "
           + ("Fingerprinting features were watched in every visit." if about.get("feature_logs")
              else "No fingerprinting-feature lists, so no possible ghost IDs."))
if about["sample"]:
    st.warning("This is made-up sample data (chat.example is not a real chatbot).")
