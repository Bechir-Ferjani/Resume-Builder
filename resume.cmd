@echo off
rem Windows shortcut:  resume build my-resume   (same as: python resume.py build my-resume)
where py >nul 2>nul
if %errorlevel%==0 (py -3 "%~dp0resume.py" %*) else (python "%~dp0resume.py" %*)
exit /b %errorlevel%
