import asyncio
import logging

from mcp.server.fastmcp import FastMCP
from mcp.shared.exceptions import McpError
from mcp.shared.memory import create_connected_server_and_client_session

logging.disable(logging.CRITICAL)  # keep the SDK's own logs out of the lesson output
CONTROL = {"prompts": "user", "resources": "application", "tools": "model"}
server = FastMCP("support-desk")


@server.prompt(title="Draft a refund reply")
def refund_reply(order_id: str, tone: str = "polite") -> str:
    """Draft a customer reply about a refund."""
    return f"Write a {tone} reply to the customer about the refund for order {order_id}."


@server.tool()
def order_status(order_id: str) -> str:
    """Return a synthetic order status."""
    return "shipped" if order_id == "A-7" else "unknown"


def describe_capabilities(session) -> list:
    declared = session.get_server_capabilities().model_dump(exclude_none=True)
    return [f"{name} (controlled by {who})" for name, who in CONTROL.items() if name in declared]


async def show_prompts(session) -> None:
    for prompt in (await session.list_prompts()).prompts:
        args = ", ".join(f"{a.name}{'*' if a.required else ''}" for a in prompt.arguments)
        print(f"prompt {prompt.name}({args}) title={prompt.title!r}")
    rendered = await session.get_prompt("refund_reply", {"order_id": "A-7"})
    message = rendered.messages[0]
    print(f"rendered: role={message.role} text={message.content.text!r}")


async def show_error(session) -> None:
    try:
        await session.get_prompt("refund_reply", {})
    except McpError as error:
        print("missing argument ->", error.error.message)


async def main() -> None:
    async with create_connected_server_and_client_session(server) as session:
        for line in describe_capabilities(session):
            print("declared:", line)
        await show_prompts(session)
        await show_error(session)
        print("resources listed:", len((await session.list_resources()).resources))
        print("tool call:", (await session.call_tool("order_status", {"order_id": "A-7"})).content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
