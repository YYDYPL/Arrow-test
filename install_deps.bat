@echo off
setlocal

cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON_CMD=py"
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        set "PYTHON_CMD=python"
    ) else (
        echo [ERROR] 未找到 Python，请先安装 Python 3.10+ 并加入 PATH。
        pause
        exit /b 1
    )
)

if not exist ".venv" (
    echo [INFO] 正在创建虚拟环境 .venv ...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] 虚拟环境创建失败。
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 (
    echo [ERROR] 虚拟环境激活失败。
    pause
    exit /b 1
)

echo [INFO] 正在升级 pip ...
python -m pip install --upgrade pip
if errorlevel 1 (
    echo [ERROR] pip 升级失败。
    pause
    exit /b 1
)

echo [INFO] 正在安装项目依赖 ...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] 依赖安装失败。
    pause
    exit /b 1
)

echo.
echo [SUCCESS] 依赖安装完成。
echo [TIP] 运行程序可执行：.venv\Scripts\python.exe main.py
pause
