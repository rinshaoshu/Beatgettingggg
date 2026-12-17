@echo off
title beat下载工具
python "%~dp0bili_audio_gui.py"
if errorlevel 1 (
    echo.
    echo 启动失败，请把上面的报错信息发给我
    pause
)
