@echo off
setlocal

python -m pytest
exit /b %ERRORLEVEL%
