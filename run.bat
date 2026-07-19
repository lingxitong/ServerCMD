@echo off
chcp 65001 >nul
cd /d "%~dp0"
"C:\Users\Administrator\anaconda3\python.exe" main.py
if errorlevel 1 pause
