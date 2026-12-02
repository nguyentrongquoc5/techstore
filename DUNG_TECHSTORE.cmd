@echo off
cd /d "%~dp0"
echo Dung TechStore. Du lieu trong thu muc du an se duoc giu nguyen.
docker compose down
if errorlevel 1 (
    echo Docker Compose gap loi. Kiem tra Docker Desktop.
)
pause
