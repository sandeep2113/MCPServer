import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from groq import AsyncGroq
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

MODEL = "openai/gpt-oss-120b"
MAX_STEPS = 15
SYSTEM_PROMPT = (
    "You are a helpful weather assistant. Use the available MCP tools when "
    "they can answer the user's question. Do not invent weather data."
)


def load_server_parameters(project_root: Path) -> StdioServerParameters:
    config_path = project_root / "server" / "weather.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    servers = config.get("mcpServers")
    if not isinstance(servers, dict) or len(servers) != 1:
        raise ValueError(f"{config_path} must define exactly one MCP server.")

    server_name, server_config = next(iter(servers.items()))
    if not isinstance(server_config, dict):
        raise ValueError(f"Configuration for MCP server {server_name!r} must be an object.")

    command = server_config.get("command")
    args = server_config.get("args", [])
    if not isinstance(command, str) or not isinstance(args, list) or not all(
        isinstance(arg, str) for arg in args
    ):
        raise ValueError(f"Configuration for MCP server {server_name!r} has invalid command or args.")

    if Path(command).name.lower() in {"python", "python.exe", "python3", "python3.exe"}:
        command = sys.executable

    if args and Path(args[0]).suffix.lower() == ".py" and not Path(args[0]).is_absolute():
        args[0] = str((project_root / args[0]).resolve())

    return StdioServerParameters(command=command, args=args, cwd=project_root)


def make_groq_tools(mcp_tools: list[Any]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.inputSchema,
            },
        }
        for tool in mcp_tools
    ]


def get_tool_result_text(result: Any) -> str:
    text = "\n".join(item.text for item in result.content if item.type == "text")
    if not text and result.structuredContent is not None:
        text = json.dumps(result.structuredContent)
    if result.isError:
        return f"Tool error: {text or 'The tool returned an error.'}"
    return text or "The tool returned no text content."


async def run_agent(
    llm: AsyncGroq,
    session: ClientSession,
    tools: list[dict[str, Any]],
    messages: list[dict[str, Any]],
    user_input: str,
) -> str:
    messages.append({"role": "user", "content": user_input})

    for _ in range(MAX_STEPS):
        response = await llm.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
        )
        assistant_message = response.choices[0].message
        assistant_entry: dict[str, Any] = {"role": "assistant"}
        if assistant_message.content is not None:
            assistant_entry["content"] = assistant_message.content
        if assistant_message.tool_calls:
            assistant_entry["tool_calls"] = [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in assistant_message.tool_calls
            ]
        messages.append(assistant_entry)

        if not assistant_message.tool_calls:
            return assistant_message.content or ""

        for tool_call in assistant_message.tool_calls:
            arguments = json.loads(tool_call.function.arguments)
            if not isinstance(arguments, dict):
                raise ValueError(
                    f"Arguments for tool {tool_call.function.name!r} must be a JSON object."
                )
            result = await session.call_tool(tool_call.function.name, arguments)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": get_tool_result_text(result),
                }
            )

    raise RuntimeError(f"The assistant exceeded the {MAX_STEPS}-step tool limit.")


async def run_memory_chat() -> None:
    project_root = Path(__file__).resolve().parents[1]
    load_dotenv(project_root / ".env")
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing; set it in the project .env file or environment.")

    server_parameters = load_server_parameters(project_root)
    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]

    print("Initializing chat...")

    async with AsyncGroq(api_key=api_key) as llm:
        async with stdio_client(server_parameters) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                mcp_tools = (await session.list_tools()).tools
                if not mcp_tools:
                    raise RuntimeError("The configured MCP server exposed no tools.")
                tools = make_groq_tools(mcp_tools)

                print("\n===== Interactive MCP Chat =====")
                print("Type 'exit' or 'quit' to end the conversation")
                print("Type 'clear' to clear conversation history")
                print("==================================\n")

                while True:
                    user_input = input("\nYou: ").strip()
                    if user_input.lower() in {"exit", "quit"}:
                        print("Ending conversation...")
                        break
                    if user_input.lower() == "clear":
                        messages[:] = [{"role": "system", "content": SYSTEM_PROMPT}]
                        print("Conversation history cleared.")
                        continue
                    if not user_input:
                        continue

                    print("\nAssistant: ", end="", flush=True)
                    try:
                        response = await run_agent(llm, session, tools, messages, user_input)
                        print(response)
                    except Exception as exc:
                        print(f"\nError: {exc}")


if __name__ == "__main__":
    asyncio.run(run_memory_chat())
