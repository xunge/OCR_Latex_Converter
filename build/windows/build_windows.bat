@echo off
REM DeepSeek OCR v2.0 - Windows Build Script
REM This script builds the GUI application into a Windows executable

echo ==========================================
echo DeepSeek OCR v2.0 - Windows Build Script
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

echo Python version:
python --version
echo.

REM Check if required files exist
if not exist "..\app.py" (
    echo Error: app.py not found in parent directory
    echo Please run this script from the build/windows/ directory
    echo Or run from project root using: build\windows\build_windows.bat
    pause
    exit /b 1
)

if not exist "..\requirements-app.txt" (
    echo Error: requirements-app.txt not found in parent directory
    echo Please ensure the requirements file exists
    pause
    exit /b 1
)

echo Installing/updating dependencies...
pip install -r ..\requirements-app.txt
if errorlevel 1 (
    echo Error: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo Dependencies installed successfully!
echo.

REM Clean previous builds
echo Cleaning previous builds...
if exist "dist" rmdir /s /q dist
if exist "build" rmdir /s /q build
if exist "DeepSeek-OCR-v2-Windows" rmdir /s /q DeepSeek-OCR-v2-Windows
if exist "*.spec" del /q *.spec

echo Previous builds cleaned.
echo.

REM Run the Python build script
echo Building executable...
python build_windows_exe.py
if errorlevel 1 (
    echo Error: Build failed
    pause
    exit /b 1
)

echo.
echo ==========================================
echo Build completed successfully!
echo ==========================================
echo.
echo Your Windows executable has been created in:
echo   DeepSeek-OCR-v2-Windows\DeepSeek-OCR-v2.exe
echo.
echo To test the application:
echo   1. Navigate to DeepSeek-OCR-v2-Windows folder
echo   2. Double-click DeepSeek-OCR-v2.exe
echo   3. Or run run_app.bat
echo.
echo The portable package can now be distributed to Windows users.
echo.
pause