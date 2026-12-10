@echo off
rem Kiem tra va cai nhung gi tool can (Windows). Goi: call setup-env.bat python ffmpeg [node]
rem Cai bang winget (trinh cai chinh thuc cua Windows), hoi truoc khi cai. Sau khi chay: bien PY = lenh python.
rem SETUP_DRY=1: chi in lenh, khong cai.
setlocal enabledelayedexpansion
set "MISSING="
set "PKGS="
call :addpath
for %%N in (%*) do (
  call :has %%N
  if errorlevel 1 (
    set "MISSING=!MISSING! %%N"
    if /i "%%N"=="python" set "PKGS=!PKGS! Python.Python.3.12"
    if /i "%%N"=="ffmpeg" set "PKGS=!PKGS! Gyan.FFmpeg"
    if /i "%%N"=="node" set "PKGS=!PKGS! OpenJS.NodeJS.LTS"
  )
)
if "%MISSING%"=="" goto ok
echo May con thieu:%MISSING%
where winget >nul 2>nul || (
  echo Khong co winget. Cap nhat "App Installer" trong Microsoft Store, hoac tu cai:%MISSING%
  exit /b 1
)
set /p "A=Cai bang winget? [Enter = dong y, n = thoi] "
if /i "%A%"=="n" exit /b 1
for %%P in (%PKGS%) do (
  echo Dang cai %%P ...
  if defined SETUP_DRY (
    echo [thu] winget install -e --id %%P --scope user --accept-source-agreements --accept-package-agreements
  ) else (
    winget install -e --id %%P --scope user --accept-source-agreements --accept-package-agreements
    if errorlevel 1 winget install -e --id %%P --accept-source-agreements --accept-package-agreements
  )
)
if defined SETUP_DRY goto ok
call :addpath
for %%N in (%*) do (
  call :has %%N
  if errorlevel 1 (echo Van thieu %%N sau khi cai. Dong cua so nay roi bam dup mo lai tool. & exit /b 1)
)
:ok
call :pick
echo Du cong cu: %*
endlocal & set "PY=%PY%" & set "PATH=%PATH%"
exit /b 0

:has
if /i "%1"=="python" (call :pick & if defined PY (exit /b 0) else (exit /b 1))
if /i "%1"=="node" (where node >nul 2>nul && where npm >nul 2>nul && exit /b 0 & exit /b 1)
where %1 >nul 2>nul && exit /b 0
exit /b 1

:pick
rem "python" trong WindowsApps chi mo Microsoft Store, nen chay thu that.
set "PY="
py -3 -c "import sys" >nul 2>nul && set "PY=py -3" && exit /b 0
python -c "import sys" >nul 2>nul && set "PY=python" && exit /b 0
exit /b 0

:addpath
rem winget vua cai xong thi cua so hien tai chua thay PATH moi: tu them cac thu muc cai mac dinh.
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do set "PATH=%%D;%%D\Scripts;!PATH!"
if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links" set "PATH=%LOCALAPPDATA%\Microsoft\WinGet\Links;!PATH!"
if exist "%ProgramFiles%\nodejs" set "PATH=%ProgramFiles%\nodejs;!PATH!"
if exist "%LOCALAPPDATA%\Programs\nodejs" set "PATH=%LOCALAPPDATA%\Programs\nodejs;!PATH!"
exit /b 0
