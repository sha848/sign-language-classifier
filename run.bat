@echo off
echo ==========================================
echo   SignSense AI - Sign Language Detector
echo ==========================================
echo.
echo Installing dependencies...
python install.py
echo.
echo Starting server...
python app.py
pause
