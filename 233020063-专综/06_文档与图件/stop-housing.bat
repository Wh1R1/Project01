@echo off
REM ============================================================
REM  二手房数据看板 一键关闭脚本 (Windows 侧调用 WSL)
REM ============================================================
title 二手房数据看板 - 关闭中...

echo 关闭前端 (5173)...
wsl -e bash -lc "fuser -k 5173/tcp" 2>nul

echo 关闭后端 (8081)...
wsl -e bash -lc "fuser -k 8081/tcp" 2>nul

echo 关闭 MySQL (3306, 优先优雅关闭)...
wsl -u root -e bash -lc "mysqladmin shutdown" 2>nul || wsl -u root -e bash -lc "fuser -k 3306/tcp" 2>nul

echo.
echo 三层服务已关闭。
pause
