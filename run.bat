@echo off
chcp 65001 >nul
setlocal
echo made by Beibeisheep
set SCRIPT_DIR=%~dp0

:: 检查配置文件
if not exist "%SCRIPT_DIR%python_path.cfg" (
  echo 未检测到 Python 配置！
  echo 请先运行 install.bat
  pause
  exit /b
)

set /p PYTHON_EXE=<"%SCRIPT_DIR%python_path.cfg"

echo 使用的 Python 路径: "%PYTHON_EXE%"
echo 正在检查 Pillow 库...

"%PYTHON_EXE%" -c "import PIL" >nul 2>&1
if errorlevel 1 (
  echo 未找到 Pillow，正在安装...
  "%PYTHON_EXE%" -m pip install Pillow
  if errorlevel 1 (
    echo 安装失败，请手动运行:
    echo "%PYTHON_EXE%" -m pip install Pillow
    pause
    exit /b
  )
)

echo.
echo 请输入要转换的文字：
echo (多行输入，最后 Ctrl+Z 然后回车)
copy con "%SCRIPT_DIR%temp_text.txt"

if not exist "%SCRIPT_DIR%temp_text.txt" (
  echo 未输入内容，已退出。
  pause
  exit /b
)

echo.
echo 正在生成图片...
"%PYTHON_EXE%" "%SCRIPT_DIR%main.py" "%SCRIPT_DIR%temp_text.txt"

del "%SCRIPT_DIR%temp_text.txt"

echo.
echo 完成！结果已保存到 output 文件夹。
pause
exit
