# Generic Case Resolution Agent

A flexible LangGraph-based agent with todo management, designed for processing tasks autonomously using Google Vertex AI (Gemini).

## Features

- **LangGraph ReAct Agent**: Autonomous reasoning and action agent
- **Todo Management**: Built-in task tracking with get_next_task, update_task_status, write_task_output tools
- **Configurable**: Set system prompt, user prompt, and todo list dynamically
- **Context Data**: Pass input data accessible via get_context_data tool
- **Internet Search**: Built-in DuckDuckGo search tool
- **Standalone Mode**: Simple, no infrastructure dependencies
- **Google Vertex AI**: Uses Gemini 2.5 Pro (same as ai4contracts)

## Project Structure

```
case-resolution-agent/
├── main.py                 # Main entry point with example usage
├── agent.py                # Agent class (GenericAgent)
├── agent_lib/
│   ├── tools/
│   │   ├── todos.py       # Todo management tools
│   │   └── generic.py     # Generic tools (search, context)
│   └── __init__.py
├── .env                    # Environment configuration (pre-configured)
├── .env.example            # Environment template
├── .gitignore
├── requirements.txt        # Dependencies
├── pyproject.toml         # Project metadata
└── README.md              # Documentation
```

## Installation

1. **Install dependencies:**

```bash
# Using uv (recommended)
uv pip install -e .

# Or using pip
pip install -e .
```

2. **Install optional search dependency:**

```bash
pip install duckduckgo-search
```

3. **Environment is already configured!**

The `.env` file is already set up to use the same Gemini configuration as ai4contracts:
- **GCP_PROJECT_ID**: ai4c-477916
- **GCP_LOCATION**: europe-west8
- **MODEL_NAME**: gemini-2.5-pro
- **SERVICE_ACCOUNT_KEY_PATH**: ../ai4contracts/contract-worker-python/renewal/ai4c-vertex-key.json

You're ready to go! Just run:

```bash
python main.py
```

## Usage

```python
from agent import create_agent

# Create agent
agent = create_agent()

# Define system prompt (agent role and behavior)
system_prompt = """
You are a case resolution assistant.
Use get_next_task() to get tasks, complete them, save output with write_task_output(),
and update status with update_task_status().
"""

# Define user prompt (what to do)
user_prompt = "Complete all tasks in the todo list."

# Define todo list
todo_list = [
    {
        "id": 1,
        "name": "Analyze case",
        "description": "Analyze the case details",
        "output_key": "analysis",
        "status": "pending"
    },
    {
        "id": 2,
        "name": "Propose resolution",
        "description": "Propose a resolution strategy",
        "output_key": "resolution",
        "status": "pending"
    }
]

# Context data accessible via get_context_data()
context_data = {
    "case_id": "CASE-001",
    "description": "Customer complaint..."
}

# Process
outputs = agent.process(
    system_prompt=system_prompt,
    user_prompt=user_prompt,
    todo_list=todo_list,
    context_data=context_data
)

# Get results
for output in outputs:
    print(f"{output['outputKey']}: {output['output']}")
```

### Run the example:

```bash
python main.py
```

## Available Tools

The agent has access to these tools:

1. **get_next_task()**: Get the next pending task
2. **update_task_status(task_id, status)**: Update task status (pending/in_progress/completed)
3. **write_task_output(task_id, output)**: Save task output
4. **get_context_data(key)**: Get context data by key (or all if key=None)
5. **search_internet(query)**: Search the web using DuckDuckGo

### Adding Custom Tools

```python
from langchain_core.tools import tool

@tool
def my_custom_tool(param: str) -> str:
    """Description of what this tool does"""
    return f"Result for {param}"

agent = create_agent(additional_tools=[my_custom_tool])
```

## How It Works

1. **Agent Creation**: The agent is initialized with LangGraph's `create_react_agent`
2. **Global State**: Todo list, task outputs, and context data are stored in global state
3. **Autonomous Execution**: Agent autonomously:
   - Calls `get_next_task()` to get a task
   - Uses tools to complete the task
   - Calls `write_task_output()` to save results
   - Calls `update_task_status()` to mark complete
   - Repeats until all tasks done
4. **Results**: Outputs are collected and returned as a list

## Customization

### Custom System Prompt

The system prompt defines the agent's role and behavior. Tailor it to your use case:

```python
system_prompt = """
You are a legal case analyst specializing in contract disputes.

Your workflow:
1. Get the next task using get_next_task()
2. Read case details with get_context_data()
3. Research relevant laws with search_internet()
4. Write detailed analysis with write_task_output()
5. Mark task complete with update_task_status()

Be thorough and cite sources.
"""
```

### Custom Todo Lists

Define tasks specific to your domain:

```python
todo_list = [
    {
        "id": 1,
        "name": "Extract key facts",
        "description": "Extract all relevant facts from the case",
        "output_key": "facts"
    },
    {
        "id": 2,
        "name": "Identify legal issues",
        "description": "Identify applicable laws and regulations",
        "output_key": "legal_issues"
    },
    {
        "id": 3,
        "name": "Draft resolution",
        "description": "Draft a proposed resolution with rationale",
        "output_key": "resolution"
    }
]
```

## Comparison with ai4contracts

This generic agent is based on the ai4contracts renewal agent but simplified:

**Similarities:**
- LangGraph ReAct agent architecture ✓
- Todo management tools (get_next_task, update_task_status, write_task_output) ✓
- Google Vertex AI (Gemini 2.5 Pro) ✓
- Same GCP project and credentials ✓
- Global state management ✓

**Differences:**
- ✅ **Standalone**: No Redis/MongoDB required
- ✅ **Generic**: Not hardcoded to contracts - works for any domain
- ✅ **Flexible**: System prompt and todo list are parameters
- ✅ **Simple**: Easier to understand and customize
- ✅ **Lightweight**: Minimal dependencies

## Development

### Running Tests

```bash
# Add tests in tests/ directory
pytest tests/
```

### Logging

The agent uses Python's logging module. Adjust level as needed:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## License

MIT

## Support

For issues or questions, please open an issue on GitHub.
