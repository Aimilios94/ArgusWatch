@echo off
rem ArgusWatch Nightly Review: started at 02:00 by Task Scheduler ("run only when logged on") through nightly_review_hidden.vbs, so no console window shows.
rem Read-only: reviews yesterday's work and writes runs\nightly\<date>.md. Never edits, commits or pushes.
cd /d "%~dp0.."
if not exist runs\nightly mkdir runs\nightly
echo ===== %date% %time% >> runs\nightly\last_run.log
powershell.exe -NoProfile -NonInteractive -Command ^
  "$ErrorActionPreference = 'Stop'; $start = New-Object System.Diagnostics.ProcessStartInfo;" ^
  "$start.FileName = Join-Path $env:USERPROFILE '.local\bin\uv.exe';" ^
  "$start.Arguments = 'run --no-project --python 3.12 python scripts\nightly_review.py';" ^
  "$start.UseShellExecute = $false;" ^
  "$tmp = Join-Path ([IO.Path]::GetTempPath()) ('argus-nightly-' + [guid]::NewGuid());" ^
  "$null = [IO.Directory]::CreateDirectory($tmp); $start.EnvironmentVariables['TMPDIR'] = $tmp;" ^
  "try { $p = [Diagnostics.Process]::Start($start);" ^
  "if ($p.WaitForExit(7200000)) { exit $p.ExitCode };" ^
  "Write-Output 'Nightly review timed out after 2 hours'; taskkill.exe /T /F /PID $p.Id; exit 124 }" ^
  "finally { [IO.Directory]::Delete($tmp, $true) }" >> runs\nightly\last_run.log 2>&1
exit /b %errorlevel%
