@echo off
rem Doble clic para abrir la Central de Emergencias.
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -X utf8 main.py %*
if errorlevel 1 (
    echo.
    echo Si dice que no encuentra Python: instalalo desde https://www.python.org
    echo tildando "Add python.exe to PATH". Mas ayuda en README.md
    pause
)
