@echo off
chcp 936 >nul
title 实验室客户咨询与服务工单管理系统（Spring Boot）
setlocal enabledelayedexpansion
set "BASE=%~dp0"
set "JAR=%BASE%target\lab-ticket-system.jar"
set "JAVA=F:\JDK\21.0.2\jdk-21.0.2\bin\java.exe"

if not exist "%JAR%" (
  echo [X] 找不到 %JAR%
  echo     请先运行 build.bat 构建，或改用已构建好的 jar。
  pause
  exit /b 1
)
if not exist "%JAVA%" (
  echo [X] 找不到 JDK：%JAVA%
  pause
  exit /b 1
)
if not exist "%BASE%.tmp" mkdir "%BASE%.tmp" >nul 2>&1
if not exist "%BASE%data\uploads" mkdir "%BASE%data\uploads" >nul 2>&1

netstat -ano | findstr /c:":3306" | findstr /c:"LISTENING" >nul 2>&1
if errorlevel 1 (
  echo [!] 数据库未运行，正在打开 MySQL 窗口 ...
  start "MySQL 8.0.29" "%BASE%start-mysql.bat"
  echo     等待数据库就绪 ...
  timeout /t 12 >nul
)

curl -s -o nul -f http://127.0.0.1:8080/ >nul 2>&1
if not errorlevel 1 (
  echo [i] 系统已经在运行，正在打开浏览器：http://127.0.0.1:8080/
  start "" http://127.0.0.1:8080/
  timeout /t 3 >nul
  exit /b 0
)

set "PORT=%~1"
if "%PORT%"=="" set "PORT=8080"
set "CHOSEN="
for /l %%P in (%PORT%,1,8099) do (
  if not defined CHOSEN (
    netstat -ano | findstr /c:":%%P" | findstr /c:"LISTENING" >nul 2>&1
    if errorlevel 1 set "CHOSEN=%%P"
  )
)
if not defined CHOSEN (
  echo [X] 8080~8099 端口都被占用，请先关闭占用程序，或用 start-app.bat 8090 指定端口。
  pause
  exit /b 1
)
if not "%CHOSEN%"=="%PORT%" (
  echo [!] 端口 %PORT% 被其他程序占用，改用 %CHOSEN%
)

echo 正在启动系统：http://127.0.0.1:!CHOSEN!/
echo   （本窗口是服务本体，关闭窗口即停止系统）
echo.
start "" cmd /c "timeout /t 9 >nul & start http://127.0.0.1:!CHOSEN!/"
"%JAVA%" -Djava.io.tmpdir="%BASE%.tmp" -Dfile.encoding=UTF-8 -Dserver.port=!CHOSEN! -jar "%JAR%"

echo.
echo [i] 系统已停止。按任意键关闭窗口。
pause >nul