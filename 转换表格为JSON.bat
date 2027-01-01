@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title 西游（JW）· 表格转 JSON

echo ============================================
echo   西游（JW） · 表格转 JSON
echo   table\导航数据表.xlsx  -^>  data\sites.json
echo ============================================
echo.

set "PY="
where py >nul 2>nul && set "PY=py -3"
if defined PY goto run
where python >nul 2>nul && set "PY=python"
if defined PY goto run
goto nopython

:run
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
%PY% "tools\table_to_json.py" "table\导航数据表.xlsx" "data\sites.json"
if errorlevel 9009 goto nopython
if errorlevel 1 goto failed
echo.
echo 正在用新数据刷新本地预览页 index.html ...
%PY% "build.py"
echo.
echo [完成] data\sites.json 已更新。
echo 下一步：打开 GitHub 仓库里的 data\sites.json，把内容整段替换成刚生成的文件内容并提交，
echo 约 1 分钟后网站自动更新；本地也可以直接双击 index.html 先看效果。
echo.
pause
exit /b 0

:failed
echo.
echo [失败] 表格校验没通过：请按上面的行号回 Excel 修改，保存后再双击本文件重试。
echo 也可以用浏览器转换：双击 tools\table-to-json.html，把表格拖进去即可。
echo.
pause
exit /b 1

:nopython
echo 这台电脑没有找到 Python，已为你打开浏览器版转换工具。
echo 把 table\导航数据表.xlsx 拖进页面，点「下载 sites.json」，
echo 再用下载的文件覆盖 data\sites.json 即可。
echo.
start "" "%~dp0tools\table-to-json.html"
pause
exit /b 0
