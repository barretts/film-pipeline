@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "runtime\inference-env\Scripts\python.exe" (
    echo Missing the inference environment. See generation\README.md for local setup.
    popd
    exit /b 1
)
"runtime\inference-env\Scripts\python.exe" -B -m takefive.doctor %*
set "code=%ERRORLEVEL%"
popd
exit /b %code%
