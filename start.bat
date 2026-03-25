@echo off
REM ===================================
REM LifeAssistantAgent v2.0 快速启动脚本
REM ===================================

echo.
echo ========================================
echo  LifeAssistantAgent v2.0 - 快速启动
echo ========================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.10+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/6] 检查 Python... OK
echo.

REM 检查 .env 文件
if not exist .env (
    echo [2/6] 创建 .env 文件...
    copy .env.example .env >nul
    echo.
    echo ========================================
    echo  重要提示：请配置 API Key
    echo ========================================
    echo.
    echo 1. 打开 .env 文件
    echo 2. 找到: DEEPSEEK_API_KEY=YOUR_API_KEY_HERE
    echo 3. 替换为你的实际 API Key
    echo 4. 保存文件
    echo.
    echo 按任意键打开 .env 文件进行编辑...
    pause >nul
    notepad .env
    echo.
    echo 配置完成后，请重新运行此脚本
    pause
    exit /b 0
) else (
    echo [2/6] 检查 .env 文件... OK
)

REM 检查虚拟环境
if not exist .venv (
    echo [3/6] 创建虚拟环境...
    python -m venv .venv
    echo     虚拟环境创建成功
) else (
    echo [3/6] 检查虚拟环境... OK
)

REM 激活虚拟环境
echo [4/6] 激活虚拟环境...
call .venv\Scripts\activate.bat

REM 安装依赖
echo [5/6] 安装依赖...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)
echo     依赖安装成功

REM 初始化数据库
echo [6/6] 初始化数据库...
python -c "from backend.models import init_db; import asyncio; asyncio.run(init_db())" 2>nul
if errorlevel 1 (
    echo     数据库初始化跳过（可能已存在）
) else (
    echo     数据库初始化成功
)

echo.
echo ========================================
echo  启动完成！
echo ========================================
echo.
echo 后端服务将在 http://localhost:8000 启动
echo API 文档: http://localhost:8000/docs
echo.
echo 按 Ctrl+C 停止服务
echo.
echo ========================================
echo.

REM 启动后端服务
cd backend
uvicorn main:app --reload --port 8000

pause
