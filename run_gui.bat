@echo off
rem np-ap launcher: asks for admin rights (the game runs elevated), then opens the GUI.
cd /d "%~dp0"
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
if not exist ".venv\Scripts\pythonw.exe" (
  echo Setting up Python environment, one moment...
  py -3.12 -m venv .venv || python -m venv .venv
)
".venv\Scripts\python" -c "import qfluentwidgets, cv2, win32gui" >nul 2>&1
if errorlevel 1 (
  echo Installing dependencies...
  ".venv\Scripts\python" -m pip install -r requirements.txt
)
start "" ".venv\Scripts\pythonw.exe" -m ap.gui
