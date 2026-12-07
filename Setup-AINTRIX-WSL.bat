@echo off
:: One-click: installs WSL2 + Ubuntu (free), then runs the AINTRIX setup inside it.
net session >nul 2>&1 || (powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath '%~f0'" & exit /b)
cd /d "%~dp0"
wsl -d Ubuntu -- echo ready >nul 2>&1
if errorlevel 1 (
  echo Installing WSL2 + Ubuntu. This may need a restart. After restart, run this file again.
  wsl --install -d Ubuntu --no-launch
  wsl --set-default-version 2
  echo.
  echo If Windows asks to restart, restart now, then double-click this file again.
  pause
  exit /b
)
echo Running AINTRIX setup inside Ubuntu ^(about 30-60 minutes^)...
for /f "usebackq delims=" %%i in (`wsl -d Ubuntu wslpath "%~dp0."`) do set P=%%i
wsl -d Ubuntu -u root -- bash "%P%/setup-aintrix-wsl.sh" "%P%"
pause
