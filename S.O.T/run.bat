@echo off
chcp 65001 >nul
echo ========================================
echo    Запуск Счётчика Машин + Бот
echo ========================================
echo.

:: Запуск Streamlit в фоне
start "" streamlit run app.py --server.port 8501 --server.headless true

:: Запуск Telegram бота
python bot.py

pause
