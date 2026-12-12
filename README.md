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

## Run the Docker MCP server in Kubernetes

Enable Kubernetes in Docker Desktop under **Settings > Kubernetes**, then wait
for the `docker-desktop` context to become available. Build the image from the
repository root if needed:

```powershell
docker build -t mcp-server -f mcpdocker\Dockerfile mcpdocker
```

From the repository root, apply the deployment and wait for it to be ready:

```powershell
kubectl apply -f mcpdocker\k8s\weather.yaml
kubectl rollout status deployment/weather-mcp
```

Forward the Kubernetes service to host port 8001. This avoids conflicting with
the Docker container if it is still using host port 8000:

```powershell
kubectl port-forward service/weather-mcp 8001:8000
```

Configure Claude to connect to `http://localhost:8001/sse`. Leave the
port-forward command running while using Claude.