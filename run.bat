@echo off
setlocal
set "DIR=%~dp0"
set "PY=python"
where python3 >nul 2>&1 && set "PY=python3"
if "%~1"=="test" (
    set "PYTHONPATH=%DIR%src"
    %PY% -m unittest discover -s "%DIR%tests"
    exit /b %errorlevel%
)
if "%~1"=="" (
    %PY% "%DIR%src\main.py" --package org.apache.httpcomponents:httpclient --version 4.5.14 --max-depth 3
    pause
    exit /b %errorlevel%
)
%PY% "%DIR%src\main.py" %*
exit /b %errorlevel%
