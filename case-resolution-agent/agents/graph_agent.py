"""
Graph Query Agent - Specialized agent for querying ArangoDB case graph
"""

import os
import logging
from typing import Dict, Any
from dotenv import load_dotenv
from langchain_google_vertexai import ChatVertexAI
from google.oauth2 import service_account
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from clients.arango_client import create_arango_client
from agent_lib.tools.arango_query import (
    query_aql,
    get_entities,
    get_timeline,
    get_documents,
    find_relationships,
    set_arango_state
)

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class GraphQueryAgent:
    """Specialized agent for querying case graph database"""

    def __init__(
        self,
        service_account_key_path: str = None,
        model_name: str = None,
        temperature: float = 0
    ):
        """Initialize the Graph Query Agent"""
        logger.info("🤖 Initializing Graph Query Agent...")

        # Get configuration from environment
        project_id = os.getenv("GCP_PROJECT_ID")
        location = os.getenv("GCP_LOCATION")
        model_name = model_name or os.getenv("MODEL_NAME", "gemini-2.5-pro")

        # Service account key
        key_path = service_account_key_path or os.getenv("SERVICE_ACCOUNT_KEY_PATH")
        if key_path:
            logger.info(f"Using service account key: {key_path}")
            credentials = service_account.Credentials.from_service_account_file(key_path)
        else:
            credentials = None

        # Initialize LLM
        self.llm = ChatVertexAI(
            model_name=model_name,
            project=project_id,
            location=location,
            credentials=credentials,
            temperature=temperature
        )

        # Initialize tools
        self.tools = [
            query_aql,
            get_entities,
            get_timeline,
            get_documents,
            find_relationships
        ]

        # Create agent with memory
        memory = MemorySaver()
        self.agent = create_react_agent(
            self.llm,
            self.tools,
            checkpointer=memory
        )

        logger.info(f"✅ Graph Query Agent initialized with {len(self.tools)} tools")

    def query(
        self,
        question: str,
        case_id: int,
        thread_id: str = "graph-query-thread"
    ) -> str:
        """
        Query the case graph database

        Args:
            question: Natural language question about the case graph
            case_id: Case ID to query
            thread_id: Thread ID for conversation memory

        Returns:
            Answer from the graph query
        """
        logger.info("🚀 Starting graph query...")
        logger.info(f"   Question: {question}")
        logger.info(f"   Case ID: {case_id}")

        # Initialize ArangoDB connection
        arango_db = create_arango_client()
        if not arango_db:
            logger.error("❌ Failed to connect to ArangoDB")
            return "Error: Could not connect to graph database"

        # Set global state for tools
        set_arango_state(arango_db, case_id)

        # System prompt for graph agent
        system_prompt = f"""You are a specialized graph database query agent.

Your job is to answer questions by querying the ArangoDB case graph database.

Available data in the graph:
- **entities**: People, organizations, locations, courts involved in the case
- **events**: Timeline of events in the case
- **case_documents**: Legal documents filed in the case
- **relationships**: Graph edges connecting entities, events, and documents

Available tools:
- query_aql: Run custom AQL queries for complex graph operations
- get_entities: Get all entities, optionally filtered by type
- get_timeline: Get chronological timeline of case events
- get_documents: Get case documents, optionally filtered by type
- find_relationships: Find all relationships for a specific entity

Current case_id: {case_id}

When using query_aql, the @case_id bind variable is automatically available.

Be concise and focus on answering the specific question asked."""

        # Invoke agent
        try:
            config = {"configurable": {"thread_id": thread_id}}

            result = self.agent.invoke(
                {"messages": [("system", system_prompt), ("user", question)]},
                config=config
            )

            # Extract final answer
            messages = result.get("messages", [])
            if messages:
                final_message = messages[-1]
                answer = final_message.content if hasattr(final_message, 'content') else str(final_message)
                logger.info(f"✅ Graph query completed")
                return answer
            else:
                return "No response from graph agent"

        except Exception as e:
            logger.error(f"❌ Graph query error: {e}", exc_info=True)
            return f"Error querying graph: {str(e)}"


def create_graph_agent(**kwargs) -> GraphQueryAgent:
    """Factory function to create a graph query agent"""
    return GraphQueryAgent(**kwargs)


# For standalone testing
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Create agent
    agent = create_graph_agent()

    # Test queries
    test_questions = [
        "Who are all the entities involved in the case?",
        "What is the timeline of events?",
        "What relationships does Donald Trump have in this case?",
        "What documents were filed in the case?"
    ]

    print("\n" + "=" * 60)
    print("Graph Query Agent - Test Run")
    print("=" * 60)

    for question in test_questions:
        print(f"\n❓ Question: {question}")
        answer = agent.query(question, case_id=1)
        print(f"💡 Answer: {answer}\n")
        print("-" * 60)
