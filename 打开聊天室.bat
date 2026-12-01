@echo off
chcp 65001 >nul
cd /d "%~dp0"
setlocal

echo ============================================
echo   TACO 聊天室 一键启动
echo ============================================
echo.

REM ---------- 1. 找一个可用的 Python（优先 py -3） ----------
set "PY="
py -3 -c "import sys" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if not defined PY (
    python -c "import sys" >nul 2>&1
    if not errorlevel 1 set "PY=python"
)
if not defined PY (
    echo [错误] 没有找到可用的 Python 3。
    echo         请先安装 Python 3.10+ 并勾选 "Add python.exe to PATH"：
    echo         https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

REM ---------- 2. 首次运行：建虚拟环境 + 装依赖 ----------
if not exist ".venv\Scripts\python.exe" (
    echo [配置] 首次运行：正在创建虚拟环境 .venv ...
    %PY% -m venv .venv
    if errorlevel 1 (
        echo [错误] 创建虚拟环境失败。
        pause
        exit /b 1
    )
    echo [配置] 正在安装依赖（首次较慢，请耐心等待）...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 依赖安装失败，请检查网络后重新双击本脚本。
        pause
        exit /b 1
    )
)

REM ---------- 3. 首次运行：准备 .env ----------
if not exist ".env" (
    echo [配置] 未找到 .env，已从 .env.example 复制一份。
    copy /Y ".env.example" ".env" >nul
    echo        如需 @Agent 问答，请编辑 .env 填入 LLM_API_KEY / LLM_MODEL_ID
    echo        （不填也能正常聊天、下棋、图片、定时提醒，只是 Agent 会回"暂不可用"）。
    echo.
)

REM ---------- 4. 启动服务端（如未运行） ----------
netstat -ano | findstr "LISTENING" | findstr ":10086" >nul 2>&1
if not errorlevel 1 (
    echo [1/2] 检测到服务端已在运行，直接复用（不重复启动）
) else (
    echo [1/2] 正在启动服务端...
    start "TACO 服务端" cmd /k "chcp 65001 >nul && .venv\Scripts\python.exe -m server.main"
    echo       等待服务端就绪...
    timeout /t 4 /nobreak >nul
)

REM ---------- 5. 启动客户端（如未运行） ----------
netstat -ano | findstr "LISTENING" | findstr ":8765" >nul 2>&1
if not errorlevel 1 (
    echo [2/2] 检测到客户端桥已在运行，直接打开界面
    start "" "http://127.0.0.1:8765/"
) else (
    echo [2/2] 正在启动客户端（会自动弹出界面窗口）...
    start "TACO 客户端" cmd /k "chcp 65001 >nul && .venv\Scripts\python.exe -m client.bridge"
)

echo.
echo 完成。注册/登录即可使用。
echo 用完关掉对应的黑色窗口即可（关「服务端」窗口 = 关服务器）。
echo.
timeout /t 5 >nul
exit /b 0
