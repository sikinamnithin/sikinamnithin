"""
LangChain tools for managing todo lists and task outputs.
"""

import logging
from typing import Dict, List, Any, Optional
from langchain_core.tools import tool

logger = logging.getLogger(__name__)

# ==================== GLOBAL STATE (PER REQUEST) ====================

# These will be initialized fresh for each request
todo_list = []
task_outputs = {}

# ==================== TOOL DEFINITIONS ====================

@tool
def get_next_task() -> dict:
    """Get the next task to work on.

    Automatically picks the next pending task, sets it to 'in_progress', and returns it.
    Returns a completion message if all tasks are done.

    Returns the task dictionary with structure:
    {
        "id": int,
        "name": str,
        "description": str,
        "output_key": str (optional),
        "status": str
    }
    """
    logger.info("📋 Tool called: get_next_task")

    # Check if there's already a task in progress
    for task in todo_list:
        if task["status"] == "in_progress":
            task_name = task.get('name', 'Unknown task')
            logger.info(f"✅ Resuming task: {task['id']} - {task_name[:50]}")
            return task

    # Find the next pending task
    for task in todo_list:
        if task["status"] == "pending":
            task["status"] = "in_progress"
            task_name = task.get('name', 'Unknown task')
            logger.info(f"✅ Started task: {task['id']} - {task_name[:50]}")
            return task

    # All tasks completed
    logger.info("✅ All tasks completed!")
    result = {
        "all_complete": True,
        "message": "All tasks have been completed successfully."
    }
    logger.info(f"📤 Tool output: {result}")
    return result


@tool
def update_task_status(task_id: int, status: str) -> dict:
    """Update the status of a task.

    Args:
        task_id: The ID of the task to update
        status: New status - must be 'pending', 'in_progress', or 'completed'

    Returns success confirmation or error message.
    """
    logger.info(f"🔄 Tool called: update_task_status(task_id={task_id}, status={status})")

    valid_statuses = ['pending', 'in_progress', 'completed']
    if status not in valid_statuses:
        result = {"success": False, "error": f"Invalid status. Must be one of: {valid_statuses}"}
        logger.info(f"📤 Tool output: {result}")
        return result

    for task in todo_list:
        if task["id"] == task_id:
            task["status"] = status
            logger.info(f"✅ Task {task_id} status updated to: {status}")
            result = {"success": True, "task": task}
            logger.info(f"📤 Tool output: {result}")
            return result

    result = {"success": False, "error": "Task not found"}
    logger.info(f"📤 Tool output: {result}")
    return result


@tool
def write_task_output(task_id: int, output: str) -> dict:
    """Write the output/result for a completed task.

    Use this to save your findings, analysis, or generated content for each task.
    The output will be stored and returned to the caller.

    Args:
        task_id: The ID of the task
        output: The detailed output. Can be plain text, JSON string, or any formatted text.

    Returns success confirmation with the saved output.
    """
    logger.info(f"📝 Tool called: write_task_output(task_id={task_id}, output_length={len(output)})")
    logger.info(f"📥 Tool input (output preview): {output[:200]}..." if len(output) > 200 else f"📥 Tool input (output): {output}")

    # Check if task_id is valid
    if task_id < 1 or (todo_list and task_id > len(todo_list)):
        max_id = len(todo_list) if todo_list else "unknown"
        result = {"success": False, "error": f"Task ID must be valid (1-{max_id})"}
        logger.info(f"📤 Tool output: {result}")
        return result

    task_outputs[task_id] = output
    logger.info(f"✅ Saved output for task {task_id} ({len(output)} characters)")

    result = {
        "success": True,
        "task_id": task_id,
        "output_length": len(output),
        "message": f"Output saved for task {task_id}"
    }
    logger.info(f"📤 Tool output: {result}")
    return result

# ==================== STATE MANAGEMENT ====================

def set_todo_state(new_todo_list, new_task_outputs):
    """Set the todo state variables for the current request"""
    global todo_list, task_outputs
    todo_list = new_todo_list
    task_outputs = new_task_outputs

def get_todo_state():
    """Get the current todo state variables"""
    return todo_list, task_outputs
