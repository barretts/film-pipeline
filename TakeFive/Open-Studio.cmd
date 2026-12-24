@echo off
setlocal
"%~dp0runtime\inference-env\Scripts\python.exe" -B -u "%~dp0generation\studio.py" %*
if errorlevel 1 pause
