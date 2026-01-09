"""
Tool to invoke the Graph Query Agent as a sub-agent
"""

import logging
from langchain_core.tools import tool

logger = logging.getLogger(__name__)

# Global state for case_id
case_id: int = None


@tool
def query_case_graph(question: str) -> str:
    """Query the case graph database using natural language.

    This invokes a specialized Graph Query Agent that can answer questions about:
    - Entities (people, organizations, locations, courts) in the case
    - Timeline of events
    - Case documents
    - Relationships between entities

    Use this when you need to find structured information about the case, such as:
    - "Who are the key people in this case?"
    - "What is the timeline of events?"
    - "What documents were filed?"
    - "What relationships does [person] have in this case?"
    - "When did [event] happen?"

    Args:
        question: Natural language question about the case graph

    Returns:
        Answer from the graph database
    """
    logger.info(f"🔍 Tool called: query_case_graph()")
    logger.info(f"   📝 Question: {question}")
    logger.info(f"   🔑 Case ID: {case_id}")

    if not case_id:
        error_msg = "Case ID not set. Cannot query graph database."
        logger.error(error_msg)
        return error_msg

    try:
        # Import here to avoid circular dependency
        from agents import create_graph_agent

        # Create graph agent
        agent = create_graph_agent()

        # Query the graph
        answer = agent.query(question, case_id=case_id)

        logger.info(f"   ✅ Graph query completed")
        return answer

    except Exception as e:
        logger.error(f"❌ Graph query error: {e}", exc_info=True)
        return f"Error querying graph: {str(e)}"


def set_graph_case_id(new_case_id: int):
    """Set the case ID for graph queries"""
    global case_id
    case_id = new_case_id
    logger.info(f"✅ Graph case_id set: {case_id}")
