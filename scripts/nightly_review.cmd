@echo off
rem ArgusWatch Nightly Review: started at 02:00 by Task Scheduler ("run only when logged on") through nightly_review_hidden.vbs, so no console window shows.
rem Read-only: reviews yesterday's work and writes runs\nightly\<date>.md. Never edits, commits or pushes.
cd /d "%~dp0.."
if not exist runs\nightly mkdir runs\nightly
echo ===== %date% %time% >> runs\nightly\last_run.log
"%USERPROFILE%\.local\bin\uv.exe" run --no-project --python 3.12 python scripts\nightly_review.py >> runs\nightly\last_run.log 2>&1
