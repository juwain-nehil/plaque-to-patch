@echo off
title Plaque Project - LAMMPS fix
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0fix_lammps.ps1"
timeout /t 20
