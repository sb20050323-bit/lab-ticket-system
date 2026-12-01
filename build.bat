@echo off
REM 一键构建：前端（Vue3 + Vite）打包 → 后端（Spring Boot）打包成可执行 jar
setlocal
set PROJ=%~dp0
set JAVA_HOME=F:\JDK\21.0.2\jdk-21.0.2
set MVN=F:\Maven\3.9.11\apache-maven-3.9.11\bin\mvn.cmd

echo [1/2] 构建前端 ...
cd /d "%PROJ%frontend"
if not exist node_modules (
  echo   安装前端依赖 ...
  set npm_config_registry=https://registry.npmmirror.com
  call npm install --ignore-scripts --no-audit --no-fund
)
call node node_modules\vite\bin\vite.js build
if errorlevel 1 (
  echo [ERROR] 前端构建失败
  pause
  exit /b 1
)

echo [2/2] 构建后端 ...
cd /d "%PROJ%"
call "%MVN%" -B -s maven-settings.xml -Dmaven.repo.local="%PROJ%.m2repo" -DskipTests package
if errorlevel 1 (
  echo [ERROR] 后端构建失败
  pause
  exit /b 1
)
echo.
echo 构建完成：%PROJ%target\lab-ticket-system.jar
pause
