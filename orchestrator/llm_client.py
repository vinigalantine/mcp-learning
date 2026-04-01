import os
import json
import logging
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()
logger = logging.getLogger(__name__)

client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
)

DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")

def mcp_tools_to_openai_format(mcp_tools: list) -> list[dict]:
    """
    Convert MCP tool schemas to what OpenAI is expecting
    
    Args:
        mcp_tools (list): List of MCP tool objects with name, description, and inputSchema.
    
    Returns:
        list[dict]: List of tools formatted for OpenAI API consumption.
    """
    
    openai_tools = []
    
    for tool in mcp_tools:
        openai_tools.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.inputSchema
            }
        })
    
    return openai_tools

def call_llm(messages: list[dict], tools: list[dict]) -> object:
    """
    Sends a list of messages to Azure OpenAI API and get a response.
    
    Args:
        messages (list[dict]): Conversation history.
        tools (list[dict]): Tool definition in OpenAI format
    Returns:
        object: The first choice object from the API response.
    """
    
    logger.info(f"[LLM] Sending {len(messages)} messages(s) to Az OpenAI")
    
    response = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )
    
    choice = response.choices[0]
    logger.info(f"[LLM] Finish reason: {choice.finish_reason}")
    
    return choice

def extract_tool_calls(choice) -> list[dict] | None:
    """
    Extract tool calls from an LLM response choice, if any.
    
    Args:
        choice: The LLM response choice object from OpenAI API.
    Returns:
        list[dict] | None: Parsed tool calls with 'id', 'name', and 'arguments', or None if no tools were requested.
    """
    
    if choice.finish_reason != "tool_calls":
        return None
    
    tool_calls = []
    for tool_call in choice.message.tool_calls:
        parsed = {
            "id": tool_call.id,
            "name": tool_call.function.name,
            "arguments": json.loads(tool_call.function.arguments)
        }
        tool_calls.append(parsed)
        logger.info(f"[LLM] Tool call requested: {tool_call.function.name}({tool_call.function.arguments})")
        
    return tool_calls