@echo off
rem Образец задания. Имя обязательно *.job.cmd, положить в queue (сначала как .tmp, потом переименовать). Строки CRLF.
set S=D:\Webdesign\_render\PROJEKT
"%BL%" -b --factory-startup -P "%S%\build.py" -- out=%S%\tel w=720 h=1280 spp=64 frames=all gpu=1 cam=tel 2>&1 | findstr /c:"FRAME" /c:"DEVICE" /c:"DONE" /c:"Error" /c:"Traceback" /c:"not found"
"%BL%" -b --factory-startup -P "%S%\build.py" -- out=%S%\pc w=1920 h=1080 spp=64 frames=all gpu=1 cam=pc 2>&1 | findstr /c:"FRAME" /c:"DEVICE" /c:"DONE" /c:"Error" /c:"Traceback" /c:"not found"
