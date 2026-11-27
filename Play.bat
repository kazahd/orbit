@echo off
py -3.12 "%~dp0orbit.py"
if errorlevel 1 pause
