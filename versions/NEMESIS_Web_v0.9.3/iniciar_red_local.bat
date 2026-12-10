@echo off
cd /d "%~dp0"
echo SOLO PRUEBAS EN RED PRIVADA DE CONFIANZA. Sin autenticacion.
choice /M "Continuar"
if errorlevel 2 exit /b
ipconfig
where py >nul 2>nul
if errorlevel 1 (python server.py --lan) else (py -3 server.py --lan)
pause
