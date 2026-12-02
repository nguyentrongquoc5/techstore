@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0BAT_DAU_TECHSTORE.ps1"
if errorlevel 1 (
    echo.
    echo Khong khoi dong duoc. Xem thong bao loi o tren.
    pause
    exit /b 1
)
echo.
echo Nhan phim bat ky de dong cua so nay. Website van chay trong Docker.
pause >nul
