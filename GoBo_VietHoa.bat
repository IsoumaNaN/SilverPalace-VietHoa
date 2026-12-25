@echo off
chcp 65001 >nul
echo ============================================================
echo   SILVER PALACE - GO BO BAN VIET HOA (KHOI PHUC GOC)
echo ============================================================
python "%~dp0scripts\build_and_install_viethoa.py" uninstall
echo.
echo Kiem tra an toan Anti-Ban sau khi go bo:
python "%~dp0scripts\sp_antiban_guard.py" audit
echo.
pause
