@echo off
rem Windows: bam dup de chay. Thieu Python/Node.js thi setup-env.bat hoi roi cai giup.
cd /d "%~dp0"
if "%PORT%"=="" set PORT=8768
call setup-env.bat python node || (pause & exit /b 1)
if not exist node_modules\@pilio (
  call npm install --ignore-scripts || (echo npm install loi & pause & exit /b 1)
)
start "" "http://localhost:%PORT%"
%PY% server.py
pause
