@echo off
setlocal
"%~dp0runtime\inference-env\Scripts\python.exe" -B -u "%~dp0generation\build_direct_guide.py" %*
exit /b %ERRORLEVEL%
