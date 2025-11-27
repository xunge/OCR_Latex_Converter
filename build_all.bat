@echo off
REM Universal build script for Windows users
REM This script detects the platform and runs the appropriate build script

echo ==========================================
echo DeepSeek OCR v2.0 - Universal Build Script
echo ==========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

echo Running universal build script...
echo.
python build.py
if errorlevel 1 (
    echo.
    echo Build failed! Please check the error messages above.
) else (
    echo.
    echo Build completed successfully!
)

echo.
pause