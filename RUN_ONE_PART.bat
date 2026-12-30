@echo off
title Plaque Project - one part
cd /d "%~dp0"
set PYTHONPATH=
set /p N=Which part do you want to run (1 to 9)? 
venv\Scripts\python.exe run_all.py %N%
start "" results\report.html
pause
