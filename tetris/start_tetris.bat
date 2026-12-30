@echo off
setlocal
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo Python 3 was not found.
  echo Please install Python 3.8+ from https://www.python.org/downloads/
  echo Remember to check "Add python.exe to PATH" during installation.
  pause
  exit /b 1
)

%PY% "%~dp0tetris.py"
if errorlevel 1 (
  echo.
  echo The game exited with an error.
  pause
)
endlocal
