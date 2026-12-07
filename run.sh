#!/bin/sh
# Ghost ID, one command (Mac/Linux). Usage: ./run.sh https://the-chatbot-address
set -e
if [ -z "$1" ]; then
  echo "No chatbot address given. Showing the sample data instead."
  uv run python backend.py
  exec uv run streamlit run app.py
fi
uv run playwright install chromium
uv run python collect.py "$1" --visit A
uv run python collect.py "$1" --visit B
if [ ! -f data/real/visit_C.har ]; then
  echo "Visit C must come from a DIFFERENT computer, e.g. your Codespace:"
  echo "  uv run python collect.py $1 --visit C --headless"
  echo "Then copy data/real/visit_C.har here and run this again."
  exit 1
fi
SITE=$(echo "$1" | awk -F/ '{print $3}')
uv run python backend.py --site "$SITE" --a data/real/visit_A.har --b data/real/visit_B.har --c data/real/visit_C.har
exec uv run streamlit run app.py
