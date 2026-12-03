@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Venstocoin Bot & Mini App

echo ==========================================
echo   Запуск Venstocoin Bot ^& Mini App...
echo ==========================================

if not exist ".venv\Scripts\python.exe" (
    echo Создаю виртуальное окружение .venv...
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

REM Освобождаем порт 8000, если старый процесс ещё висит
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a >nul 2>&1
)

".venv\Scripts\python.exe" -u start_bot.py
if errorlevel 1 (
    echo.
    echo Бот остановлен с ошибкой.
    pause
)
