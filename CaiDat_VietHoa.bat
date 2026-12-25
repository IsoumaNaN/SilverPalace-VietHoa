@echo off
chcp 65001 >nul
echo ============================================================
echo   SILVER PALACE - CAI DAT BAN VIET HOA (SpLocalContent)
echo ============================================================
python "%~dp0scripts\build_and_install_viethoa.py" install
echo.
echo Kiem tra an toan Anti-Ban truoc khi vao game:
python "%~dp0scripts\sp_antiban_guard.py" audit
echo.
pause
