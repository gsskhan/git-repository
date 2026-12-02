import asyncio
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from mcp import Client, StdioServerParameters
from openai import AsyncOpenAI

load_dotenv()

MAX_TOOL_TURNS = 6


def _resolve_server_script(server_script: str | Path) -> Path:
    script_path = Path(server_script)
    if script_path.is_absolute():
        return script_path
    sibling = Path(__file__).resolve().parent / script_path
    return sibling if sibling.exists() else script_path.resolve()


def _to_openai_tools(mcp_tools_result) -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.input_schema,
            },
        }
        for tool in mcp_tools_result.tools
    ]


class GroqMCPClient:
    def __init__(self, model: str) -> None:
        self.model = model
        self.groq = AsyncOpenAI(
            api_key=os.environ["GROQ_API_KEY"],
            base_url="https://api.groq.com/openai/v1",
        )

    async def ask(
        self,
        mcp_client: Client,
        user_prompt: str,
        openai_tools: list[dict],
    ) -> str:
        messages: list[dict] = [
            {
                "role": "system",
                "content": (
                    "You are a helpful expense assistant. Use the provided tools "
                    "to record, inspect, or summarize expenses accurately."
                ),
            },
            {"role": "user", "content": user_prompt},
        ]

        for _ in range(MAX_TOOL_TURNS):
            response = await self.groq.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
            )
            msg = response.choices[0].message
            tool_calls = msg.tool_calls or []

            if not tool_calls:
                return msg.content or ""

            messages.append(
                {
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in tool_calls
                    ],
                }
            )

            for tc in tool_calls:
                args = json.loads(tc.function.arguments or "{}")
                result = await mcp_client.call_tool(tc.function.name, arguments=args)
                tool_text = "\n".join(
                    block.text for block in result.content if hasattr(block, "text")
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": tool_text,
                    }
                )

        return "Reached maximum tool-calling turns without a final response."


async def main() -> None:
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    agent = GroqMCPClient(model=model)
    script_path = _resolve_server_script("server.py")
    params = StdioServerParameters(command=sys.executable, args=[str(script_path)])

    async with Client(params) as mcp_client:
        openai_tools = _to_openai_tools(await mcp_client.list_tools())
        answer = await agent.ask(
            mcp_client=mcp_client,
            user_prompt="Log $14.50 for coffee under food and show my spending summary.",
            openai_tools=openai_tools,
        )
        print(answer)


if __name__ == "__main__":
    asyncio.run(main())