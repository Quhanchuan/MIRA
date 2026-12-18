@echo off
setlocal
chcp 65001 >nul
title MIRA
pushd "%~dp0" || (pause & exit /b 1)
if not exist "jiekou.py" (
  echo 请把启动器文件解压到 FinalProject 中，与 jiekou.py 放在一起。
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo 没有找到项目虚拟环境。请按 README 在本机创建 .venv 并安装依赖。
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -B "mira_start.py"
if errorlevel 1 pause
popd
