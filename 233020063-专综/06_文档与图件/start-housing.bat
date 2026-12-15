@echo off
REM ============================================================
REM  二手房数据看板 一键启动脚本 (Windows 侧调用 WSL)
REM  顺序: MySQL(root) -> 后端(8081) -> 前端(5173)
REM  用法: 双击本文件，或 CMD 中执行 start-housing.bat
REM ============================================================
title 二手房数据看板 - 启动中...

echo [1/3] 正在启动 MySQL (需要 root，WSL 内运行)...
start "MySQL" wsl -u root -e bash -lc "mkdir -p /run/mysqld && chown mysql:mysql /run/mysqld && mysqld --user=mysql"
timeout /t 6 >nul

echo [2/3] 正在启动后端 (Spring Boot, 端口 8081)...
start "Backend" wsl -e bash -lc "/usr/lib/jvm/java-17-openjdk-amd64/bin/java -jar /home/lenovo/hb-build/target/housing-backend-0.0.1-SNAPSHOT.jar --server.port=8081"
timeout /t 10 >nul

echo [3/3] 正在启动前端 (Vue3 + Vite, 端口 5173)...
start "Frontend" wsl -e bash -lc "cd ~/housing-frontend && npm run dev"

echo.
echo ============================================================
echo  启动完成！请等待各窗口出现监听日志后访问:
echo    前端页面 : http://localhost:5173
echo    后端接口 : http://localhost:8081/api/cities
echo ============================================================
echo.
echo  关闭项目请运行同目录下的 stop-housing.bat
pause
