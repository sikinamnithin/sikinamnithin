"""
Generic LangChain tools for the agent.
"""

import os
import json
import logging
from typing import Dict, List, Any, Optional
from langchain_core.tools import tool

logger = logging.getLogger(__name__)


# ==================== GLOBAL STATE (PER REQUEST) ====================

# Context data that can be accessed by tools
context_data = {}


# ==================== TOOL DEFINITIONS ====================


@tool
def search_internet(query: str) -> str:
    """Search the internet for information using DuckDuckGo (free search).

    Use this to research information not available in the context data.

    Args:
        query: The search query string

    Returns search results as text.
    """
    logger.info(f"🔍 Tool called: search_internet(query='{query}')")

    try:
        from ddgs import DDGS

        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))

        if not results:
            logger.warning("No search results found")
            return "No search results found."

        formatted_results = []
        for i, result in enumerate(results, 1):
            formatted_results.append(
                f"{i}. {result.get('title', 'No title')}\n"
                f"   {result.get('body', 'No description')}\n"
                f"   Source: {result.get('href', 'No URL')}\n"
            )

        logger.info(f"✅ Search completed: {len(results)} results")
        output = "\n".join(formatted_results)
        logger.info(f"📤 Tool output ({len(output)} chars): {output[:300]}..." if len(output) > 300 else f"📤 Tool output: {output}")
        return output

    except ImportError:
        logger.error("ddgs not installed")
        output = "Search unavailable: ddgs package not installed. Install with: pip install ddgs"
        logger.info(f"📤 Tool output: {output}")
        return output
    except Exception as e:
        logger.error(f"❌ Search error: {e}")
        output = f"Search error: {str(e)}"
        logger.info(f"📤 Tool output: {output}")
        return output


@tool
def get_context_data(key: str = None) -> Any:
    """Get context data that was provided for this request.

    Use this to access input data, instructions, or any other context
    that was provided when the agent was invoked.

    Args:
        key: Optional specific key to retrieve. If None, returns all context data.

    Returns the context data (string, dict, or any JSON-serializable data).
    """
    logger.info(f"📊 Tool called: get_context_data(key={key})")

    if not context_data:
        logger.warning("No context data available")
        output = "No context data available"
        logger.info(f"📤 Tool output: {output}")
        return output

    if key:
        value = context_data.get(key, f"Key '{key}' not found in context data")
        logger.info(f"✅ Retrieved context data for key '{key}'")
        logger.info(f"📤 Tool output: {str(value)[:200]}...")
        return value
    else:
        logger.info(f"✅ Retrieved all context data ({len(context_data)} keys)")
        logger.info(f"📤 Tool output: {list(context_data.keys())}")
        return context_data


# ==================== STATE MANAGEMENT ====================

from . import todos

def set_global_state(new_todo_list, new_task_outputs, new_context_data):
    """Set the global state variables for the current request"""
    global context_data
    todos.set_todo_state(new_todo_list, new_task_outputs)
    context_data = new_context_data


def get_global_state():
    """Get the current global state variables"""
    todo_list, task_outputs = todos.get_todo_state()
    return todo_list, task_outputs, context_data
