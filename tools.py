"""Code review tools for workflow orchestration."""

import ast
from typing import Any, Dict, List


def extract_functions_tool(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract and identify functions from source code.

    Args:
        state: Must contain 'source_code' key with the code to analyze

    Returns:
        Modified state with 'functions' list containing function metadata
    """
    source_code = state.get("source_code", "")
    if not source_code:
        state["error"] = "No source_code provided"
        return state

    functions = []
    try:
        tree = ast.parse(source_code)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # Count lines
                start_line = node.lineno
                end_line = node.end_lineno if hasattr(node, "end_lineno") else start_line
                line_count = end_line - start_line + 1

                # Count arguments
                arg_count = len(node.args.args)

                # Basic complexity indicators
                has_nested_functions = any(
                    isinstance(n, ast.FunctionDef) for n in ast.walk(node)
                )
                has_loops = any(
                    isinstance(n, (ast.For, ast.While)) for n in ast.walk(node)
                )
                has_conditionals = any(
                    isinstance(n, (ast.If, ast.IfExp)) for n in ast.walk(node)
                )

                functions.append(
                    {
                        "name": node.name,
                        "line_start": start_line,
                        "line_end": end_line,
                        "line_count": line_count,
                        "arg_count": arg_count,
                        "has_nested_functions": has_nested_functions,
                        "has_loops": has_loops,
                        "has_conditionals": has_conditionals,
                    }
                )
    except SyntaxError as e:
        state["error"] = f"Syntax error in source code: {e}"
        return state

    state["functions"] = functions
    state["functions_extracted"] = True
    return state


def check_complexity_tool(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyze complexity of extracted functions.

    Args:
        state: Must contain 'functions' list from extract_functions_tool

    Returns:
        Modified state with 'complexity_scores' dict
    """
    functions = state.get("functions", [])
    if not functions:
        state["error"] = "No functions found. Run extract_functions first."
        return state

    complexity_scores = {}
    for func in functions:
        score = 0
        complexity_level = "simple"

        # Base score from line count
        if func["line_count"] > 50:
            score += 30
        elif func["line_count"] > 30:
            score += 15
        elif func["line_count"] > 15:
            score += 5

        # Add score for arguments
        if func["arg_count"] > 5:
            score += 20
        elif func["arg_count"] > 3:
            score += 10

        # Add score for nested functions
        if func["has_nested_functions"]:
            score += 25

        # Add score for loops
        if func["has_loops"]:
            score += 10

        # Add score for conditionals
        if func["has_conditionals"]:
            score += 5

        # Determine complexity level
        if score >= 50:
            complexity_level = "complex"
        elif score >= 25:
            complexity_level = "moderate"
        else:
            complexity_level = "simple"

        complexity_scores[func["name"]] = {
            "score": score,
            "level": complexity_level,
            "line_count": func["line_count"],
            "arg_count": func["arg_count"],
        }

    state["complexity_scores"] = complexity_scores
    state["complexity_checked"] = True
    return state


def detect_issues_tool(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Identify basic code issues.

    Args:
        state: Must contain 'functions' and optionally 'source_code'

    Returns:
        Modified state with 'detected_issues' list
    """
    functions = state.get("functions", [])
    source_code = state.get("source_code", "")
    complexity_scores = state.get("complexity_scores", {})

    if not functions:
        state["error"] = "No functions found. Run extract_functions first."
        return state

    detected_issues = []

    for func in functions:
        func_name = func["name"]
        complexity = complexity_scores.get(func_name, {})

        # Check for long functions
        if func["line_count"] > 50:
            detected_issues.append(
                {
                    "type": "long_function",
                    "function": func_name,
                    "severity": "high",
                    "description": f"Function '{func_name}' is {func['line_count']} lines long. Consider breaking it into smaller functions.",
                    "line_start": func["line_start"],
                }
            )

        # Check for too many arguments
        if func["arg_count"] > 5:
            detected_issues.append(
                {
                    "type": "too_many_arguments",
                    "function": func_name,
                    "severity": "medium",
                    "description": f"Function '{func_name}' has {func['arg_count']} arguments. Consider using a data structure or configuration object.",
                    "line_start": func["line_start"],
                }
            )

        # Check for complex functions
        if complexity.get("level") == "complex":
            detected_issues.append(
                {
                    "type": "high_complexity",
                    "function": func_name,
                    "severity": "high",
                    "description": f"Function '{func_name}' has high complexity (score: {complexity.get('score', 0)}). Consider refactoring.",
                    "line_start": func["line_start"],
                }
            )

        # Check for nested functions (can indicate complexity)
        if func["has_nested_functions"]:
            detected_issues.append(
                {
                    "type": "nested_functions",
                    "function": func_name,
                    "severity": "low",
                    "description": f"Function '{func_name}' contains nested functions. This can reduce readability.",
                    "line_start": func["line_start"],
                }
            )

        # Check for naming issues (simple heuristic)
        if func_name.startswith("_"):
            detected_issues.append(
                {
                    "type": "naming_convention",
                    "function": func_name,
                    "severity": "low",
                    "description": f"Function '{func_name}' uses underscore prefix. Ensure this is intentional (private function).",
                    "line_start": func["line_start"],
                }
            )

    # Check for repeated code patterns (simple check)
    if len(functions) > 1:
        function_names = [f["name"] for f in functions]
        if len(function_names) != len(set(function_names)):
            detected_issues.append(
                {
                    "type": "duplicate_names",
                    "function": "multiple",
                    "severity": "high",
                    "description": "Duplicate function names detected. This will cause errors.",
                }
            )

    state["detected_issues"] = detected_issues
    state["issues_detected"] = True
    return state


def suggest_improvements_tool(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate improvement suggestions.

    Args:
        state: Must contain 'detected_issues' and 'complexity_scores'

    Returns:
        Modified state with 'improvements' list and 'quality_score'
    """
    detected_issues = state.get("detected_issues", [])
    complexity_scores = state.get("complexity_scores", {})
    functions = state.get("functions", [])

    if not detected_issues:
        state["error"] = "No issues found. Run detect_issues first."
        return state

    improvements = []

    for issue in detected_issues:
        func_name = issue["function"]
        issue_type = issue["type"]

        if issue_type == "long_function":
            improvements.append(
                {
                    "function": func_name,
                    "issue_type": issue_type,
                    "suggestion": f"Break '{func_name}' into smaller, focused functions. Extract logical blocks into separate functions with descriptive names.",
                    "priority": "high",
                }
            )

        elif issue_type == "too_many_arguments":
            improvements.append(
                {
                    "function": func_name,
                    "issue_type": issue_type,
                    "suggestion": f"Refactor '{func_name}' to accept a configuration object or data class instead of multiple arguments.",
                    "priority": "medium",
                }
            )

        elif issue_type == "high_complexity":
            improvements.append(
                {
                    "function": func_name,
                    "issue_type": issue_type,
                    "suggestion": f"Refactor '{func_name}' to reduce complexity. Consider extracting conditional logic into separate functions, using early returns, or applying design patterns.",
                    "priority": "high",
                }
            )

        elif issue_type == "nested_functions":
            improvements.append(
                {
                    "function": func_name,
                    "issue_type": issue_type,
                    "suggestion": f"Consider extracting nested functions in '{func_name}' to module level or a separate class if they're reusable.",
                    "priority": "low",
                }
            )

        elif issue_type == "naming_convention":
            improvements.append(
                {
                    "function": func_name,
                    "issue_type": issue_type,
                    "suggestion": f"Review naming convention for '{func_name}'. Ensure it follows project standards.",
                    "priority": "low",
                }
            )

    # Calculate quality score (0-100)
    # Start with 100 and deduct points for issues
    quality_score = 100
    high_severity_count = sum(1 for i in detected_issues if i["severity"] == "high")
    medium_severity_count = sum(1 for i in detected_issues if i["severity"] == "medium")
    low_severity_count = sum(1 for i in detected_issues if i["severity"] == "low")

    quality_score -= high_severity_count * 15
    quality_score -= medium_severity_count * 8
    quality_score -= low_severity_count * 3

    # Bonus for having functions (at least code exists)
    if functions:
        quality_score = max(0, min(100, quality_score + 5))

    # Ensure score is in valid range
    quality_score = max(0, min(100, quality_score))

    state["improvements"] = improvements
    state["quality_score"] = quality_score
    state["improvements_suggested"] = True
    return state


def register_default_tools(registry) -> None:
    """Register all default code review tools into the registry."""
    from graphs import check_quality_threshold_tool

    registry.register("extract_functions", extract_functions_tool)
    registry.register("check_complexity", check_complexity_tool)
    registry.register("detect_issues", detect_issues_tool)
    registry.register("suggest_improvements", suggest_improvements_tool)
    registry.register("check_quality_threshold", check_quality_threshold_tool)

