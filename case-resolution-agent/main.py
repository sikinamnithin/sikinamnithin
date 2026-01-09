#!/usr/bin/env python3
"""
Example: Using the agent in standalone mode (without Redis/MongoDB queue)
"""

import logging
from agent import create_agent

# Configure detailed logging for observability
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('agent_run.log')
    ]
)

print("📝 Logging to: agent_run.log and console")

def main():
    print("=" * 60)
    print("Case Resolution Agent - Trump vs Jean Carroll")
    print("=" * 60)

    # Create the agent
    # NOTE: Uses configuration from .env file (same Gemini setup as ai4contracts)
    agent = create_agent()

    # Optional parameters:
    # agent = create_agent(
    #     service_account_key_path="/path/to/key.json",  # Override env var
    #     additional_tools=[my_custom_tool],             # Add custom tools
    #     model_name="gemini-2.0-flash",                 # Override model
    #     temperature=0.5,                                # Adjust temperature
    # )

    # Define your system prompt (agent's role and behavior)
    system_prompt = """
You are a helpful case resolution assistant.

Your workflow:
1. Get the next task using get_next_task()
2. Work on that task using the available tools
3. Write your output using write_task_output(task_id, output)
4. Update the task status to 'completed' using update_task_status(task_id, 'completed')
5. Repeat until all tasks are done

Always be thorough and provide detailed analysis. Use search_documents() to find relevant information
in the case files when needed.
"""

    # Define what the agent should do
    user_prompt = """
Please complete all the tasks in your todo list. For each task:
1. Get the task details
2. Complete the work required
3. Save your output
4. Mark it as completed
5. Move to the next task

Work through all tasks systematically.
"""

    # Define the todo list
    todo_list = [
        {
            "id": 1,
            "name": "Get case timeline from graph",
            "description": "Use query_case_graph() to get the complete timeline of events in the case",
            "output_key": "timeline",
            "status": "pending"
        },
        {
            "id": 2,
            "name": "Find all entities in case",
            "description": "Use query_case_graph() to find all entities (people, organizations, locations) involved in the case",
            "output_key": "entities",
            "status": "pending"
        },
        {
            "id": 3,
            "name": "Search for key allegations",
            "description": "Use search_case_documents() to find Jean Carroll's key allegations against Trump in the case documents",
            "output_key": "allegations",
            "status": "pending"
        },
        {
            "id": 4,
            "name": "Find jury verdict and damages",
            "description": "Use query_case_graph() to find information about jury verdicts and damages awarded",
            "output_key": "verdict",
            "status": "pending"
        }
    ]

    # Define context data (input for the agent)
    # IMPORTANT: case_id must be an integer for Qdrant search to work
    # Note: case_id is unique across all tenants - no tenant_id needed
    context_data = {
        "case_id": 1,  # Trump vs Jean Carroll case
        "case_name": "E. Jean Carroll v. Donald J. Trump",
        "case_type": "Civil Defamation and Battery",
        "court": "U.S. District Court, Southern District of New York",
        "description": "Civil lawsuit filed by E. Jean Carroll against Donald Trump for defamation and battery"
    }

    # Process the request
    print("\n🚀 Starting agent processing...\n")

    outputs = agent.process(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        todo_list=todo_list,
        context_data=context_data,
        request_id="example-001"
    )

    # Display results
    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)

    for output in outputs:
        print(f"\nTask {output['taskId']}: {output['taskName']}")
        print(f"Output Key: {output['outputKey']}")
        print(f"Output:\n{output['output']}\n")
        print("-" * 60)

    print("\n✅ All tasks completed!")


if __name__ == "__main__":
    main()
