@echo off
rem Doble clic para correr las pruebas automaticas de TADs y algoritmos.
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -X utf8 pruebas.py
pause
