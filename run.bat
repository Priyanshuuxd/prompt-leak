@echo off
REM Ghost ID, fully automatic on one laptop. Usage: run.bat https://the-chatbot-address ["your own message"]
REM Needs uv once: powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
if "%~1"=="" (
  echo No chatbot address given. Showing the sample data instead.
  uv run python backend.py
  uv run streamlit run app.py
  goto :eof
)
uv run playwright install chromium firefox
set MSG=
if not "%~2"=="" set MSG=--message "%~2"
uv run python collect.py %1 --all --vary --wait-for-me %MSG% || goto :eof
for /f "tokens=2 delims=/" %%h in ("%~1") do set SITE=%%h
uv run python backend.py --site %SITE% --a data\real\visit_A.har --b data\real\visit_B.har --c data\real\visit_C.har
uv run python which_detail.py --site %SITE%
uv run streamlit run app.py
