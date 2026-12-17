@echo off
title Beat Audio Downloader
python "%~dp0bili_audio_gui.py"
if errorlevel 1 (
    echo.
    echo Launch failed. See the error message above.
    pause
)
