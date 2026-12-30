@echo off
title Plaque Project - everything
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_everything.ps1"
timeout /t 20
