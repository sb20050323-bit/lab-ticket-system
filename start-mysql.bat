@echo off
REM 启动便携版 MySQL 8.0.29（F:\MySQL，数据目录 F:\MySQL\data，端口 3306）
REM 首次运行前若未初始化，请在命令行手动执行一次：
REM   F:\MySQL\8.0.29\mysql-8.0.29-winx64\bin\mysqld.exe --defaults-file=F:\MySQL\my.ini --initialize-insecure --console

title MySQL 8.0.29 (lab-ticket-system)
echo Starting MySQL on port 3306 ...
echo Data directory: F:\MySQL\data
echo Close this window to stop MySQL.
echo.
"F:\MySQL\8.0.29\mysql-8.0.29-winx64\bin\mysqld.exe" --defaults-file="F:\MySQL\my.ini" --console
pause
