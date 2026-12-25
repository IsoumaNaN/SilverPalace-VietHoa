@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

set "ROOT=%~dp0"
set "PY_FOUND="
set "PYW_FOUND="

:: Tim dung Python co san PyQt6 (uu tien pythonw.exe cung thu muc de an cua so den)
for /f "delims=" %%I in ('where python 2^>nul') do (
    if not defined PY_FOUND (
        "%%I" -c "import PyQt6" >nul 2>&1
        if !errorlevel! equ 0 (
            set "PY_FOUND=%%I"
            if exist "%%~dpIpythonw.exe" set "PYW_FOUND=%%~dpIpythonw.exe"
        )
    )
)

if defined PYW_FOUND (
    start "" "%PYW_FOUND%" "%ROOT%launcher.py"
    exit /b 0
)

if defined PY_FOUND (
    start "" "%PY_FOUND%" "%ROOT%launcher.py"
    exit /b 0
)

echo ============================================================
echo   SILVER PALACE - VIET HOA MINI LAUNCHER
echo ============================================================
echo [!] Chua tim thay PyQt6 de mo giao dien do hoa.
echo     Ban co the:
echo       [1] Tu dong cai PyQt6 (pip install -r requirements.txt)
echo       [2] Cai truc tiep ban Viet Hoa bang dong lenh (khong can PyQt6)
echo.
set /p "CH=Chon 1 hoac 2 (Enter = 1): "
if "%CH%"=="2" (
    call "%ROOT%CaiDat_VietHoa.bat"
    exit /b %errorlevel%
)

python -m pip install -r "%ROOT%requirements.txt"
if errorlevel 1 (
    echo [LOI] Cai PyQt6 that bai. Ban van co the dung CaiDat_VietHoa.bat!
    pause
    exit /b 1
)

for /f "delims=" %%I in ('where python 2^>nul') do (
    if exist "%%~dpIpythonw.exe" (
        start "" "%%~dpIpythonw.exe" "%ROOT%launcher.py"
        exit /b 0
    )
)
start "" python "%ROOT%launcher.py"
exit /b 0
