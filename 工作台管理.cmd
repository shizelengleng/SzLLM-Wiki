@echo off
chcp 65001 >nul
echo 1. 选择工作区
echo 2. 环境诊断
echo 3. 查看当前工作区服务
echo 4. 停止当前工作区服务（全部学科）
echo 5. 创建或修复桌面快捷方式
echo 6. 退出
choice /c 123456 /n /m "请选择 [1-6] "
if errorlevel 6 exit /b
if errorlevel 5 goto shortcut
if errorlevel 4 goto stop
if errorlevel 3 goto status
if errorlevel 2 goto doctor
"%~dp0启动工作台.cmd" choose
:stop
"%~dp0启动工作台.cmd" stop
:status
"%~dp0启动工作台.cmd" status
:doctor
"%~dp0启动工作台.cmd" doctor

:shortcut
"%~dp0启动工作台.cmd" shortcut
