@echo off
setlocal EnableExtensions
title Valley Run low res film
cd /d "%~dp0"

rem ---- settings you may change -------------------------------------------
rem PARTS: how many Blenders work at the same time. Use 1 if the graphics memory gets full.
set "PARTS=2"
rem SAMPLES: 64 is the normal quality. 32 is faster and shows a little more noise.
set "SAMPLES=64"
rem ------------------------------------------------------------------------

set "VR_PAIR=%PARTS%"
set "BL="
for %%D in (C D E F G H I J) do for %%P in ("Program Files (x86)\Steam" "Program Files\Steam" "SteamLibrary" "Steam" "Games\Steam" "Games\SteamLibrary") do if not defined BL if exist "%%D:\%%~P\steamapps\common\Blender\blender.exe" set "BL=%%D:\%%~P\steamapps\common\Blender\blender.exe"
if not defined BL echo I couldn't find Blender in the usual Steam folders. Drag blender.exe onto this window and press Enter:
if not defined BL set /p BL=
set "BL=%BL:"=%"
if not exist "%BL%" echo Blender was not found. Nothing was changed. & pause & exit /b 1

if not exist "%~dp0film\assets\pilot\Fighter pilot.blend" echo The models are not built yet. Run "python build.py" first, see README.md. & pause & exit /b 1
set "VER=2"
if exist "%~dp0film\version.txt" set /p VER=<"%~dp0film\version.txt"

:menu
echo.
echo   VALLEY RUN LOW RES  (version %VER%, 1280 x 536, %SAMPLES% samples)
echo.
echo   1 = Render the full film with sound (about 30 to 45 minutes)
echo   2 = Test only: 6 pictures and a time estimate (about 3 minutes)
echo   3 = Close
echo.
echo   You can close this window at any time. Choose 1 again later and it goes on where it stopped.
echo.
choice /C 123 /N /M "  Press 1, 2 or 3: "
if errorlevel 3 exit /b 0
if errorlevel 2 set "MODE=test" & goto run
set "MODE=film"
:run
echo.
"%BL%" --background --factory-startup --python-exit-code 1 --python "%~dp0film\win_run.py" -- render_film.py %MODE% 1280 %SAMPLES%
echo.
if "%MODE%"=="test" goto menu
pause
