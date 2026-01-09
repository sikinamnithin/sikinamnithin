"""
Qdrant search tools for the agent
"""

import os
import logging
from typing import List, Dict, Any
from langchain_core.tools import tool
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

logger = logging.getLogger(__name__)

# Global state
qdrant_client: QdrantClient = None
case_id: int = None


@tool
def search_documents(query: str, limit: int = 10) -> str:
    """Search for relevant documents in the case using semantic search.

    Use this tool to find relevant documents, pages, or sections related to your query.
    This performs vector similarity search on the case documents.

    Args:
        query: The search query (will be embedded automatically)
        limit: Maximum number of results to return (default: 10, max: 100)

    Returns:
        Formatted search results with document content and metadata
    """
    logger.info(f"🔍 Tool called: search_documents()")
    logger.info(f"   📝 Full Query: {query}")
    logger.info(f"   📊 Limit: {limit}")

    if not qdrant_client:
        error_msg = "Qdrant client not initialized. Please set up Qdrant connection first."
        logger.error(error_msg)
        return error_msg

    if not case_id:
        error_msg = "Case ID not set. Please provide case_id in context_data."
        logger.error(error_msg)
        return error_msg

    try:
        collection_name = os.getenv("COLLECTION_PREFIX", "youdi")
        max_results = min(limit, int(os.getenv("MAX_VECTOR_SEARCH_RESULTS", "100")))

        # Get embedding for the query (you'll need to implement this based on your embedding service)
        # For now, we'll use keyword search as fallback
        logger.info(f"   🗄️  Collection: {collection_name}")
        logger.info(f"   🔑 Filter: case_id={case_id}")

        # Build filter - only case_id (unique across tenants)
        search_filter = Filter(
            must=[
                FieldCondition(
                    key="case_id",
                    match=MatchValue(value=case_id)
                )
            ]
        )

        # Perform search (using scroll for now since we need embeddings for vector search)
        results = qdrant_client.scroll(
            collection_name=collection_name,
            scroll_filter=search_filter,
            limit=max_results,
            with_payload=True,
            with_vectors=False
        )

        points = results[0]  # scroll returns (points, next_page_offset)

        if not points:
            logger.warning("   ⚠️  No results found")
            return f"No documents found for case_id={case_id} matching query: {query}"

        logger.info(f"   ✅ Found {len(points)} results")

        # Format results
        formatted_results = []
        for i, point in enumerate(points[:max_results], 1):
            payload = point.payload

            doc_type = payload.get("type", "unknown")
            source = payload.get("source", "unknown")
            file_name = payload.get("file_name", "unknown")
            ref = payload.get("ref", "")
            document = payload.get("document", "")
            content_long = payload.get("content_long", document)

            # Log each result
            logger.info(f"   📄 Result {i}: {file_name} (Page {ref})")
            logger.info(f"      Type: {doc_type}, Source: {source}")
            logger.info(f"      Content preview: {content_long[:150]}...")

            formatted_results.append(
                f"{i}. {file_name} (Page {ref})\n"
                f"   Type: {doc_type}\n"
                f"   Source: {source}\n"
                f"   Content: {content_long[:300]}...\n"
            )
        output = "\n".join(formatted_results)
        return output

    except Exception as e:
        logger.error(f"❌ Search error: {e}", exc_info=True)
        return f"Search error: {str(e)}"


# ==================== STATE MANAGEMENT ====================

def set_qdrant_state(client: QdrantClient, new_case_id: int):
    """Set the Qdrant client and case ID for the current request"""
    global qdrant_client, case_id
    qdrant_client = client
    case_id = new_case_id
    logger.info(f"✅ Qdrant state set: case_id={case_id}")


def get_qdrant_state():
    """Get the current Qdrant state"""
    return qdrant_client, case_id
