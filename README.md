# MCPServer

## Run the weather server with the MCP Inspector (Windows)

Run `.\run-mcp-dev.cmd` from PowerShell. The launcher starts the Inspector with
the signed Python 3.15 environment and adds Node.js to `PATH`, avoiding the
blocked project `.venv` and generated command launchers.

## Run the Groq chat client (Windows)

Set `GROQ_API_KEY` in the project-root `.env` file, then run:

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:LOCALAPPDATA\Programs\Python\Python315\envs\MCPServer"
uv sync
uv run .\server\client.py
```

The client uses the Groq SDK and the MCP Python SDK directly, without the
LangChain/LangGraph native `ormsgpack` dependency. It starts the weather server
configured in `server\weather.json` using the active project interpreter.