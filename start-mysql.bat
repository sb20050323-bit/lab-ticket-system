@echo off
chcp 936 >nul
title MySQL 8.0.29 (lab-ticket-system)
set MYSQLD=F:\MySQL\8.0.29\mysql-8.0.29-winx64\bin\mysqld.exe

netstat -ano | findstr /c:":3306" | findstr /c:"LISTENING" >nul 2>&1
if not errorlevel 1 (
  echo [i] 数据库已经在运行（端口 3306），无需重复启动。
  echo     如需重启：先关闭已有的 MySQL 窗口，再运行本文件。
  timeout /t 5 >nul
  exit /b 0
)

echo 正在启动 MySQL 8.0.29
echo   端口 3306，数据目录 F:\MySQL\data
echo   请保持本窗口打开；关闭窗口即停止数据库。
echo.
"%MYSQLD%" --defaults-file="F:\MySQL\my.ini" --console
echo.
echo [i] MySQL 已停止。按任意键关闭窗口。
pause >nul