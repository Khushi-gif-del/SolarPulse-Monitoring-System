@echo off
echo 🚀 Starting SolarPulse AI...
echo.

REM Clear Streamlit cache
echo 🧹 Clearing Streamlit cache...
if exist "%TEMP%\streamlit" rmdir /s /q "%TEMP%\streamlit"
if exist "%USERPROFILE%\.streamlit" rmdir /s /q "%USERPROFILE%\.streamlit"
if exist "data\__pycache__" rmdir /s /q "data\__pycache__"
if exist "__pycache__" rmdir /s /q "__pycache__"

echo ✅ Cache clearing completed!
echo.
echo 🌟 Launching Streamlit application...
echo.

REM Start the application
python start_app.py

pause
