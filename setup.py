#!/usr/bin/env python3
"""
Setup script for MCP Host Server with LLM Integration
"""

import asyncio
import os
import sys
import subprocess
import json
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 10):
        print("❌ Error: Python 3.10 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version check passed: {sys.version}")
    return True

def check_node_npm():
    """Check if Node.js and npm are available."""
    try:
        node_result = subprocess.run(['node', '--version'], capture_output=True, text=True)
        npm_result = subprocess.run(['npm', '--version'], capture_output=True, text=True)
        
        if node_result.returncode == 0 and npm_result.returncode == 0:
            print(f"✅ Node.js version: {node_result.stdout.strip()}")
            print(f"✅ npm version: {npm_result.stdout.strip()}")
            return True
        else:
            print("❌ Node.js or npm not found")
            return False
    except FileNotFoundError:
        print("❌ Node.js or npm not found in PATH")
        return False

def install_python_dependencies():
    """Install Python dependencies."""
    print("📦 Installing Python dependencies...")
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], check=True)
        print("✅ Python dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install Python dependencies: {e}")
        return False

def install_playwright_mcp():
    """Install Playwright MCP server."""
    print("🎭 Installing Playwright MCP server...")
    try:
        subprocess.run(['npm', 'install', '-g', '@playwright/mcp@latest'], check=True)
        print("✅ Playwright MCP server installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install Playwright MCP server: {e}")
        return False

def install_playwright_browsers():
    """Install Playwright browsers."""
    print("🌐 Installing Playwright browsers...")
    try:
        subprocess.run(['npx', '@playwright/mcp', '--install-browsers'], check=True)
        print("✅ Playwright browsers installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install Playwright browsers: {e}")
        print("ℹ️  You can install browsers manually with: npx playwright install")
        return False

def create_env_file():
    """Create .env file from example if it doesn't exist."""
    env_file = Path('.env')
    env_example = Path('.env.example')
    
    if not env_file.exists() and env_example.exists():
        print("📝 Creating .env file from example...")
        env_file.write_text(env_example.read_text())
        print("✅ .env file created")
        print("⚠️  Please update .env file with your actual API keys and configuration")
        return True
    elif env_file.exists():
        print("✅ .env file already exists")
        return True
    else:
        print("❌ .env.example not found")
        return False

def create_directories():
    """Create necessary directories."""
    directories = ['output', 'tiktoken_cache', 'logs']
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ Created directory: {directory}")

def test_setup():
    """Test the setup by running basic checks."""
    print("\n🧪 Testing setup...")
    
    # Test imports
    try:
        import fastmcp
        import langchain_openai
        import httpx
        print("✅ All Python packages imported successfully")
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    
    # Test Playwright MCP availability
    try:
        result = subprocess.run(['npx', '@playwright/mcp', '--help'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("✅ Playwright MCP is available")
        else:
            print("❌ Playwright MCP test failed")
            return False
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        print(f"❌ Playwright MCP test error: {e}")
        return False
    
    return True

def create_claude_desktop_config():
    """Create sample Claude Desktop configuration."""
    config = {
        "mcpServers": {
            "custom-mcp-host": {
                "command": "python",
                "args": ["user_interface.py", "--interactive"]
            },
            "playwright-mcp": {
                "command": "npx",
                "args": ["@playwright/mcp@latest", "--headless"]
            }
        }
    }
    
    config_file = Path('claude_desktop_config.json')
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"✅ Sample Claude Desktop config created: {config_file}")
    print("ℹ️  You can use this as a reference for your Claude Desktop configuration")

def main():
    """Main setup function."""
    print("🚀 MCP Host Server Setup")
    print("=" * 50)
    
    # Check prerequisites
    if not check_python_version():
        return False
    
    if not check_node_npm():
        print("⚠️  Node.js and npm are required for Playwright MCP")
        print("Please install Node.js from https://nodejs.org/")
        return False
    
    # Install dependencies
    if not install_python_dependencies():
        return False
    
    if not install_playwright_mcp():
        return False
    
    # Optional browser installation
    install_playwright_browsers()  # This might fail but it's not critical
    
    # Setup environment
    create_env_file()
    create_directories()
    create_claude_desktop_config()
    
    # Test setup
    if test_setup():
        print("\n🎉 Setup completed successfully!")
        print("\nNext steps:")
        print("1. Update .env file with your OpenAI API key")
        print("2. Run: python user_interface.py --interactive")
        print("3. Or run: python user_interface.py --command status")
        return True
    else:
        print("\n❌ Setup completed with errors")
        print("Please check the error messages above and resolve any issues")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)