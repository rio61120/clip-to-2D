@echo off
rem The clip2d command line on Windows (cmd, PowerShell). Same as scripts/clip-to-2d.
setlocal
for %%I in ("%~dp0..") do set "SKILL=%%~fI"
for %%I in ("%SKILL%\..") do set "P1=%%~fI"& set "N1=%%~nxI"
for %%I in ("%SKILL%\..\..") do set "N2=%%~nxI"
for %%I in ("%SKILL%\..\..\..") do set "P3=%%~fI"
set "BASE=%SKILL%"
if /i "%N1%"=="skills" if /i "%N2%"==".claude" set "BASE=%P3%"
if /i "%N1%"=="skills" if /i "%N2%"==".agents" set "BASE=%P3%"
if not defined CLIP2D_WORKSPACE set "CLIP2D_WORKSPACE=%BASE%\workspace\clip2d"
set "PY=%CLIP2D_WORKSPACE%\tools\venv\Scripts\python.exe"
if not exist "%PY%" (
  echo clip-to-2d is not installed yet. Run: "%SKILL%\install.cmd" 1>&2
  exit /b 40
)
set "PYTHONPATH=%SKILL%\scripts"
set "PYTHONUTF8=1"
"%PY%" -m clip2d %*
exit /b %ERRORLEVEL%
