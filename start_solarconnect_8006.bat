@echo off
cd /d "%~dp0"
echo Starting Off Grid Energy Alternative Technologies on http://127.0.0.1:8006
echo.
echo IMPORTANT: Keep this window open while using the site.
echo If you close this window, the website stops.
echo.
".venv\Scripts\python.exe" -m flask --app run.py run --host 127.0.0.1 --port 8006
echo.
echo The server stopped. Press any key to close this window.
pause > nul
