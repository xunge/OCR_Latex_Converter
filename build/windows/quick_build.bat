@echo off
REM Quick Build Script for DeepSeek OCR v2.0
REM Simplified version for rapid testing

echo Quick Build - DeepSeek OCR v2.0
echo.

REM Install PyInstaller if not present
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo Installing PyInstaller...
    pip install pyinstaller
)

REM Basic build command
echo Building executable...
pyinstaller --name="DeepSeek-OCR-v2" --onefile --windowed --clean ..\app.py

if exist "dist\DeepSeek-OCR-v2.exe" (
    echo.
    echo Success! Executable created:
    echo dist\DeepSeek-OCR-v2.exe
    echo.
    echo File size:
    dir "dist\DeepSeek-OCR-v2.exe" | find "DeepSeek-OCR-v2.exe"
    echo.
    echo You can now run: dist\DeepSeek-OCR-v2.exe
) else (
    echo.
    echo Build failed! Please check the error messages above.
)

echo.
pause