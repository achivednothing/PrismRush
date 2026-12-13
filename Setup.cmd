@echo off
setlocal EnableExtensions DisableDelayedExpansion
title PrismRush - Windows setup
set "helper=%~dp0native\Setup.exe"
if /i "%~1"=="--check" goto check
echo.
echo   PrismRush    /    HDR Studio for Brave
echo   --------------------------------------
echo   I   Install the helper for this Windows user
echo   C   Check tool paths and registration only
echo   R   Remove this folder's helper registration
echo   Q   Quit without changes
echo.
"%SystemRoot%\System32\choice.exe" /c ICRQ /n /m "  Choose [I/C/R/Q]: "
if errorlevel 4 exit /b 0
if errorlevel 3 goto remove
if errorlevel 2 goto show
if not errorlevel 1 exit /b 1
"%helper%" --check
if errorlevel 1 goto finish
echo.
echo   Check the tool paths above. Only continue if you trust these files.
echo   Setup registers the helper in your user registry and writes two JSON files.
"%SystemRoot%\System32\choice.exe" /c YN /n /m "  Register this copy? [Y/N]: "
if errorlevel 2 exit /b 0
if not errorlevel 1 exit /b 1
"%helper%" --install
if errorlevel 1 goto finish
echo   Next: open brave://extensions and enable Developer mode.
echo   Click Load unpacked and select this package's extension folder.
goto finish
:show
"%helper%" --check
goto finish
:remove
"%helper%" --remove
goto finish
:check
"%helper%" --check
exit /b %errorlevel%
:finish
set "rc=%errorlevel%"
echo.
pause
exit /b %rc%
