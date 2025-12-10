"""Pydantic models for workflow orchestration."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class NodeConfig(BaseModel):
    """Represents a single node in the workflow."""

    node_id: str = Field(..., description="Unique identifier for this node")
    node_type: str = Field(..., description="Type of node: 'tool' or 'function'")
    tool_name: str = Field(..., description="Name/identifier of the tool to call")
    default_next: Optional[str] = Field(
        None, description="Default next node to execute after this one"
    )
    branches: Dict[str, Optional[str]] = Field(
        default_factory=dict,
        description="Conditional branching: maps condition keys to next node IDs",
    )
    max_iterations: int = Field(
        default=10, description="Maximum iterations allowed for this node (loop protection)"
    )


class GraphCreateRequest(BaseModel):
    """Simplified input for creating a new workflow graph."""

    graph_id: Optional[str] = Field(None, description="Optional graph ID, auto-generated if not provided")
    nodes: Dict[str, Dict[str, Any]] = Field(
        ..., description="Node definitions: {node_id: {tool_name, type, ...}}"
    )
    edges: List[Dict[str, Any]] = Field(
        ..., description="Edges: [{'from': node_id, 'to': node_id, 'condition': optional}]"
    )
    start_node: str = Field(..., description="Which node to start execution from")


class StepLog(BaseModel):
    """Simple execution log entry."""

    step: int = Field(..., description="Step number")
    node: str = Field(..., description="Node ID that executed")
    tool: str = Field(..., description="Tool name that ran")


class RunState(BaseModel):
    """Tracks the execution of a workflow."""

    run_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique identifier for this run")
    graph_id: str = Field(..., description="Which graph is running")
    current_node: Optional[str] = Field(None, description="Current node if paused")
    state: Dict[str, Any] = Field(default_factory=dict, description="Current shared state object")
    execution_log: List[StepLog] = Field(
        default_factory=list, description="Simple execution log"
    )
    is_finished: bool = Field(default=False, description="Whether run is finished")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    node_iteration_counts: Dict[str, int] = Field(
        default_factory=dict, description="Track how many times each node has executed"
    )


class GraphCreateResponse(BaseModel):
    """Response after creating a graph."""

    graph_id: str = Field(..., description="The created graph's ID")


class GraphRunRequest(BaseModel):
    """Request to run a graph."""

    graph_id: str = Field(..., description="ID of the graph to run")
    initial_state: Dict[str, Any] = Field(
        default_factory=dict, description="Initial state to start execution with"
    )


class GraphRunResponse(BaseModel):
    """Response after running a graph."""

    run_id: str = Field(..., description="ID of the execution run")
    final_state: Dict[str, Any] = Field(..., description="Final state after execution")
    execution_log: List[StepLog] = Field(..., description="Simple execution log")


class RunStateResponse(BaseModel):
    """Response for retrieving run state."""

    run_id: str = Field(..., description="Run ID")
    graph_id: str = Field(..., description="Graph ID")
    current_node: Optional[str] = Field(None, description="Current node if running")
    state: Dict[str, Any] = Field(..., description="Current state")
    is_finished: bool = Field(..., description="Whether run is finished")
    error_message: Optional[str] = Field(None, description="Error if failed")


class ToolRegistrationRequest(BaseModel):
    """Request to register a new tool."""

    tool_name: str = Field(..., description="Unique name for the tool")
    tool_code: str = Field(..., description="Python code for the tool function")
    description: Optional[str] = Field(None, description="Optional description of the tool")


class ToolRegistrationResponse(BaseModel):
    """Response after registering a tool."""

    tool_name: str = Field(..., description="Name of the registered tool")
    success: bool = Field(..., description="Whether registration was successful")
    message: str = Field(..., description="Success or error message")


class WebSocketMessage(BaseModel):
    """WebSocket message for streaming execution logs."""

    type: str = Field(..., description="Message type: 'step', 'state', 'error', 'complete'")
    run_id: str = Field(..., description="Run ID this message belongs to")
    timestamp: datetime = Field(default_factory=datetime.now, description="Message timestamp")
    data: Dict[str, Any] = Field(..., description="Message payload")
