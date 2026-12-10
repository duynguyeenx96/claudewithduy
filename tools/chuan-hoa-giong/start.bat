@echo off
rem Windows: bam dup de chay. Thieu Python/FFmpeg thi setup-env.bat hoi roi cai giup.
cd /d "%~dp0"
if "%PORT%"=="" set PORT=8769
call setup-env.bat python ffmpeg || (pause & exit /b 1)
start "" "http://localhost:%PORT%"
%PY% server.py
pause
