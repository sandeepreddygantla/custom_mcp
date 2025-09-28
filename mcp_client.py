import os
import json
import asyncio
import logging
import re
import time
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv
from fastmcp import Client
from fastmcp.client.transports import StdioTransport, StreamableHttpTransport
import httpx
from langchain.schema import HumanMessage, SystemMessage

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import your existing LLM configuration
from llm_config import get_llm, get_access_token, llm, access_token

class MCPClient:
    """
    Custom MCP Client that integrates with your LLM configuration
    and provides a unified interface for multiple MCP servers.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the MCP Client with configuration.
        
        Args:
            config: MCP configuration dictionary containing server definitions
        """
        self.config = config
        self.client = None
        self.llm = llm  # Use your global LLM instance
        self.access_token = access_token
        
    async def initialize(self):
        """Initialize the MCP client with the provided configuration."""
        try:
            self.client = Client(self.config)
            logger.info("MCP Client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize MCP client: {e}")
            raise
    
    async def connect(self):
        """Connect to all configured MCP servers."""
        if not self.client:
            await self.initialize()
        
        try:
            await self.client.__aenter__()
            logger.info("Connected to MCP servers")
        except Exception as e:
            logger.error(f"Failed to connect to MCP servers: {e}")
            raise
    
    async def disconnect(self):
        """Disconnect from MCP servers."""
        if self.client:
            try:
                await self.client.__aexit__(None, None, None)
                logger.info("Disconnected from MCP servers")
            except Exception as e:
                logger.error(f"Error disconnecting from MCP servers: {e}")
    
    async def list_tools(self) -> List[str]:
        """List all available tools from connected servers."""
        if not self.client:
            raise RuntimeError("Client not initialized. Call connect() first.")
        
        try:
            tools = await self.client.list_tools()
            return [tool.name for tool in tools]
        except Exception as e:
            logger.error(f"Failed to list tools: {e}")
            return []
    
    async def call_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Any:
        """
        Call a tool on the MCP server.
        
        Args:
            tool_name: Name of the tool to call
            parameters: Parameters to pass to the tool
            
        Returns:
            Tool execution result
        """
        if not self.client:
            raise RuntimeError("Client not initialized. Call connect() first.")
        
        try:
            result = await self.client.call_tool(tool_name, parameters)
            logger.info(f"Tool '{tool_name}' executed successfully")
            return result
        except Exception as e:
            logger.error(f"Failed to call tool '{tool_name}': {e}")
            raise
    
    async def read_resource(self, uri: str) -> Any:
        """
        Read a resource from the MCP server.
        
        Args:
            uri: URI of the resource to read
            
        Returns:
            Resource content
        """
        if not self.client:
            raise RuntimeError("Client not initialized. Call connect() first.")
        
        try:
            result = await self.client.read_resource(uri)
            logger.info(f"Resource '{uri}' read successfully")
            return result
        except Exception as e:
            logger.error(f"Failed to read resource '{uri}': {e}")
            raise
    
    async def get_prompt(self, name: str, arguments: Dict[str, Any] = None) -> Any:
        """
        Get a prompt from the MCP server.
        
        Args:
            name: Name of the prompt
            arguments: Arguments for the prompt
            
        Returns:
            Prompt result
        """
        if not self.client:
            raise RuntimeError("Client not initialized. Call connect() first.")
        
        try:
            result = await self.client.get_prompt(name, arguments or {})
            logger.info(f"Prompt '{name}' retrieved successfully")
            return result
        except Exception as e:
            logger.error(f"Failed to get prompt '{name}': {e}")
            raise
    
    async def process_with_llm(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Process a prompt with the configured LLM.
        
        Args:
            prompt: The prompt to process
            context: Optional context information
            
        Returns:
            LLM response
        """
        try:
            # Use your existing LLM configuration
            response = await self.llm.ainvoke(prompt)
            return response.content
        except Exception as e:
            logger.error(f"Failed to process prompt with LLM: {e}")
            raise
    
    def correct_url(self, url: str) -> str:
        """
        Correct common URL typos and ensure proper format.

        Args:
            url: Original URL that may contain typos

        Returns:
            Corrected URL
        """
        # Common typo corrections
        typo_corrections = {
            'goole.com': 'google.com',
            'googel.com': 'google.com',
            'gogle.com': 'google.com',
            'youtub.com': 'youtube.com',
            'youutube.com': 'youtube.com',
            'facebok.com': 'facebook.com',
            'twiter.com': 'twitter.com',
            'amazn.com': 'amazon.com',
            'wikipdia.com': 'wikipedia.com'
        }

        # Apply corrections
        for typo, correction in typo_corrections.items():
            if typo in url.lower():
                url = url.lower().replace(typo, correction)
                logger.info(f"URL corrected: {typo} → {correction}")
                break

        # Ensure protocol
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        return url

    async def analyze_user_intent(self, user_input: str, available_tools: List[str], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Analyze user intent and create an execution plan using available tools.

        Args:
            user_input: User's natural language input
            available_tools: List of available tool names
            context: Optional context from previous operations

        Returns:
            Intent analysis and execution plan
        """
        context_info = ""
        if context and context.get('current_page'):
            context_info = f"\nCurrent context: User is on {context['current_page']}"

        tools_description = "\n".join([f"- {tool}" for tool in available_tools])

        # Get detailed tool information
        browser_tools_info = """
BROWSER TOOLS (Visual browser mode - uses ref-based element targeting):
- browser_navigate: Navigate to URL. Params: {"url": "https://example.com"}
- browser_snapshot: Get page text content and element refs. Params: {} (no parameters needed)
- browser_take_screenshot: Take screenshot. Params: {"filename": "optional.png"} or {}
- browser_click: Click element. Params: {"element": "element_type", "ref": "element_ref"}
- browser_type: Type text. Params: {"text": "search terms", "element": "element_type", "ref": "element_ref"}
- browser_press_key: Press keyboard key. Params: {"key": "Enter"} (no element/ref needed)
- browser_wait_for: Wait for element. Params: {"selector": "css-selector", "timeout": 5000}
- browser_evaluate: Run JavaScript. Params: {"script": "document.title"}

IMPORTANT REF-BASED TARGETING:
- All click/type operations need both "element" and "ref" parameters
- Use browser_snapshot first to get current page refs
- Google search box is usually: {"element": "combobox", "ref": "e42"}
- Google search button is usually: {"element": "button", "ref": "e66"}

CORRECT SEARCH STRATEGY:
1. Navigate to google.com
2. Get page snapshot to find current element refs
3. Click search box: browser_click with {"element": "combobox", "ref": "e42"}
4. Type search terms: browser_type with {"text": "search terms", "element": "combobox", "ref": "e42"}
5. Press Enter: browser_press_key with {"key": "Enter"}
"""

        prompt = f"""You are an intelligent MCP agent controlling a VISUAL browser (browser window will be visible to user).

{browser_tools_info}

USER REQUEST: {user_input}{context_info}

Create a step-by-step execution plan. For search tasks:
1. Navigate to google.com
2. Get page snapshot to find element refs
3. Click the search box using ref
4. Type the search query using ref
5. Press Enter to search

Respond with JSON:
{{
    "intent": "brief description of what user wants",
    "url_target": "target URL if navigation is needed (corrected for typos)",
    "search_query": "search terms if search is needed",
    "execution_plan": [
        {{
            "step": 1,
            "tool": "browser_navigate",
            "parameters": {{"url": "https://google.com"}},
            "purpose": "Navigate to Google homepage",
            "expected_result": "Google homepage loads"
        }},
        {{
            "step": 2,
            "tool": "browser_snapshot",
            "parameters": {{}},
            "purpose": "Get current page refs for elements",
            "expected_result": "Page snapshot with element refs"
        }},
        {{
            "step": 3,
            "tool": "browser_click",
            "parameters": {{"element": "combobox", "ref": "e42"}},
            "purpose": "Focus on search box",
            "expected_result": "Search box is focused"
        }},
        {{
            "step": 4,
            "tool": "browser_type",
            "parameters": {{"text": "search terms here", "element": "combobox", "ref": "e42"}},
            "purpose": "Enter search query",
            "expected_result": "Search terms entered"
        }},
        {{
            "step": 5,
            "tool": "browser_press_key",
            "parameters": {{"key": "Enter"}},
            "purpose": "Submit search",
            "expected_result": "Search results displayed"
        }}
    ],
    "success_criteria": "Search results are displayed"
}}

CRITICAL RULES:
- ALWAYS use ref-based element targeting: {{"element": "type", "ref": "eXX"}}
- Get page snapshot first to find current element refs
- Google search box: {{"element": "combobox", "ref": "e42"}} (typical ref)
- Use browser_press_key with "Enter" to submit (no ref needed)
- Correct typos: goole.com → google.com, youtub.com → youtube.com"""

        try:
            response = await self.process_with_llm(prompt)

            # Try to extract JSON from the response
            content = response.strip()
            if '```json' in content:
                start = content.find('```json') + 7
                end = content.find('```', start)
                if end != -1:
                    content = content[start:end].strip()
            elif '```' in content:
                start = content.find('```') + 3
                end = content.find('```', start)
                if end != -1:
                    content = content[start:end].strip()

            try:
                plan = json.loads(content)

                # Correct URL if present
                if plan.get('url_target'):
                    plan['url_target'] = self.correct_url(plan['url_target'])

                # Ensure all tools in plan are available
                for step in plan.get('execution_plan', []):
                    if step.get('tool') not in available_tools:
                        logger.warning(f"Tool '{step.get('tool')}' not available")

                return plan

            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM response as JSON: {e}")
                return {
                    "error": "Failed to parse execution plan",
                    "raw_response": content[:500]
                }

        except Exception as e:
            logger.error(f"Intent analysis failed: {e}")
            return {"error": str(e)}

    async def execute_dynamic_task(self, user_input: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute a task dynamically based on user input and available tools.

        Args:
            user_input: User's natural language request
            context: Optional context from previous operations

        Returns:
            Task execution results
        """
        start_time = time.time()

        try:
            # Get available tools
            tools = await self.list_tools()
            if not tools:
                return {"error": "No tools available"}

            logger.info(f"Analyzing user intent: {user_input}")

            # Analyze user intent
            plan = await self.analyze_user_intent(user_input, tools, context)

            if "error" in plan:
                return {"error": f"Intent analysis failed: {plan['error']}"}

            logger.info(f"Execution plan: {plan.get('intent', 'Unknown intent')}")

            # Execute the plan
            results = {
                "user_input": user_input,
                "intent": plan.get("intent", "unknown"),
                "url_target": plan.get("url_target"),
                "execution_plan": plan.get("execution_plan", []),
                "step_results": [],
                "context_updates": {},
                "success": False,
                "execution_time": 0
            }

            # Execute each step
            for step in plan.get("execution_plan", []):
                step_num = step.get("step", 0)
                tool_name = step.get("tool", "")
                parameters = step.get("parameters", {})
                purpose = step.get("purpose", "")

                logger.info(f"Step {step_num}: {purpose}")

                try:
                    # Execute tool with retry logic
                    tool_result = await self._execute_tool_with_retry(tool_name, parameters)

                    step_result = {
                        "step": step_num,
                        "tool": tool_name,
                        "purpose": purpose,
                        "success": True,
                        "result_summary": self._summarize_result(tool_result)
                    }

                    # Update context based on tool results
                    if tool_name == "browser_navigate" and tool_result:
                        results["context_updates"]["current_page"] = parameters.get("url", "")
                    elif tool_name == "browser_snapshot" and tool_result:
                        results["context_updates"]["page_content"] = str(tool_result)[:1000]

                    results["step_results"].append(step_result)

                    # Add delay between steps
                    await asyncio.sleep(1.0)

                except Exception as e:
                    logger.error(f"Step {step_num} failed: {e}")

                    step_result = {
                        "step": step_num,
                        "tool": tool_name,
                        "purpose": purpose,
                        "success": False,
                        "error": str(e)
                    }

                    results["step_results"].append(step_result)

                    # Continue with remaining steps instead of failing completely
                    continue

            # Determine overall success
            successful_steps = len([r for r in results["step_results"] if r.get("success")])
            total_steps = len(results["step_results"])
            results["success"] = successful_steps > 0  # At least one step succeeded
            results["execution_time"] = f"{time.time() - start_time:.2f}s"

            logger.info(f"Task completed: {successful_steps}/{total_steps} steps successful")

            return results

        except Exception as e:
            logger.error(f"Dynamic task execution failed: {e}")
            return {
                "error": str(e),
                "user_input": user_input,
                "execution_time": f"{time.time() - start_time:.2f}s"
            }

    async def _execute_tool_with_retry(self, tool_name: str, parameters: Dict[str, Any], max_retries: int = 2) -> Any:
        """
        Execute a tool with retry logic and smart fallbacks for browser interactions.

        Args:
            tool_name: Name of the tool to execute
            parameters: Tool parameters
            max_retries: Maximum number of retry attempts

        Returns:
            Tool execution result
        """
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                # Validate parameters before calling tool
                if tool_name == "browser_type":
                    if not parameters.get("text"):
                        raise ValueError("browser_type requires 'text' parameter")
                    if not parameters.get("element") or not parameters.get("ref"):
                        raise ValueError("browser_type requires both 'element' and 'ref' parameters")
                elif tool_name == "browser_click":
                    if not parameters.get("element") or not parameters.get("ref"):
                        raise ValueError("browser_click requires both 'element' and 'ref' parameters")

                result = await self.call_tool(tool_name, parameters)
                if attempt > 0:
                    logger.info(f"Tool '{tool_name}' succeeded on attempt {attempt + 1}")
                return result

            except Exception as e:
                last_error = e
                error_str = str(e)

                # Smart fallbacks for common browser interaction issues
                if attempt < max_retries:
                    wait_time = (attempt + 1) * 2  # Exponential backoff

                    # Try alternative selectors for Google search
                    if tool_name == "browser_click" and "selector" in parameters:
                        original_selector = parameters["selector"]
                        if "textarea[name='q']" in original_selector:
                            parameters["selector"] = "input[name='q']"
                            logger.info(f"Retrying with alternative selector: {parameters['selector']}")
                        elif "input[name='q']" in original_selector:
                            parameters["selector"] = "[aria-label*='Search']"
                            logger.info(f"Retrying with alternative selector: {parameters['selector']}")
                        elif "[aria-label*='Search']" in original_selector:
                            parameters["selector"] = "#APjFqb"  # Google's search box ID
                            logger.info(f"Retrying with alternative selector: {parameters['selector']}")

                    logger.warning(f"Tool '{tool_name}' failed (attempt {attempt + 1}), retrying in {wait_time}s: {e}")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"Tool '{tool_name}' failed after {max_retries + 1} attempts: {e}")

        raise last_error

    def _summarize_result(self, result: Any) -> str:
        """
        Create a brief summary of tool execution result.

        Args:
            result: Tool execution result

        Returns:
            Brief summary string
        """
        if result is None:
            return "No result"

        result_str = str(result)
        if len(result_str) > 150:
            return f"{result_str[:150]}... ({len(result_str)} chars total)"
        return result_str

    async def execute_task_with_tools(self, task_description: str) -> Dict[str, Any]:
        """
        Legacy method - redirects to the new dynamic task execution.

        Args:
            task_description: Description of the task to execute

        Returns:
            Task execution results
        """
        return await self.execute_dynamic_task(task_description)


class MCPHostServer:
    """
    Custom MCP Host Server that provides a unified interface for multiple MCP servers
    and integrates with your LLM configuration.
    """
    
    def __init__(self, port: int = 8932):
        self.port = port
        self.clients: Dict[str, MCPClient] = {}
        self.app = None
        
    def add_client(self, name: str, config: Dict[str, Any]):
        """Add an MCP client configuration."""
        self.clients[name] = MCPClient(config)
        logger.info(f"Added MCP client '{name}'")
    
    async def start_clients(self):
        """Start all configured MCP clients."""
        for name, client in self.clients.items():
            try:
                await client.connect()
                logger.info(f"Started MCP client '{name}'")
            except Exception as e:
                logger.error(f"Failed to start MCP client '{name}': {e}")
    
    async def stop_clients(self):
        """Stop all MCP clients."""
        for name, client in self.clients.items():
            try:
                await client.disconnect()
                logger.info(f"Stopped MCP client '{name}'")
            except Exception as e:
                logger.error(f"Error stopping MCP client '{name}': {e}")
    
    async def execute_command(self, client_name: str, command: str, parameters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute a command on a specific MCP client - Enhanced with dynamic execution.

        Args:
            client_name: Name of the MCP client
            command: Command to execute (tool name, resource URI, etc.)
            parameters: Command parameters

        Returns:
            Command execution result
        """
        if client_name not in self.clients:
            return {"error": f"Client '{client_name}' not found"}

        client = self.clients[client_name]

        try:
            # Determine command type and execute accordingly
            if command.startswith("tool:"):
                tool_name = command[5:]  # Remove "tool:" prefix
                result = await client.call_tool(tool_name, parameters or {})
            elif command.startswith("resource:"):
                uri = command[9:]  # Remove "resource:" prefix
                result = await client.read_resource(uri)
            elif command.startswith("prompt:"):
                prompt_name = command[7:]  # Remove "prompt:" prefix
                result = await client.get_prompt(prompt_name, parameters or {})
            elif command.startswith("task:"):
                task_description = command[5:]  # Remove "task:" prefix
                # Use the enhanced dynamic execution if available
                if hasattr(client, 'execute_dynamic_task'):
                    result = await client.execute_dynamic_task(task_description)
                else:
                    result = await client.execute_task_with_tools(task_description)
            else:
                # Default to tool execution
                result = await client.call_tool(command, parameters or {})

            return {"success": True, "result": result}

        except Exception as e:
            logger.error(f"Command execution failed for {client_name}:{command}: {e}")
            return {"success": False, "error": str(e)}


# Default configuration for common MCP servers
DEFAULT_MCP_CONFIG = {
    "mcpServers": {
        "playwright": {
            "command": "npx",
            "args": ["@playwright/mcp@latest", "--headless"],
            "env": {"NODE_ENV": "production"}
        }
    }
}

async def create_mcp_setup():
    """Create and configure the complete MCP setup."""
    
    # Create the host server
    host = MCPHostServer()
    
    # Add Playwright MCP client
    playwright_config = {
        "mcpServers": {
            "playwright": {
                "command": "npx",
                "args": ["@playwright/mcp@latest", "--headless", "--isolated"],
                "env": {"NODE_ENV": "production"}
            }
        }
    }
    
    host.add_client("playwright", playwright_config)
    
    # Add custom MCP client (can be extended for other servers)
    custom_config = {
        "mcpServers": {
            "custom": {
                "command": "python",
                "args": ["custom_mcp_server.py"],
                "env": {"LOG_LEVEL": "INFO"}
            }
        }
    }
    
    host.add_client("custom", custom_config)
    
    return host

if __name__ == "__main__":
    async def main():
        # Create the MCP setup
        host = await create_mcp_setup()
        
        try:
            # Start all clients
            await host.start_clients()
            
            # Example usage
            print("MCP Host Server started successfully!")
            print("Available clients:", list(host.clients.keys()))
            
            # Example: List tools from Playwright client
            playwright_client = host.clients.get("playwright")
            if playwright_client:
                tools = await playwright_client.list_tools()
                print(f"Playwright tools: {tools}")
            
            # Keep the server running
            print("Server running... Press Ctrl+C to stop")
            await asyncio.Event().wait()
            
        except KeyboardInterrupt:
            print("\nShutting down...")
        finally:
            await host.stop_clients()
    
    asyncio.run(main())