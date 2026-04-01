import sys
import json
import asyncio
import logging
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from orchestrator.llm_client import call_llm, extract_tool_calls, mcp_tools_to_openai_format

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

SERVER_PARAMS = StdioServerParameters(
    command=sys.executable,
    args=["server/main.py"]
)

async def call_mcp_tool(session: ClientSession, tool_name: str, arguments: dict) -> str:
    """Invoke a single MCP tool by name and return its text result.

    Args:
        session: Active MCP client session.
        tool_name: Name of the MCP tool to call.
        arguments: Keyword arguments to pass to the tool.

    Returns:
        The text content from the tool's response.
    """
    
    logger.info(f"[Orchestrator] Calling MCP tool: {tool_name}({arguments})")
    
    result = await session.call_tool(tool_name, arguments)
    
    result_text = result.content[0].text
    logger.info(f"[Orchestrator] Calling MCP response: {result_text}")
    
    return result_text

async def run_conversation(session: ClientSession, openai_tools: list[dict], user_input: str) -> str:
    """Run one conversation turn: send user input to the LLM, execute any tool calls, and return the final answer.

    Args:
        session: Active MCP client session for tool execution.
        openai_tools: Tool definitions in OpenAI function-calling format.
        user_input: The user's message for this turn.

    Returns:
        The LLM's final text response after any tool calls are resolved.
    """
    
    logger.info(
        f"{'='*60}\n"
        f"[Orcherstrator] New conversation turn\n"
        f"[Orcherstrator] User says: {user_input}\n"
        f"{'='*60}"
    )
    
    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful assistant with access to tools. "
                "When a user asks a question that can be answered using "
                "an available tool, ALWAYS use the tool rather than "
                "guessing or using your training data. "
                "Provide clear, concise answers based on tool results."
            )
        },
        {
            "role": "user",
            "content": user_input,
        }
    ]
    
    logger.info(f"[Orcherstrator] Sending to LLM (first call)")
    choice = call_llm(messages, openai_tools)
    tool_calls = extract_tool_calls(choice)
    
    if tool_calls is None:
        final_text = choice.message.content
        logger.info(f"[Orcherstrator] LLM answered directly (no tools needed)")
        return final_text
    
    logger.info(f"[Orcherstrator] LLM requested {len(tool_calls)} tool calls(s)")
    messages.append(choice.message)
    
    for tool_call in tool_calls:
        logger.info(f"[Orcherstrator] Executing tool: {tool_call['name']}({tool_call['arguments']})")

        try:
            result_str = await call_mcp_tool(session, tool_call['name'], tool_call['arguments'])
        except Exception as e:
            logger.error(f"[Orcherstrator] Tool execution failed: {e}")
            result_str = json.dumps({"error": str(e)})
            
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call["id"],
            "content": result_str
        })
        
    logger.info(f"[Orcherstrator] Sending tool results back to LLM")
    final_choice = call_llm(messages, openai_tools)
    final_text = final_choice.message.content
    
    logger.info(f"[Orcherstrator] Final answer: {final_text}")
    return final_text

async def main():
    """Start the MCP server, discover tools, and run an interactive chat loop."""
    
    async with stdio_client(SERVER_PARAMS) as (read, write):
        async with ClientSession(read, write) as session:
            
            await session.initialize()
            logger.info("[Orchestrator] MCP session initialized")
            
            tools_result = await session.list_tools()
            openai_tools = mcp_tools_to_openai_format(tools_result.tools)
            logger.info(
                f"[Orchestrator] Discovered {len(openai_tools)} tool(s): "
                f"{[tool['function']['name'] for tool in openai_tools]}"
            )
            
            print(
                f"\n{'='*60}\n"
                "   MCP + LLM Demo"
                "   Type a question and press \"Enter\"\n"
                "   Type \"quit\" to exit.\n"
                f"{'='*60}\n"
            )
            
            while True:
                try:
                    user_input = input("You: ").strip()
                except (EOFError, KeyboardInterrupt):
                    print("\nGoodbye!")
                    break
                
                if user_input.lower() in ("quit", "exit", "q"):
                    print("\nGoodbye!")
                    break
                
                if not user_input:
                    continue
                
                try:
                    answer = await run_conversation(session, openai_tools, user_input)
                    print(f"\nAssistant: {answer}\n")
                except Exception as e:
                    print(f"\nError: {e}\n")
                    logger.error(f"[Orchestrator] Error: {e}")
                    
if __name__ == "__main__":
    asyncio.run(main())
                    