@echo off
setlocal
pushd "%~dp0" || exit /b 2
title VerdictBench - Offline review
set "PY="
py -3 -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1 && set "PY=py -3"
if not defined PY (
  python -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1 && set "PY=python"
)
if not defined PY (
  echo Install Python 3.10 or later with Tcl/Tk, then reopen this file.
  if /I not "%~1"=="--check" pause
  popd
  exit /b 2
)
if /I "%~1"=="--check" goto check
:menu
echo.
echo    VerdictBench   /   Offline assessment review
echo.
echo    1   Open the 36-case example
echo    2   Review your files or check a saved result
echo    3   Run the offline Python tests
echo    4   Prepare an assessor packet
echo    5   Exit
echo.
choice /c 12345 /n /m "Choose 1, 2, 3, 4 or 5  "
if errorlevel 5 goto finish
if errorlevel 4 goto packet
if errorlevel 3 goto tests
if errorlevel 2 goto files
%PY% review.py --demo --open
goto menu
:files
%PY% review.py --choose
goto menu
:tests
%PY% -m unittest discover
goto menu
:packet
%PY% review.py --packet
goto menu
:check
%PY% -c "from demo import demo; from review import same_json; assert same_json(demo(), demo())"
set "RC=%ERRORLEVEL%"
popd
exit /b %RC%
:finish
popd
endlocal
