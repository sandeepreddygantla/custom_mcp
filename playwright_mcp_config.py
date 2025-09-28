import asyncio
import json
import logging
from typing import Dict, Any, Optional
from mcp_client import MCPClient

logger = logging.getLogger(__name__)

class PlaywrightMCPController:
    """
    Controller class for managing Playwright MCP operations
    """
    
    def __init__(self):
        self.playwright_config = {
            "mcpServers": {
                "playwright": {
                    "command": "npx",
                    "args": [
                        "@playwright/mcp@latest",
                        "--isolated",
                        "--timeout-navigation", "30000",
                        "--timeout-action", "10000"
                        # Removed --headless for visual interface
                        # Removed --browser argument to use default
                    ],
                    "env": {
                        "NODE_ENV": "production"
                        # Removed PLAYWRIGHT_BROWSERS_PATH to use default location
                    }
                }
            }
        }
        self.client = None
    
    async def initialize(self):
        """Initialize the Playwright MCP client."""
        self.client = MCPClient(self.playwright_config)
        await self.client.connect()
        logger.info("Playwright MCP client initialized")
    
    async def navigate_to_page(self, url: str) -> Dict[str, Any]:
        """Navigate to a webpage."""
        if not self.client:
            await self.initialize()
        
        try:
            result = await self.client.call_tool("browser_navigate", {"url": url})
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def take_screenshot(self, filename: Optional[str] = None) -> Dict[str, Any]:
        """Take a screenshot of the current page."""
        if not self.client:
            await self.initialize()
        
        try:
            params = {}
            if filename:
                params["filename"] = filename
            
            result = await self.client.call_tool("browser_take_screenshot", params)
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def click_element(self, selector: str) -> Dict[str, Any]:
        """Click an element on the page."""
        if not self.client:
            await self.initialize()
        
        try:
            result = await self.client.call_tool("browser_click", {"selector": selector})
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def fill_form_field(self, selector: str, text: str) -> Dict[str, Any]:
        """Fill a form field with text."""
        if not self.client:
            await self.initialize()
        
        try:
            result = await self.client.call_tool("browser_fill_form", {
                "selector": selector,
                "text": text
            })
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def get_page_content(self) -> Dict[str, Any]:
        """Get the text content of the current page."""
        if not self.client:
            await self.initialize()
        
        try:
            result = await self.client.call_tool("browser_snapshot", {})
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def wait_for_element(self, selector: str, timeout: int = 5000) -> Dict[str, Any]:
        """Wait for an element to appear on the page."""
        if not self.client:
            await self.initialize()
        
        try:
            result = await self.client.call_tool("browser_wait_for", {
                "selector": selector,
                "timeout": timeout
            })
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def execute_javascript(self, script: str) -> Dict[str, Any]:
        """Execute JavaScript on the current page."""
        if not self.client:
            await self.initialize()
        
        try:
            result = await self.client.call_tool("browser_evaluate", {"script": script})
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def save_pdf(self, filename: Optional[str] = None) -> Dict[str, Any]:
        """Save the current page as PDF."""
        if not self.client:
            await self.initialize()
        
        try:
            params = {}
            if filename:
                params["filename"] = filename
            
            result = await self.client.call_tool("browser_take_screenshot", {"format": "pdf", **params})
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def close(self):
        """Close the Playwright MCP client."""
        if self.client:
            await self.client.disconnect()
            logger.info("Playwright MCP client closed")

# Enhanced MCP configuration with Playwright integration - Visual Browser Mode
ENHANCED_MCP_CONFIG = {
    "mcpServers": {
        "playwright": {
            "command": "npx",
            "args": [
                "@playwright/mcp@latest",
                "--isolated",
                "--timeout-navigation", "30000",
                "--timeout-action", "10000",
                "--grant-permissions", "clipboard-read,clipboard-write",
                "--ignore-https-errors"
                # Removed --headless for visual browser interface
            ],
            "env": {
                "NODE_ENV": "production"
            }
        },
        "custom_llm": {
            "command": "python",
            "args": ["custom_mcp_server.py"],
            "env": {
                "LOG_LEVEL": "INFO",
                "PYTHONPATH": "."
            }
        }
    }
}

async def test_playwright_integration():
    """Test the Playwright MCP integration."""
    controller = PlaywrightMCPController()
    
    try:
        await controller.initialize()
        
        # Test navigation
        print("Testing navigation...")
        nav_result = await controller.navigate_to_page("https://httpbin.org/html")
        print(f"Navigation result: {nav_result}")
        
        # Test screenshot
        print("Testing screenshot...")
        screenshot_result = await controller.take_screenshot("test_page.png")
        print(f"Screenshot result: {screenshot_result}")
        
        # Test page content extraction
        print("Testing content extraction...")
        content_result = await controller.get_page_content()
        print(f"Content result: {content_result}")
        
    except Exception as e:
        print(f"Test failed: {e}")
    finally:
        await controller.close()

if __name__ == "__main__":
    asyncio.run(test_playwright_integration())