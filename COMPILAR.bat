@echo off
cd /d "%~dp0"
where nasm >nul 2>nul
if errorlevel 1 (
  echo Instale o NASM e adicione-o ao PATH.
  pause
  exit /b 1
)
nasm -f bin main.asm -o CORE.TMP
if errorlevel 1 (
  if exist CORE.TMP del CORE.TMP
  echo Falha de compilacao. CORE.COM anterior preservado.
  pause
  exit /b 1
)
move /y CORE.TMP CORE.COM >nul
echo CORE.COM compilado.
pause
