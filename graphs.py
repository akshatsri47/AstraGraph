"""Example graph definitions."""

from typing import Any, Dict

from models import GraphCreateRequest


def create_code_review_graph() -> GraphCreateRequest:
    """
    Create the Code Review workflow graph in simplified format.

    The workflow:
    1. Extract functions from provided source code
    2. Check complexity of each function
    3. Detect basic issues in the code
    4. Suggest improvements
    5. Loop back to check if quality_score >= threshold
    6. Stop when quality target is met or max iterations reached
    """
    nodes = {
        "extract_functions": {
            "tool_name": "extract_functions",
            "type": "tool",
            "max_iterations": 1,
        },
        "check_complexity": {
            "tool_name": "check_complexity",
            "type": "tool",
            "max_iterations": 1,
        },
        "detect_issues": {
            "tool_name": "detect_issues",
            "type": "tool",
            "max_iterations": 10,  # Allow looping back here
        },
        "suggest_improvements": {
            "tool_name": "suggest_improvements",
            "type": "tool",
            "max_iterations": 1,
        },
        "check_quality": {
            "tool_name": "check_quality_threshold",
            "type": "function",
            "max_iterations": 10,
        },
    }

    edges = [
        {"from": "extract_functions", "to": "check_complexity"},
        {"from": "check_complexity", "to": "detect_issues"},
        {"from": "detect_issues", "to": "suggest_improvements"},
        {"from": "suggest_improvements", "to": "check_quality"},
        {"from": "check_quality", "to": "detect_issues", "condition": "retry"},
        {"from": "check_quality", "to": None, "condition": "done"},
    ]

    return GraphCreateRequest(
        nodes=nodes,
        edges=edges,
        start_node="extract_functions",
    )


# We need a special function to check quality threshold
# This will be registered as a tool that sets the route
def check_quality_threshold_tool(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check if quality score meets threshold and set route for branching.

    Args:
        state: Must contain 'quality_score' and optionally 'quality_threshold'

    Returns:
        Modified state with 'route' set to 'retry' or 'done'
    """
    quality_score = state.get("quality_score", 0)
    quality_threshold = state.get("quality_threshold", 80)
    max_iterations = state.get("max_quality_iterations", 5)
    current_iteration = state.get("quality_check_iteration", 0) + 1

    state["quality_check_iteration"] = current_iteration

    if quality_score >= quality_threshold:
        state["route"] = "done"
        state["stop_execution"] = True
        state["quality_target_met"] = True
    elif current_iteration >= max_iterations:
        state["route"] = "done"
        state["stop_execution"] = True
        state["quality_target_met"] = False
        state["max_iterations_reached"] = True
    else:
        state["route"] = "retry"
        state["quality_target_met"] = False

    return state
