@echo off
title Fantasy Cricket Arena
cd /d "%~dp0"

if exist "C:\Users\HP\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe" (
    start "" "C:\Users\HP\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe" main.py
) else if exist "C:\Users\HP\AppData\Local\Python\pythoncore-3.14-64\python.exe" (
    start "" "C:\Users\HP\AppData\Local\Python\pythoncore-3.14-64\python.exe" main.py
) else (
    python main.py
)
