@echo off
setlocal

:: Activate Anaconda environment
call "%UserProfile%\anaconda3\Scripts\activate.bat" invoices

:: Change to the directory where THIS bat file lives
cd /d "%~dp0"

:: Run Python script
python app.py
