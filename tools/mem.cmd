@echo off
REM Lanzador de mem.py con el entorno de Sony-PMCA-RE.
REM Define SONY_PMCA_RE si el repo no esta en ..\Sony-PMCA-RE
setlocal
if "%SONY_PMCA_RE%"=="" set "SONY_PMCA_RE=%~dp0..\Sony-PMCA-RE"
if not exist "%SONY_PMCA_RE%\pmca-console.py" (
  echo No encuentro Sony-PMCA-RE en "%SONY_PMCA_RE%"
  echo Clona https://github.com/ma1co/Sony-PMCA-RE y define SONY_PMCA_RE.
  exit /b 1
)
set "PATH=%SONY_PMCA_RE%\.venv\Scripts;%PATH%"
"%SONY_PMCA_RE%\.venv\Scripts\python.exe" "%~dp0mem.py" %*
