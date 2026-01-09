"""
Tool to invoke the Qdrant Search Agent as a sub-agent
"""

import logging
from langchain_core.tools import tool

logger = logging.getLogger(__name__)

# Global state for case_id
case_id: int = None


@tool
def search_case_documents(query: str) -> str:
    """Search case documents using semantic vector search.

    This invokes a specialized Qdrant Search Agent that searches through case documents
    using semantic similarity. It can find relevant passages, quotes, and information
    from legal documents.

    Use this when you need to find specific information from case documents such as:
    - "What are the key allegations?"
    - "Find Trump's defense arguments"
    - "What did the jury verdict say?"
    - "Search for information about damages awarded"
    - "Find details about the incident at Bergdorf Goodman"

    The agent will search the documents and synthesize the results into a clear answer.

    Args:
        query: Natural language search query describing what you're looking for

    Returns:
        Search results from case documents with relevant passages and references
    """
    logger.info(f"🔍 Tool called: search_case_documents()")
    logger.info(f"   📝 Query: {query}")
    logger.info(f"   🔑 Case ID: {case_id}")

    if not case_id:
        error_msg = "Case ID not set. Cannot search documents."
        logger.error(error_msg)
        return error_msg

    try:
        # Import here to avoid circular dependency
        from agents import create_qdrant_agent

        # Create Qdrant search agent
        agent = create_qdrant_agent()

        # Search documents
        answer = agent.search(query, case_id=case_id)

        logger.info(f"   ✅ Document search completed")
        return answer

    except Exception as e:
        logger.error(f"❌ Document search error: {e}", exc_info=True)
        return f"Error searching documents: {str(e)}"


def set_qdrant_case_id(new_case_id: int):
    """Set the case ID for Qdrant searches"""
    global case_id
    case_id = new_case_id
    logger.info(f"✅ Qdrant case_id set: {case_id}")
