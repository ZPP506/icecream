@echo off
REM Run Local Connector from install directory (working dir for .env / PyInstaller)
cd /d "%~dp0"
start "" /MIN chatbot-connector.exe
