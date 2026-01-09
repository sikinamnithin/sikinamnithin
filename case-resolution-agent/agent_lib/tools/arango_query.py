"""
ArangoDB query tools for the graph agent
"""

import os
import logging
from typing import List, Dict, Any
from langchain_core.tools import tool
from arango.database import StandardDatabase

logger = logging.getLogger(__name__)

# Global state
arango_db: StandardDatabase = None
case_id: int = None


@tool
def query_aql(aql_query: str) -> str:
    """Execute an AQL (ArangoDB Query Language) query on the case graph database.

    Use this to run custom graph queries. The case_id is automatically available as @case_id bind variable.

    Example queries:
    - Get all entities: FOR entity IN entities RETURN entity
    - Find relationships: FOR v, e IN 1..2 OUTBOUND 'entities/trump' relationships RETURN {vertex: v, edge: e}
    - Timeline: FOR event IN events FILTER event.case_id == @case_id SORT event.date RETURN event

    Args:
        aql_query: The AQL query string to execute

    Returns:
        Query results formatted as JSON-like text
    """
    logger.info(f"🔍 Tool called: query_aql()")
    logger.info(f"   📝 Query: {aql_query}")

    if not arango_db:
        error_msg = "ArangoDB not initialized. Please set up connection first."
        logger.error(error_msg)
        return error_msg

    try:
        # Execute query with case_id as bind parameter
        bind_vars = {"case_id": case_id} if case_id else {}
        cursor = arango_db.aql.execute(aql_query, bind_vars=bind_vars)
        results = list(cursor)

        if not results:
            logger.warning("   ⚠️  No results found")
            return "No results found for the query."

        logger.info(f"   ✅ Found {len(results)} results")

        # Format results - remove internal fields
        formatted_results = []
        for i, result in enumerate(results, 1):
            if isinstance(result, dict):
                clean_result = {k: v for k, v in result.items() if not k.startswith('_')}
                formatted_results.append(f"{i}. {clean_result}")
            else:
                formatted_results.append(f"{i}. {result}")

        output = "\n".join(str(r) for r in formatted_results)
        logger.info(f"   📤 Output: {output[:200]}...")
        return output

    except Exception as e:
        logger.error(f"❌ Query error: {e}", exc_info=True)
        return f"Query error: {str(e)}"


@tool
def get_entities(entity_type: str = None) -> str:
    """Get entities (people, organizations, locations, courts) from the case.

    Args:
        entity_type: Optional filter by type (person, organization, location, court)

    Returns:
        List of entities with details
    """
    logger.info(f"🔍 Tool called: get_entities(type={entity_type})")

    if not arango_db:
        return "ArangoDB not initialized."

    try:
        if entity_type:
            query = "FOR e IN entities FILTER e.type == @type RETURN e"
            bind_vars = {"type": entity_type}
        else:
            query = "FOR e IN entities RETURN e"
            bind_vars = {}

        cursor = arango_db.aql.execute(query, bind_vars=bind_vars)
        results = list(cursor)

        if not results:
            return f"No entities found{' of type ' + entity_type if entity_type else ''}."

        logger.info(f"   ✅ Found {len(results)} entities")

        output = []
        for e in results:
            output.append(f"- {e.get('name')} ({e.get('type')}): {e.get('description', 'N/A')}")

        return "\n".join(output)

    except Exception as e:
        logger.error(f"❌ Error: {e}")
        return f"Error: {str(e)}"


@tool
def get_timeline() -> str:
    """Get chronological timeline of all events in the case.

    Returns:
        Timeline of events sorted by date
    """
    logger.info(f"🔍 Tool called: get_timeline()")

    if not arango_db or not case_id:
        return "ArangoDB not initialized or case_id not set."

    try:
        query = """
        FOR event IN events
        FILTER event.case_id == @case_id
        SORT event.date
        RETURN event
        """

        cursor = arango_db.aql.execute(query, bind_vars={"case_id": case_id})
        results = list(cursor)

        if not results:
            return "No events found."

        logger.info(f"   ✅ Found {len(results)} events")

        output = []
        for event in results:
            line = f"📅 {event.get('date', 'Unknown')} - {event.get('event_type', 'unknown')}: {event.get('description')}"
            if event.get('damages'):
                line += f" [Damages: ${event['damages']:,}]"
            output.append(line)

        return "\n".join(output)

    except Exception as e:
        logger.error(f"❌ Error: {e}")
        return f"Error: {str(e)}"


@tool
def get_documents(document_type: str = None) -> str:
    """Get documents filed in the case.

    Args:
        document_type: Optional filter (complaint, deposition, verdict, appeal_opinion)

    Returns:
        List of documents with metadata
    """
    logger.info(f"🔍 Tool called: get_documents(type={document_type})")

    if not arango_db or not case_id:
        return "ArangoDB not initialized or case_id not set."

    try:
        if document_type:
            query = """
            FOR doc IN case_documents
            FILTER doc.case_id == @case_id AND doc.document_type == @doc_type
            RETURN doc
            """
            bind_vars = {"case_id": case_id, "doc_type": document_type}
        else:
            query = """
            FOR doc IN case_documents
            FILTER doc.case_id == @case_id
            RETURN doc
            """
            bind_vars = {"case_id": case_id}

        cursor = arango_db.aql.execute(query, bind_vars=bind_vars)
        results = list(cursor)

        if not results:
            return f"No documents found{' of type ' + document_type if document_type else ''}."

        logger.info(f"   ✅ Found {len(results)} documents")

        output = []
        for doc in results:
            line = f"📄 {doc.get('title')} ({doc.get('document_type')})"
            if doc.get('file_name'):
                line += f" - {doc['file_name']}"
            if doc.get('description'):
                line += f"\n   {doc['description']}"
            output.append(line)

        return "\n".join(output)

    except Exception as e:
        logger.error(f"❌ Error: {e}")
        return f"Error: {str(e)}"


@tool
def find_relationships(entity_name: str) -> str:
    """Find all relationships for a specific entity in the graph.

    Args:
        entity_name: Name of the entity (e.g., "Donald J. Trump", "E. Jean Carroll")

    Returns:
        Graph relationships for the entity
    """
    logger.info(f"🔍 Tool called: find_relationships(entity={entity_name})")

    if not arango_db:
        return "ArangoDB not initialized."

    try:
        # Find entity first
        find_query = "FOR e IN entities FILTER e.name == @name LIMIT 1 RETURN e"
        cursor = arango_db.aql.execute(find_query, bind_vars={"name": entity_name})
        entities = list(cursor)

        if not entities:
            return f"Entity '{entity_name}' not found."

        entity_id = entities[0]['_id']
        logger.info(f"   ✅ Found entity: {entity_id}")

        # Traverse relationships
        traverse_query = """
        FOR v, e IN 1..2 ANY @start relationships
        RETURN {
            relationship: e.relationship,
            from: DOCUMENT(e._from).name || DOCUMENT(e._from).title || e._from,
            to: DOCUMENT(e._to).name || DOCUMENT(e._to).title || e._to,
            details: e
        }
        """

        cursor = arango_db.aql.execute(traverse_query, bind_vars={"start": entity_id})
        results = list(cursor)

        if not results:
            return f"No relationships found for '{entity_name}'."

        logger.info(f"   ✅ Found {len(results)} relationships")

        output = [f"Relationships for {entity_name}:\n"]
        for rel in results:
            line = f"  • {rel['from']} --[{rel['relationship']}]--> {rel['to']}"
            details = rel.get('details', {})
            if details.get('accusation'):
                line += f" ({details['accusation']})"
            output.append(line)

        return "\n".join(output)

    except Exception as e:
        logger.error(f"❌ Error: {e}")
        return f"Error: {str(e)}"


# ==================== STATE MANAGEMENT ====================

def set_arango_state(db: StandardDatabase, new_case_id: int):
    """Set the ArangoDB connection and case ID for the current request"""
    global arango_db, case_id
    arango_db = db
    case_id = new_case_id
    logger.info(f"✅ ArangoDB state set: case_id={case_id}")


def get_arango_state():
    """Get the current ArangoDB state"""
    return arango_db, case_id
