@echo off
rem Starts the brick park on this PC: a small file server for the web folder, only reachable from this computer, and the browser.
rem Nothing is installed. Close this window to stop.
title Brick Park 3D
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\serve.ps1" %*
if errorlevel 1 pause
