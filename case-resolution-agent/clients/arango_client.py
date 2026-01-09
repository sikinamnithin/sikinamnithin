import os
import logging
from arango import ArangoClient
from arango.database import StandardDatabase

logger = logging.getLogger(__name__)


def create_arango_client() -> StandardDatabase:
    try:
        host = os.getenv("ARANGO_HOST", "http://127.0.0.1:8529")
        user = os.getenv("ARANGO_USER", "root")
        password = os.getenv("ARANGO_PASSWORD", "rootpassword")
        database = os.getenv("ARANGO_DATABASE", "cases")

        logger.info(f"🔌 Connecting to ArangoDB at {host}")
        logger.info(f"   Database: {database}")

        client = ArangoClient(hosts=host)
        db = client.db(database, username=user, password=password)

        collections = db.collections()
        logger.info(f"✅ Connected to ArangoDB successfully! Collections: {len(collections)}")

        return db

    except Exception as e:
        logger.error(f"❌ Failed to connect to ArangoDB: {e}")
        return None
