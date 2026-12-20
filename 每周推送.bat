@echo off
chcp 936 >nul
title 每周推送 · 实验室工单系统
cd /d "%~dp0"
setlocal enabledelayedexpansion
set "D=%date:~0,10%"

echo ==================================================
echo   每周推送到 GitHub：sb20050323-bit/lab-ticket-system
echo   节奏：每周一次（日常只做本地提交即可）
echo ==================================================
echo.

set HASCHANGE=
for /f "delims=" %%i in ('git status --porcelain') do set HASCHANGE=1

if defined HASCHANGE (
  echo [1/2] 发现本地改动，先做一次提交 ...
  git add -A
  git commit -m "chore(weekly): 本周进展更新 %D%"
) else (
  echo [1/2] 没有未提交的改动，跳过提交。
)
echo.

echo [2/2] 推送到 origin master ...
git push origin master
if errorlevel 1 (
  echo.
  echo [X] 推送失败。常见原因：github.com 被临时阻断或网络不通。
  echo     本地提交已保存，稍后重试即可；也可直接在仓库目录执行：
  echo         git push origin master
  echo.
  pause
  exit /b 1
)

echo.
echo [OK] 推送完成。最近 3 条提交：
git log --oneline -3
echo.
echo 提示：周更后记得同步更新 docs\每周进展.md 的第三节模板。
echo.
pause
