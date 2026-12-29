@echo off
setlocal EnableExtensions
title Valley Run 4K film
cd /d "%~dp0"

rem ---- settings you may change -------------------------------------------
rem PARTS: how many Blenders work at the same time. Use 1 if the graphics memory gets full.
set "PARTS=2"
rem SAMPLES: 64 is the same quality as the 1280 film. 128 gives less noise and takes about twice as long.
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
echo   VALLEY RUN IN 4K  (version %VER%, 3840 x 1606, %SAMPLES% samples)
echo.
echo   1 = Test: 6 pictures in 4K and a time estimate (about 5 minutes)
echo   2 = Render the full film with sound (about 2.5 to 4 hours)
echo   3 = Close
echo.
echo   You can close this window at any time. Choose 2 again later and it goes on where it stopped.
echo.
choice /C 123 /N /M "  Press 1, 2 or 3: "
if errorlevel 3 exit /b 0
if errorlevel 2 set "MODE=film" & goto run
set "MODE=test"
:run
echo.
"%BL%" --background --factory-startup --python-exit-code 1 --python "%~dp0film\win_run.py" -- render_film.py %MODE% 3840 %SAMPLES%
echo.
if "%MODE%"=="test" goto menu
pause
