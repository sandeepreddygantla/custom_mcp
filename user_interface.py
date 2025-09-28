import asyncio
import json
import logging
import sys
from typing import Dict, Any, List, Optional
from datetime import datetime
import argparse
from mcp_client import MCPHostServer
from playwright_mcp_config import PlaywrightMCPController, ENHANCED_MCP_CONFIG
from llm_config import llm

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MCPUserInterface:
    """
    Interactive user interface for the MCP Host Server
    """
    
    def __init__(self):
        self.host_server = MCPHostServer()
        self.playwright_controller = PlaywrightMCPController()
        self.session_history: List[Dict[str, Any]] = []
        self.running = False
        
    async def initialize(self):
        """Initialize the MCP system."""
        print("Initializing MCP Host Server...")
        
        # Configure clients using the enhanced config
        for client_name, client_config in ENHANCED_MCP_CONFIG["mcpServers"].items():
            config_wrapper = {"mcpServers": {client_name: client_config}}
            self.host_server.add_client(client_name, config_wrapper)
        
        # Start all clients
        await self.host_server.start_clients()
        
        # Initialize Playwright controller
        try:
            await self.playwright_controller.initialize()
            print("+ Playwright MCP initialized successfully")
        except Exception as e:
            print(f"! Playwright MCP initialization failed: {e}")
        
        print("+ MCP Host Server initialized successfully")
        print(f"Available clients: {list(self.host_server.clients.keys())}")
    
    async def shutdown(self):
        """Shutdown the MCP system."""
        print("\nShutting down MCP Host Server...")
        await self.host_server.stop_clients()
        await self.playwright_controller.close()
        print("+ Shutdown complete")
    
    def print_help(self):
        """Print available commands."""
        help_text = """
🤖 MCP Host Server - Enhanced Dynamic Interface

General Commands:
  help, h          - Show this help message
  status           - Show system status
  history          - Show command history
  clear            - Clear screen
  quit, exit, q    - Exit the application
  list-tools [client] - List available tools

🌟 Natural Language Commands (Recommended):
  Just describe what you want to do! Examples:

  Navigation & Web:
    "open google.com"           - Navigate to Google (auto-corrects typos)
    "go to youtube and search"  - Navigate then interact
    "visit amazon.com"          - Smart URL handling
    "take a screenshot"         - Capture current page
    "get the page content"      - Extract page text

  Complex Tasks:
    "go to google and search for python" - Multi-step operation
    "navigate to github.com and find repositories" - Chained actions
    "open news website and summarize articles" - Browse + process

🔧 Advanced Commands:
  call-tool <client> <tool> [params] - Direct tool execution

✨ Key Features:
  • Automatic typo correction (goole.com → google.com)
  • Intelligent multi-step execution
  • Context preservation between commands
  • Error recovery and retry logic
  • Natural language understanding

💡 Pro Tips:
  • Use natural language - the system will figure out the best approach
  • URLs are auto-corrected and https:// is added automatically
  • Complex requests are broken down into steps automatically
  • The system learns from context and previous commands
        """
        print(help_text)
    
    async def show_status(self):
        """Show system status."""
        print("\nMCP Host Server Status:")
        print(f"  Running: {self.running}")
        print(f"  Active Clients: {len(self.host_server.clients)}")
        
        for client_name, client in self.host_server.clients.items():
            try:
                tools = await client.list_tools()
                print(f"  + {client_name}: {len(tools)} tools available")
            except Exception as e:
                print(f"  - {client_name}: Error - {str(e)[:50]}...")
        
        print(f"  Command History: {len(self.session_history)} commands")
        print(f"  Session Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    async def list_tools(self, client_name: Optional[str] = None):
        """List available tools."""
        if client_name and client_name in self.host_server.clients:
            try:
                client = self.host_server.clients[client_name]
                tools = await client.list_tools()
                print(f"\n🔧 Tools for {client_name}:")
                for tool in tools:
                    print(f"  • {tool}")
            except Exception as e:
                print(f"❌ Error listing tools for {client_name}: {e}")
        else:
            print("\n🔧 Available Tools by Client:")
            for client_name, client in self.host_server.clients.items():
                try:
                    tools = await client.list_tools()
                    print(f"\n📱 {client_name}:")
                    for tool in tools:
                        print(f"  • {tool}")
                except Exception as e:
                    print(f"  ❌ Error: {str(e)[:50]}...")
    
    async def analyze_and_execute(self, user_input: str) -> Dict[str, Any]:
        """Analyze user input and execute dynamically using available tools."""
        try:
            # Get all available tools from all clients
            all_tools = []
            for client_name, client in self.host_server.clients.items():
                try:
                    client_tools = await client.list_tools()
                    # Prefix tools with client name for clarity
                    prefixed_tools = [f"{client_name}:{tool}" for tool in client_tools]
                    all_tools.extend(prefixed_tools)
                except Exception as e:
                    logger.warning(f"Could not get tools from {client_name}: {e}")

            if not all_tools:
                return {"error": "No tools available for execution"}

            # Use a client that has the dynamic execution capability
            primary_client = None
            for client_name, client in self.host_server.clients.items():
                if hasattr(client, 'execute_dynamic_task'):
                    primary_client = client
                    break

            if primary_client:
                # Use the enhanced dynamic execution
                context = getattr(self, '_execution_context', {})
                result = await primary_client.execute_dynamic_task(user_input, context)

                # Update stored context
                if "context_updates" in result:
                    if not hasattr(self, '_execution_context'):
                        self._execution_context = {}
                    self._execution_context.update(result["context_updates"])

                return result
            else:
                # Fallback to simple command parsing
                return await self._legacy_execute_command(user_input)

        except Exception as e:
            logger.error(f"Dynamic execution failed: {e}")
            return {"error": str(e)}

    async def _legacy_execute_command(self, user_input: str) -> Dict[str, Any]:
        """Legacy command execution for backward compatibility."""
        parts = user_input.strip().split()
        if not parts:
            return {"error": "No command provided"}

        command = parts[0].lower()
        args = parts[1:] if len(parts) > 1 else []

        try:
            result = None

            # Basic navigation commands
            if command in ["navigate", "open", "visit", "goto"] and args:
                url = args[0]
                # Correct URL and add protocol
                if not url.startswith(("http://", "https://")):
                    url = "https://" + url
                # Basic typo correction
                if "goole.com" in url:
                    url = url.replace("goole.com", "google.com")
                    print(f"📝 URL corrected: goole.com → google.com")

                result = await self.playwright_controller.navigate_to_page(url)

            # Tool command format: call-tool <client> <tool> [params]
            elif command == "call-tool" and len(args) >= 2:
                client_name = args[0]
                tool_name = args[1]
                params = {}
                if len(args) > 2:
                    try:
                        params = json.loads(" ".join(args[2:]))
                    except json.JSONDecodeError:
                        params = {"input": " ".join(args[2:])}

                result = await self.host_server.execute_command(client_name, f"tool:{tool_name}", params)

            # If no specific handler, try to execute as a dynamic task
            else:
                # Try dynamic execution
                if hasattr(self, 'host_server') and self.host_server.clients:
                    for client_name, client in self.host_server.clients.items():
                        if hasattr(client, 'execute_dynamic_task'):
                            result = await client.execute_dynamic_task(user_input)
                            break

                if not result:
                    result = {"error": f"Unknown command: {command}"}

            return result or {"info": "Command executed but no result returned"}

        except Exception as e:
            return {"error": str(e)}

    async def execute_command(self, command: str, args: List[str]) -> Dict[str, Any]:
        """Execute a command with arguments - enhanced with dynamic processing."""
        # Reconstruct full user input
        user_input = command
        if args:
            user_input += " " + " ".join(args)

        # Use the new dynamic analysis and execution
        return await self.analyze_and_execute(user_input)
    
    def add_to_history(self, command: str, result: Dict[str, Any]):
        """Add command and result to history."""
        self.session_history.append({
            "timestamp": datetime.now().isoformat(),
            "command": command,
            "result": result
        })
    
    def show_history(self):
        """Show command history."""
        if not self.session_history:
            print("No command history available")
            return
        
        print("\nCommand History:")
        for i, entry in enumerate(self.session_history[-10:], 1):  # Show last 10 commands
            timestamp = entry["timestamp"][:19]  # Remove milliseconds
            command = entry["command"]
            success = "+" if entry["result"].get("success", True) else "-"
            print(f"  {i}. [{timestamp}] {success} {command}")
    
    def format_result(self, result: Dict[str, Any]) -> str:
        """Format command result for display with enhanced formatting."""
        if not result:
            return "No result"

        # Handle errors
        if "error" in result:
            return f"❌ Error: {result['error']}"

        # Handle dynamic task results
        if "intent" in result and "step_results" in result:
            output = []
            output.append(f"🎯 Intent: {result.get('intent', 'unknown')}")

            if result.get("url_target"):
                output.append(f"🌐 Target: {result['url_target']}")

            # Show execution results
            step_results = result.get("step_results", [])
            successful_steps = len([r for r in step_results if r.get("success")])
            total_steps = len(step_results)

            if total_steps > 0:
                output.append(f"📊 Execution: {successful_steps}/{total_steps} steps successful")

                # Show step details
                for step_result in step_results:
                    step_num = step_result.get("step", 0)
                    purpose = step_result.get("purpose", "Unknown")
                    success = "✅" if step_result.get("success") else "❌"
                    output.append(f"   {success} Step {step_num}: {purpose}")

                    if not step_result.get("success") and "error" in step_result:
                        output.append(f"      Error: {step_result['error']}")

            # Show final status
            if result.get("success"):
                output.append(f"✅ Task completed successfully in {result.get('execution_time', 'unknown')}")
            else:
                output.append(f"⚠️ Task partially completed in {result.get('execution_time', 'unknown')}")

            return "\n".join(output)

        # Handle legacy format
        if "success" in result and not result["success"]:
            return f"❌ Failed: {result.get('error', 'Unknown error')}"

        if "result" in result:
            inner_result = result["result"]
            if isinstance(inner_result, dict):
                if "content" in inner_result:
                    return f"✅ Generated content:\n{inner_result['content'][:200]}..."
                elif "answer" in inner_result:
                    return f"✅ Answer: {inner_result['answer']}"
                elif "ideas" in inner_result:
                    return f"✅ Ideas:\n{inner_result['ideas'][:300]}..."
                else:
                    return f"✅ Result: {str(inner_result)[:200]}..."
            else:
                return f"✅ Result: {str(inner_result)[:200]}..."

        return f"✅ Success: {str(result)[:200]}..."
    
    async def run_interactive(self):
        """Run the interactive interface."""
        self.running = True
        
        try:
            await self.initialize()
            
            print("\nMCP Host Server Interactive Interface")
            print("Type 'help' for available commands or 'quit' to exit")
            
            while self.running:
                try:
                    # Get user input
                    user_input = input("\nmcp> ").strip()
                    
                    if not user_input:
                        continue
                    
                    # Parse command
                    parts = user_input.split()
                    command = parts[0].lower()
                    args = parts[1:] if len(parts) > 1 else []
                    
                    # Handle special commands
                    if command in ["quit", "exit", "q"]:
                        break
                    elif command in ["help", "h"]:
                        self.print_help()
                        continue
                    elif command == "status":
                        await self.show_status()
                        continue
                    elif command == "history":
                        self.show_history()
                        continue
                    elif command == "clear":
                        print("\033[2J\033[H")  # Clear screen
                        continue
                    elif command == "list-tools":
                        client_name = args[0] if args else None
                        await self.list_tools(client_name)
                        continue
                    
                    # Execute command using enhanced dynamic processing
                    result = await self.analyze_and_execute(user_input)

                    # Display result
                    formatted_result = self.format_result(result)
                    print(formatted_result)
                    
                    # Add to history
                    self.add_to_history(user_input, result)
                    
                except KeyboardInterrupt:
                    print("\n\nUse 'quit' to exit gracefully")
                except Exception as e:
                    print(f"- Error: {e}")
                    logger.exception("Error in interactive loop")
        
        finally:
            self.running = False
            await self.shutdown()

async def run_command_line(args):
    """Run a single command from command line arguments."""
    interface = MCPUserInterface()
    
    try:
        await interface.initialize()
        
        if args.command == "status":
            await interface.show_status()
        elif args.command == "list-tools":
            await interface.list_tools(args.client)
        else:
            # Execute the command
            command_args = args.args if hasattr(args, 'args') else []
            result = await interface.execute_command(args.command, command_args)
            
            formatted_result = interface.format_result(result)
            print(formatted_result)
    
    finally:
        await interface.shutdown()

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="MCP Host Server User Interface")
    parser.add_argument("--interactive", "-i", action="store_true", 
                       help="Run in interactive mode")
    parser.add_argument("--command", "-c", help="Single command to execute")
    parser.add_argument("--client", help="Specific client for operations")
    parser.add_argument("args", nargs="*", help="Command arguments")
    
    args = parser.parse_args()
    
    if args.interactive or not args.command:
        # Run interactive mode
        interface = MCPUserInterface()
        try:
            asyncio.run(interface.run_interactive())
        except KeyboardInterrupt:
            print("\nGoodbye!")
    else:
        # Run single command
        asyncio.run(run_command_line(args))

if __name__ == "__main__":
    main()