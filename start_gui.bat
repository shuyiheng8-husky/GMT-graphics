@echo off
rem 桌面软件。调试网页请用: python server.py --http
chcp 65001 >nul
cd /d "%~dp0"
title GMT 绘图
set PYTHONIOENCODING=utf-8
if exist "runtime\python.exe" (
  "runtime\python.exe" -B desktop_app.py %*
  if errorlevel 1 pause
  exit /b
)
where py >nul 2>&1
if %errorlevel%==0 (
  py -3 desktop_app.py
) else (
  python desktop_app.py
)
if errorlevel 1 pause
