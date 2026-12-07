@echo off
REM Ghost ID, one double-click. Usage: run.bat https://the-chatbot-address
REM Needs uv once: powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
if "%~1"=="" (
  echo No chatbot address given. Showing the sample data instead.
  uv run python backend.py
  uv run streamlit run app.py
  goto :eof
)
uv run playwright install chromium
uv run python collect.py %1 --visit A || goto :eof
uv run python collect.py %1 --visit B || goto :eof
if not exist data\real\visit_C.har (
  echo.
  echo Visit C must come from a DIFFERENT computer, e.g. your Codespace:
  echo   uv run python collect.py %1 --visit C --headless
  echo Then download data/real/visit_C.har from there into data\real\ here and run this again.
  pause
  goto :eof
)
for /f "tokens=2 delims=/" %%h in ("%~1") do set SITE=%%h
uv run python backend.py --site %SITE% --a data\real\visit_A.har --b data\real\visit_B.har --c data\real\visit_C.har
uv run streamlit run app.py
