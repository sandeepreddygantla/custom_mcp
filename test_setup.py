#!/usr/bin/env python3
"""
Test script for MCP Host Server setup
"""

import asyncio
import json
import sys
import os
import traceback
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

async def test_imports():
    """Test if all required modules can be imported."""
    print("Testing imports...")
    
    try:
        import fastmcp
        print("+ fastmcp imported successfully")
    except ImportError as e:
        print(f"- fastmcp import failed: {e}")
        return False
    
    try:
        import langchain_openai
        print("+ langchain_openai imported successfully")
    except ImportError as e:
        print(f"- langchain_openai import failed: {e}")
        return False
    
    try:
        import httpx
        print("+ httpx imported successfully")
    except ImportError as e:
        print(f"- httpx import failed: {e}")
        return False
    
    try:
        from dotenv import load_dotenv
        print("+ python-dotenv imported successfully")
    except ImportError as e:
        print(f"- python-dotenv import failed: {e}")
        return False
    
    return True

async def test_llm_config():
    """Test LLM configuration."""
    print("\nTesting LLM configuration...")
    
    try:
        from llm_config import get_llm, get_access_token, llm, access_token
        print("+ LLM config imported successfully")
        
        # Check if environment variable is set
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key:
            print("+ OPENAI_API_KEY environment variable is set")
            
            # Test LLM connection (optional, requires API key)
            try:
                test_response = await llm.ainvoke("Say 'Hello' to test the connection.")
                print("+ LLM connection test successful")
                print(f"   Response: {test_response.content[:50]}...")
                return True
            except Exception as e:
                print(f"! LLM connection test failed: {e}")
                print("   This might be due to API key issues or network connectivity")
                return True  # Not critical for setup
        else:
            print("! OPENAI_API_KEY not set in environment")
            print("   Please set your OpenAI API key in .env file")
            return True  # Not critical for initial setup
            
    except Exception as e:
        print(f"- LLM config test failed: {e}")
        traceback.print_exc()
        return False

async def test_mcp_client():
    """Test MCP client initialization."""
    print("\nTesting MCP client...")
    
    try:
        from mcp_client import MCPClient, MCPHostServer
        print("+ MCP client classes imported successfully")
        
        # Test basic client configuration
        test_config = {
            "mcpServers": {
                "test": {
                    "command": "echo",
                    "args": ["test"]
                }
            }
        }
        
        client = MCPClient(test_config)
        print("+ MCP client created successfully")
        
        # Test host server
        host = MCPHostServer()
        host.add_client("test", test_config)
        print("+ MCP host server created successfully")
        
        return True
        
    except Exception as e:
        print(f"- MCP client test failed: {e}")
        traceback.print_exc()
        return False

async def test_custom_mcp_server():
    """Test custom MCP server."""
    print("\nTesting custom MCP server...")
    
    try:
        from custom_mcp_server import mcp
        print("+ Custom MCP server imported successfully")
        
        # Test server instance
        if hasattr(mcp, 'name'):
            print(f"+ Server name: {mcp.name}")
        
        return True
        
    except Exception as e:
        print(f"- Custom MCP server test failed: {e}")
        traceback.print_exc()
        return False

async def test_playwright_config():
    """Test Playwright MCP configuration."""
    print("\nTesting Playwright configuration...")
    
    try:
        from playwright_mcp_config import PlaywrightMCPController, ENHANCED_MCP_CONFIG
        print("+ Playwright MCP config imported successfully")
        
        # Test configuration
        if "playwright" in ENHANCED_MCP_CONFIG["mcpServers"]:
            print("+ Playwright server configuration found")
        
        # Test controller creation (don't initialize to avoid dependencies)
        controller = PlaywrightMCPController()
        print("+ Playwright controller created successfully")
        
        return True
        
    except Exception as e:
        print(f"- Playwright config test failed: {e}")
        traceback.print_exc()
        return False

async def test_user_interface():
    """Test user interface."""
    print("\nTesting user interface...")
    
    try:
        from user_interface import MCPUserInterface
        print("+ User interface imported successfully")
        
        # Test interface creation
        interface = MCPUserInterface()
        print("+ User interface created successfully")
        
        return True
        
    except Exception as e:
        print(f"- User interface test failed: {e}")
        traceback.print_exc()
        return False

async def test_file_structure():
    """Test if all required files exist."""
    print("\nTesting file structure...")
    
    required_files = [
        "llm_config.py",
        "mcp_client.py",
        "custom_mcp_server.py",
        "playwright_mcp_config.py", 
        "user_interface.py",
        "requirements.txt",
        ".env.example"
    ]
    
    missing_files = []
    for file in required_files:
        if Path(file).exists():
            print(f"+ {file}")
        else:
            print(f"- {file} missing")
            missing_files.append(file)
    
    return len(missing_files) == 0

async def test_environment():
    """Test environment setup."""
    print("\nTesting environment...")
    
    # Check if .env file exists
    env_file = Path(".env")
    if env_file.exists():
        print("+ .env file exists")
        
        # Load and check basic variables
        from dotenv import load_dotenv
        load_dotenv()
        
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key and openai_key != "your_openai_api_key_here":
            print("+ OPENAI_API_KEY is configured")
        else:
            print("! OPENAI_API_KEY needs to be set in .env file")
    else:
        print("! .env file not found, using .env.example as reference")
    
    # Check directories
    directories = ["output", "tiktoken_cache"]
    for directory in directories:
        if Path(directory).exists():
            print(f"+ {directory} directory exists")
        else:
            print(f"i {directory} directory will be created when needed")
    
    return True

async def run_integration_test():
    """Run a basic integration test."""
    print("\nRunning integration test...")
    
    try:
        # Import required modules
        from mcp_client import MCPHostServer
        from llm_config import llm
        
        # Test LLM with simple prompt
        if os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_API_KEY") != "your_openai_api_key_here":
            print("Testing LLM integration...")
            response = await llm.ainvoke("Respond with exactly: 'Integration test successful'")
            if "Integration test successful" in response.content:
                print("+ LLM integration test passed")
            else:
                print(f"! LLM integration test unclear: {response.content}")
        else:
            print("Skipping LLM integration test (API key not configured)")
        
        # Test host server creation
        print("Testing host server integration...")
        host = MCPHostServer()
        print("+ Host server integration test passed")
        
        return True
        
    except Exception as e:
        print(f"- Integration test failed: {e}")
        traceback.print_exc()
        return False

async def main():
    """Run all tests."""
    print("MCP Host Server Test Suite")
    print("=" * 50)
    
    test_results = []
    
    # Run all tests
    tests = [
        ("File Structure", test_file_structure),
        ("Imports", test_imports),
        ("Environment", test_environment),
        ("LLM Config", test_llm_config),
        ("MCP Client", test_mcp_client),
        ("Custom MCP Server", test_custom_mcp_server),
        ("Playwright Config", test_playwright_config),
        ("User Interface", test_user_interface),
        ("Integration", run_integration_test)
    ]
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            test_results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            test_results.append((test_name, False))
    
    # Summary
    print("\nTest Summary")
    print("=" * 30)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name:20} {status}")
        if result:
            passed += 1
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("\nAll tests passed! Your MCP setup is ready.")
        print("\nNext steps:")
        print("1. Set your OpenAI API key in .env file")
        print("2. Run: python user_interface.py --interactive")
    else:
        print(f"\n{total - passed} test(s) failed. Please check the errors above.")
        print("Run python setup.py to fix common issues.")
    
    return passed == total

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)