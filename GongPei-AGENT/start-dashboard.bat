@echo off
chcp 65001 >nul
echo ========================================
echo   工珮 AGENT - Web 仪表盘启动器
echo ========================================
echo.

cd /d "%~dp0"

echo [1/2] 检查项目目录...
if not exist "app\web\server.py" (
    echo [错误] 未找到 app\web\server.py
    pause
    exit /b 1
)
echo [完成] 项目目录检查通过
echo.

echo [2/2] 启动 Web 服务...
echo   地址: http://localhost:9090
echo   按 Ctrl+C 停止服务
echo ========================================
echo.

python main_web.py --open
pause
