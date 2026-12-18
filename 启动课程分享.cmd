@echo off
setlocal
chcp 65001 >nul
set "SZLL_COURSE=F:\矢泽冷冷\大二\学科\考试\c\期末复习书\验收\Wiki多来源验收\subjects\数据结构\converted"
python -X utf8 -u "%~dp0scripts\launch_share.py" %*
if errorlevel 1 (
  pause
  exit /b 1
)
exit /b 0
