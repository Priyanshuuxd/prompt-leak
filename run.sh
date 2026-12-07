#!/bin/sh
# Ghost ID, fully automatic on one laptop (Mac/Linux). Usage: ./run.sh https://the-chatbot-address
set -e
if [ -z "$1" ]; then
  echo "No chatbot address given. Showing the sample data instead."
  uv run python backend.py
  exec uv run streamlit run app.py
fi
uv run playwright install chromium firefox
uv run python collect.py "$1" --all --vary --wait-for-me ${2:+--message "$2"}
SITE=$(echo "$1" | awk -F/ '{print $3}')
uv run python backend.py --site "$SITE" --a data/real/visit_A.har --b data/real/visit_B.har --c data/real/visit_C.har
uv run python which_detail.py --site "$SITE"
exec uv run streamlit run app.py
