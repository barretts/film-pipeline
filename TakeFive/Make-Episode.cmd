@echo off
setlocal
"%~dp0runtime\inference-env\Scripts\python.exe" -B -u "%~dp0generation\make_film.py" --episode-files %*
exit /b %ERRORLEVEL%
