@echo off
title Plaque Project installer
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_and_run.ps1"
timeout /t 20
