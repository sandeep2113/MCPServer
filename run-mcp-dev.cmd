@echo off
setlocal
pushd "%~dp0"
set "PATH=%ProgramFiles%\nodejs;%PATH%"
"%ProgramFiles%\nodejs\npx.cmd" @modelcontextprotocol/inspector "%LOCALAPPDATA%\Programs\Python\Python315\envs\MCPServer\Scripts\python.exe" -c "from mcp.cli import app; app()" run .\server\weather.py
set "exit_code=%ERRORLEVEL%"
popd
exit /b %exit_code%
