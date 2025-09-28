import os
import json
import pandas as pd
import re
import httpx
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
import logging
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

openai_api_key = os.getenv("OPENAI_API_KEY")
if not openai_api_key:
    raise ValueError("Please set OPENAI_API_KEY environment variable")

project_id = "openai-meeting-processor"  # Simple project ID for personal use
tiktoken_cache_dir = os.path.abspath("tiktoken_cache")
os.environ["TIKTOKEN_CACHE_DIR"] = tiktoken_cache_dir

# --- Dummy Auth Function (for compatibility) ---
def get_access_token():
    """
    Dummy function to maintain compatibility with existing code.
    OpenAI API uses API key authentication, not tokens.
    """
    return "dummy_token_for_compatibility"

# --- OpenAI LLM Client ---
def get_llm(access_token: str = None):
    """
    Get OpenAI LLM client. access_token parameter is kept for compatibility
    but not used since OpenAI uses API key authentication.
    """
    return ChatOpenAI(
        model="gpt-4o",  # Using GPT-4o model
        openai_api_key=openai_api_key,
        temperature=0,
        max_tokens=4000,  # Adjust as needed
        request_timeout=60
    )

# Initialize global variables (keeping same structure)
access_token = get_access_token()
llm = get_llm(access_token)