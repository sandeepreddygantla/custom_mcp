import asyncio
import json
import logging
from typing import Dict, Any, List, Optional
from fastmcp import FastMCP
from fastmcp.server.context import RequestContext
from llm_config import get_llm, llm

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create the FastMCP server instance
mcp = FastMCP(name="Custom MCP Server with LLM Integration")

@mcp.tool
async def process_text_with_llm(text: str, task: str = "analyze") -> Dict[str, Any]:
    """
    Process text using the configured LLM.
    
    Args:
        text: The text to process
        task: The type of processing to perform (analyze, summarize, translate, etc.)
    
    Returns:
        Dictionary containing the processed result
    """
    try:
        # Create task-specific prompts
        prompts = {
            "analyze": f"Analyze the following text and provide insights:\n\n{text}",
            "summarize": f"Provide a concise summary of the following text:\n\n{text}",
            "translate": f"Translate the following text to English if it's in another language, or provide the language if it's already in English:\n\n{text}",
            "extract_entities": f"Extract named entities (people, places, organizations, dates) from the following text:\n\n{text}",
            "sentiment": f"Analyze the sentiment of the following text (positive, negative, neutral):\n\n{text}",
            "keywords": f"Extract key words and phrases from the following text:\n\n{text}"
        }
        
        prompt = prompts.get(task, f"Process the following text according to the task '{task}':\n\n{text}")
        
        # Process with LLM
        response = await llm.ainvoke(prompt)
        
        return {
            "task": task,
            "input_text": text[:200] + "..." if len(text) > 200 else text,
            "result": response.content,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Error processing text with LLM: {e}")
        return {
            "task": task,
            "input_text": text[:200] + "..." if len(text) > 200 else text,
            "error": str(e),
            "success": False
        }

@mcp.tool
async def generate_content(topic: str, content_type: str = "article", length: str = "medium") -> Dict[str, Any]:
    """
    Generate content using the LLM.
    
    Args:
        topic: The topic to generate content about
        content_type: Type of content (article, blog_post, summary, outline, etc.)
        length: Length of content (short, medium, long)
    
    Returns:
        Dictionary containing the generated content
    """
    try:
        length_instructions = {
            "short": "Write a brief, concise piece (1-2 paragraphs)",
            "medium": "Write a moderate length piece (3-5 paragraphs)",
            "long": "Write a comprehensive, detailed piece (6+ paragraphs)"
        }
        
        content_instructions = {
            "article": "Write an informative article",
            "blog_post": "Write an engaging blog post",
            "summary": "Write a summary overview",
            "outline": "Create a structured outline",
            "report": "Write a professional report",
            "tutorial": "Write a step-by-step tutorial"
        }
        
        length_instruction = length_instructions.get(length, "Write an appropriate length piece")
        content_instruction = content_instructions.get(content_type, f"Write a {content_type}")
        
        prompt = f"{content_instruction} about '{topic}'. {length_instruction}. Make it informative and well-structured."
        
        response = await llm.ainvoke(prompt)
        
        return {
            "topic": topic,
            "content_type": content_type,
            "length": length,
            "content": response.content,
            "word_count": len(response.content.split()),
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Error generating content: {e}")
        return {
            "topic": topic,
            "content_type": content_type,
            "error": str(e),
            "success": False
        }

@mcp.tool
async def answer_question(question: str, context: Optional[str] = None) -> Dict[str, Any]:
    """
    Answer a question using the LLM, optionally with provided context.
    
    Args:
        question: The question to answer
        context: Optional context information to help answer the question
    
    Returns:
        Dictionary containing the answer
    """
    try:
        if context:
            prompt = f"Based on the following context, answer the question:\n\nContext: {context}\n\nQuestion: {question}"
        else:
            prompt = f"Answer the following question: {question}"
        
        response = await llm.ainvoke(prompt)
        
        return {
            "question": question,
            "context_provided": bool(context),
            "answer": response.content,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Error answering question: {e}")
        return {
            "question": question,
            "error": str(e),
            "success": False
        }

@mcp.tool
async def format_data(data: str, input_format: str, output_format: str) -> Dict[str, Any]:
    """
    Format data from one format to another using LLM intelligence.
    
    Args:
        data: The data to format
        input_format: Current format of the data (json, csv, xml, text, etc.)
        output_format: Desired output format
    
    Returns:
        Dictionary containing the formatted data
    """
    try:
        prompt = f"""
        Convert the following data from {input_format} format to {output_format} format.
        Maintain all the original information and structure it appropriately for the target format.
        
        Input data ({input_format}):
        {data}
        
        Please provide only the converted data in {output_format} format.
        """
        
        response = await llm.ainvoke(prompt)
        
        return {
            "input_format": input_format,
            "output_format": output_format,
            "original_data": data[:200] + "..." if len(data) > 200 else data,
            "formatted_data": response.content,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Error formatting data: {e}")
        return {
            "input_format": input_format,
            "output_format": output_format,
            "error": str(e),
            "success": False
        }

@mcp.tool
async def brainstorm_ideas(topic: str, num_ideas: int = 10, category: str = "general") -> Dict[str, Any]:
    """
    Generate brainstorming ideas for a given topic.
    
    Args:
        topic: The topic to brainstorm about
        num_ideas: Number of ideas to generate (default 10)
        category: Category of ideas (business, creative, technical, etc.)
    
    Returns:
        Dictionary containing the brainstormed ideas
    """
    try:
        prompt = f"""
        Brainstorm {num_ideas} {category} ideas related to '{topic}'.
        Provide creative, diverse, and actionable ideas.
        Format the response as a numbered list.
        """
        
        response = await llm.ainvoke(prompt)
        
        return {
            "topic": topic,
            "category": category,
            "num_ideas_requested": num_ideas,
            "ideas": response.content,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Error brainstorming ideas: {e}")
        return {
            "topic": topic,
            "category": category,
            "error": str(e),
            "success": False
        }

@mcp.resource(uri="llm://capabilities", name="llm_capabilities", description="Information about LLM capabilities")
async def get_llm_capabilities() -> str:
    """Resource that provides information about the LLM capabilities."""
    capabilities = {
        "model": "gpt-4o",
        "capabilities": [
            "Text analysis and processing",
            "Content generation",
            "Question answering",
            "Data formatting and conversion",
            "Creative brainstorming",
            "Summarization",
            "Translation",
            "Sentiment analysis",
            "Entity extraction"
        ],
        "supported_tasks": [
            "analyze", "summarize", "translate", "extract_entities", 
            "sentiment", "keywords"
        ],
        "content_types": [
            "article", "blog_post", "summary", "outline", "report", "tutorial"
        ],
        "data_formats": [
            "json", "csv", "xml", "text", "yaml", "markdown"
        ]
    }
    return json.dumps(capabilities, indent=2)

@mcp.prompt(name="task_prompt")
async def task_prompt(task_description: str, context: Optional[str] = None) -> str:
    """
    Generate a prompt for a specific task.
    
    Args:
        task_description: Description of the task
        context: Optional context for the task
    """
    base_prompt = f"Task: {task_description}"
    
    if context:
        base_prompt += f"\n\nContext: {context}"
    
    base_prompt += "\n\nPlease provide a detailed response addressing this task."
    
    return base_prompt

# Health check tool
@mcp.tool
async def health_check() -> Dict[str, Any]:
    """Check the health of the MCP server and LLM connection."""
    try:
        # Test LLM connection
        test_response = await llm.ainvoke("Respond with 'OK' to confirm connection.")
        
        return {
            "server_status": "healthy",
            "llm_status": "connected",
            "llm_response": test_response.content,
            "timestamp": str(asyncio.get_event_loop().time())
        }
    except Exception as e:
        return {
            "server_status": "healthy",
            "llm_status": "error",
            "error": str(e),
            "timestamp": str(asyncio.get_event_loop().time())
        }

if __name__ == "__main__":
    # Run the server
    mcp.run(transport="stdio")