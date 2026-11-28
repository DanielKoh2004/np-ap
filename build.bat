@echo off
rem Local release build: dist\np-ap\ (portable) + dist\np-ap-setup-X.Y.Z.exe
rem Needs Inno Setup 6 (https://jrsoftware.org/isdl.php) for the installer step.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
".venv\Scripts\python" -m pip install -q -r requirements.txt pyinstaller || exit /b 1
for /f %%v in ('call ".venv\Scripts\python" -c "from ap._version import __version__ as v; print(v)"') do set VER=%%v
echo Building np-ap %VER%
".venv\Scripts\pyinstaller" --noconfirm --clean packaging\np-ap.spec --distpath dist --workpath build || exit /b 1
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% (echo Inno Setup not found - portable build is in dist\np-ap & exit /b 0)
%ISCC% /DAppVersion=%VER% packaging\installer.iss || exit /b 1
echo Done: dist\np-ap-setup-%VER%.exe
