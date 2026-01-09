import os
import logging
from qdrant_client import QdrantClient

logger = logging.getLogger(__name__)


def create_qdrant_client() -> QdrantClient:
    try:
        host = os.getenv("QDRANT_HOST", "127.0.0.1")
        port = int(os.getenv("QDRANT_PORT", "6334"))
        api_key = os.getenv("QDRANT_API_KEY")
        use_tls = os.getenv("QDRANT_TLS", "false").lower() == "true"

        logger.info(f"🔌 Connecting to Qdrant at {host}:{port} (TLS: {use_tls})")

        client = QdrantClient(
            host=host,
            grpc_port=port,
            api_key=api_key if api_key else None,
            prefer_grpc=True,
            timeout=10.0
        )

        collections = client.get_collections()
        logger.info(f"✅ Connected to Qdrant successfully! Collections: {len(collections.collections)}")

        return client

    except Exception as e:
        logger.error(f"❌ Failed to connect to Qdrant: {e}")
        return None
