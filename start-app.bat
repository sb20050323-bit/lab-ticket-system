@echo off
REM 启动实验室客户咨询与服务工单管理系统（Spring Boot，内嵌 Tomcat）
REM 用法：双击本文件；或在命令行执行 start-app.bat [端口]
setlocal
set JAR=%~dp0target\lab-ticket-system.jar
if not exist "%JAR%" (
  echo [ERROR] 未找到 %JAR%
  echo 请先执行 build.bat 构建，或使用已构建好的 jar。
  pause
  exit /b 1
)
set PORT=%1
if "%PORT%"=="" set PORT=8080
if not exist "%~dp0.tmp" mkdir "%~dp0.tmp"
if not exist "%~dp0data\uploads" mkdir "%~dp0data\uploads"

echo Starting lab-ticket-system on http://127.0.0.1:%PORT%/ ...
start "" http://127.0.0.1:%PORT%/
"F:\JDK\21.0.2\jdk-21.0.2\bin\java.exe" -Djava.io.tmpdir="%~dp0.tmp" -Dfile.encoding=UTF-8 -Dserver.port=%PORT% -jar "%JAR%"
pause
