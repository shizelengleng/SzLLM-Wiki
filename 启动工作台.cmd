@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
set "PYTHON=python"
python -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 goto ready
set "PYTHON=py -3"
py -3 -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 goto ready
echo Python 3.11+ required. Install Python with Tcl/Tk and add it to PATH.
pause
popd
exit /b 1
:ready
%PYTHON% -X utf8 scripts\launcher.py %*
if errorlevel 1 goto failed
if not "%~1"=="" pause
popd
exit /b 0
:failed
pause
popd
exit /b 1
