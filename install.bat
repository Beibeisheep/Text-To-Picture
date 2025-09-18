@echo off
chcp 65001 >nul
setlocal

echo ==========================================================
echo  首次运行环境配置脚本
echo ==========================================================
echo.
echo 正在尝试自动查找 python.exe ...

:: 自动查找 Python
for /f "delims=" %%i in ('where python.exe 2^>nul') do (
  set PYTHON_PATH=%%i
  goto found
)

:notfound
echo ----------------------------------------------------------
echo 自动查找失败！
echo ----------------------------------------------------------
echo.
set /p PYTHON_PATH="请拖拽 python.exe 到此窗口后回车: "

:: 去掉可能的引号
set PYTHON_PATH=%PYTHON_PATH:"=%

if not exist "%PYTHON_PATH%" (
  echo 错误：路径无效！
  pause
  exit /b
)

:found
echo 找到 Python 路径: %PYTHON_PATH%
echo %PYTHON_PATH% > "%~dp0python_path.cfg"

echo.
echo ==========================================================
echo  配置成功！以后直接双击 run.bat 使用。
echo ==========================================================
pause
exit
