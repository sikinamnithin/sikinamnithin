"""
Generic Agent - LangGraph ReAct agent with todo management
"""

import os
import re
import json
import uuid
import logging
from typing import List, Dict, Any
from dotenv import load_dotenv
from langchain_google_vertexai import ChatVertexAI
from google.oauth2 import service_account
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from agent_lib.tools import (
    get_next_task,
    update_task_status,
    write_task_output,
    search_internet,
    get_context_data,
    set_global_state
)
from agent_lib.tools.graph_agent_tool import query_case_graph, set_graph_case_id
from agent_lib.tools.qdrant_agent_tool import search_case_documents, set_qdrant_case_id

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class GenericAgent:
    """LangGraph ReAct agent with todo management and configurable tools"""

    def __init__(
        self,
        service_account_key_path: str = None,
        additional_tools: List = None,
        model_name: str = None,
        temperature: float = 0.7,
        max_tokens: int = 4000
    ):
        """Initialize the generic agent

        Args:
            service_account_key_path: Path to GCP service account key file (defaults to env var SERVICE_ACCOUNT_KEY_PATH)
            additional_tools: Optional list of additional LangChain tools to add
            model_name: Model name (defaults to env var MODEL_NAME or gemini-2.5-pro)
            temperature: LLM temperature (default 0.7)
            max_tokens: Maximum tokens per response (default 4000)
        """
        logger.info("🤖 Initializing Generic Agent...")

        # Initialize Gemini (Vertex AI)
        gcp_project_id = os.getenv("GCP_PROJECT_ID")
        gcp_location = os.getenv("GCP_LOCATION", "europe-west8")
        model = model_name or os.getenv("MODEL_NAME", "gemini-2.5-pro")

        if not gcp_project_id:
            raise ValueError("GCP_PROJECT_ID environment variable is required")

        # Load credentials
        # Use provided path, or env var, or None for default credentials
        key_path = service_account_key_path or os.getenv("SERVICE_ACCOUNT_KEY_PATH")

        if key_path:
            if not os.path.exists(key_path):
                raise ValueError(f"Service account key file not found: {key_path}")
            credentials = service_account.Credentials.from_service_account_file(
                key_path,
                scopes=["https://www.googleapis.com/auth/cloud-platform"]
            )
            logger.info(f"Using service account key: {key_path}")
        else:
            # Use default credentials (gcloud auth)
            credentials = None
            logger.info("Using default GCP credentials")

        self.llm = ChatVertexAI(
            model=model,
            project=gcp_project_id,
            location=gcp_location,
            credentials=credentials,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        # Define default tools
        self.tools = [
            get_next_task,
            update_task_status,
            write_task_output,
            search_internet,
            get_context_data,
            search_case_documents,
            query_case_graph
        ]

        # Add any additional tools
        if additional_tools:
            self.tools.extend(additional_tools)
            logger.info(f"➕ Added {len(additional_tools)} additional tools")

        # Create memory for conversation history
        self.memory = MemorySaver()

        # Agent will be created dynamically
        self.agent = None

        logger.info(f"✅ Generic Agent initialized with {len(self.tools)} tools")

    def process(
        self,
        system_prompt: str,
        user_prompt: str,
        todo_list: List[Dict],
        context_data: Dict = None,
        request_id: str = None,
        recursion_limit: int = 150
    ) -> List[Dict]:
        """Process a request through the agent.

        Args:
            system_prompt: System prompt that defines the agent's role and behavior
            user_prompt: User prompt that tells the agent what to do
            todo_list: List of tasks to complete. Each task should have:
                {
                    "id": int,
                    "name": str,
                    "description": str,
                    "output_key": str (optional - key to use in output dict),
                    "status": str (pending/in_progress/completed)
                }
            context_data: Dictionary of context data accessible via get_context_data tool
            request_id: Unique ID for this request (for thread isolation)
            recursion_limit: Maximum recursion depth (default 150)

        Returns:
            List of task outputs:
            [
                {
                    "taskId": int,
                    "taskName": str,
                    "outputKey": str,
                    "output": str
                },
                ...
            ]
        """
        logger.info("🚀 Starting agent processing...")

        # Validate todo_list
        for task in todo_list:
            if "id" not in task or "name" not in task or "description" not in task:
                raise ValueError(f"Invalid task format: {task}. Must have id, name, and description")
            task.setdefault("status", "pending")
            task.setdefault("output_key", f"task_{task['id']}")

        # Create the ReAct agent with system prompt
        self.agent = create_react_agent(
            self.llm,
            self.tools,
            prompt=system_prompt,
            checkpointer=self.memory
        )

        # Initialize task outputs dict
        task_outputs = {}

        # Initialize sub-agents if case_id is provided
        if context_data and "case_id" in context_data:
            case_id = context_data.get("case_id")

            # Set case_id for Qdrant search agent
            set_qdrant_case_id(case_id)
            logger.info(f"✅ Qdrant search agent initialized for case_id={case_id}")

            # Set case_id for graph agent
            set_graph_case_id(case_id)
            logger.info(f"✅ Graph agent initialized for case_id={case_id}")
        else:
            logger.info("ℹ️  No case_id provided - Sub-agents will not be available")

        # Set global state so tools can access it
        set_global_state(
            new_todo_list=todo_list,
            new_task_outputs=task_outputs,
            new_context_data=context_data or {}
        )

        logger.info(f"📋 Initialized {len(todo_list)} tasks")

        # Create config with unique thread_id
        thread_id = f"request-{request_id}" if request_id else f"request-{uuid.uuid4()}"
        config = {
            "configurable": {"thread_id": thread_id},
            "recursion_limit": recursion_limit
        }

        logger.info(f"🔧 Using thread_id: {thread_id}")

        try:
            # Invoke the agent - it will autonomously work through all tasks
            logger.info("🎯 Invoking agent to process all tasks...")
            result = self.agent.invoke(
                {"messages": [{"role": "user", "content": user_prompt}]},
                config=config
            )

            logger.info("📊 Agent execution completed")

            # Extract and format outputs
            outputs_array = []
            for task in todo_list:
                task_id = task["id"]
                task_name = task["name"]
                output_key = task.get("output_key", f"task_{task_id}")
                raw_output = task_outputs.get(task_id)

                if not raw_output:
                    logger.warning(f"No output generated for task {task_id}")
                    raw_output = f"Error: No output generated for task '{task_name}'"

                outputs_array.append({
                    "taskId": task_id,
                    "taskName": task_name,
                    "outputKey": output_key,
                    "output": raw_output
                })

            # Log completion stats
            completed_tasks = sum(1 for t in todo_list if t["status"] == "completed")
            total_tasks = len(todo_list)
            logger.info(f"{'='*60}")
            logger.info(f"✅ Processing complete: {completed_tasks}/{total_tasks} tasks completed")
            logger.info(f"✅ Generated {len(outputs_array)} outputs")
            logger.info(f"{'='*60}")

            return outputs_array

        except Exception as e:
            logger.error(f"❌ Error during agent processing: {e}", exc_info=True)
            raise


def create_agent(**kwargs) -> GenericAgent:
    """Factory function to create a new agent instance

    Args:
        **kwargs: Arguments to pass to GenericAgent constructor

    Returns:
        GenericAgent instance
    """
    return GenericAgent(**kwargs)
