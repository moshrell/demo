@echo off
chcp 65001 >nul
title Рендер для Claude: окно не закрывать
set BL=D:\Webdesign\tools\blender\blender.exe
set Q=%~dp0queue
if not exist "%Q%" mkdir "%Q%"
start "" /min powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0wach.ps1"
echo Жду задания от Claude. Окно не закрывать, ноутбук держать на зарядке.
echo Закрыть окно = остановить рендер. Готовые кадры не пропадут.
:loop
echo %time% > "%Q%\lebt.txt"
for %%F in ("%Q%\*.job.cmd") do call :run "%%~F" "%%~nF"
timeout /t 3 /nobreak >nul
goto loop
:run
echo [%time%] Начал %~2
move /y "%~1" "%Q%\%~2.go.cmd" >nul
call "%Q%\%~2.go.cmd"
move /y "%Q%\%~2.go.cmd" "%Q%\%~2.done" >nul
echo [%time%] Закончил %~2
exit /b
