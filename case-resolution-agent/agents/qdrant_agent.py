"""
Qdrant Document Search Agent - Specialized agent for searching case documents
"""

import os
import logging
from typing import Dict, Any
from dotenv import load_dotenv
from langchain_google_vertexai import ChatVertexAI
from google.oauth2 import service_account
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from clients.qdrant_client import create_qdrant_client
from agent_lib.tools.qdrant_search import (
    search_documents,
    set_qdrant_state
)

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class QdrantSearchAgent:
    """Specialized agent for searching case documents using Qdrant vector search"""

    def __init__(
        self,
        service_account_key_path: str = None,
        model_name: str = None,
        temperature: float = 0
    ):
        """Initialize the Qdrant Search Agent"""
        logger.info("🤖 Initializing Qdrant Search Agent...")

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

        # Initialize tools - only search_documents
        self.tools = [search_documents]

        # Create agent with memory
        memory = MemorySaver()
        self.agent = create_react_agent(
            self.llm,
            self.tools,
            checkpointer=memory
        )

        logger.info(f"✅ Qdrant Search Agent initialized with {len(self.tools)} tool")

    def search(
        self,
        query: str,
        case_id: int,
        thread_id: str = "qdrant-search-thread"
    ) -> str:
        """
        Search case documents using Qdrant vector search

        Args:
            query: Natural language search query
            case_id: Case ID to search within
            thread_id: Thread ID for conversation memory

        Returns:
            Search results from case documents
        """
        logger.info("🚀 Starting document search...")
        logger.info(f"   Query: {query}")
        logger.info(f"   Case ID: {case_id}")

        # Initialize Qdrant connection
        qdrant_client = create_qdrant_client()
        if not qdrant_client:
            logger.error("❌ Failed to connect to Qdrant")
            return "Error: Could not connect to document search database"

        # Set global state for tools
        set_qdrant_state(qdrant_client, case_id)

        # System prompt for Qdrant agent
        system_prompt = f"""You are a specialized document search agent.

Your job is to search case documents using semantic vector search in Qdrant.

You have access to:
- **search_documents**: Searches case documents using semantic similarity

Current case_id: {case_id}

When searching:
1. Use the search_documents tool with relevant search queries
2. You may need to search multiple times with different queries to find all relevant information
3. Synthesize the results into a clear, concise answer
4. Include specific references (file names, page numbers) when possible

Be thorough but concise. Focus on answering the specific question asked."""

        # Invoke agent
        try:
            config = {"configurable": {"thread_id": thread_id}}

            result = self.agent.invoke(
                {"messages": [("system", system_prompt), ("user", query)]},
                config=config
            )

            # Extract final answer
            messages = result.get("messages", [])
            if messages:
                final_message = messages[-1]
                answer = final_message.content if hasattr(final_message, 'content') else str(final_message)
                logger.info(f"✅ Document search completed")
                return answer
            else:
                return "No response from search agent"

        except Exception as e:
            logger.error(f"❌ Search error: {e}", exc_info=True)
            return f"Error searching documents: {str(e)}"


def create_qdrant_agent(**kwargs) -> QdrantSearchAgent:
    """Factory function to create a Qdrant search agent"""
    return QdrantSearchAgent(**kwargs)


# For standalone testing
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Create agent
    agent = create_qdrant_agent()

    # Test queries
    test_queries = [
        "What are Jean Carroll's key allegations against Trump?",
        "What was Trump's defense in the case?",
        "What did the jury find in the verdict?"
    ]

    print("\n" + "=" * 60)
    print("Qdrant Search Agent - Test Run")
    print("=" * 60)

    for query in test_queries:
        print(f"\n❓ Query: {query}")
        answer = agent.search(query, case_id=1)
        print(f"💡 Answer: {answer}\n")
        print("-" * 60)
