@echo off
call "%~dp0run.bat" --package A --test-mode --repo "%~dp0tests\data\test_repo_chain.txt" --max-depth 2
pause