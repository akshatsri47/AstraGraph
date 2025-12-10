"""Core workflow execution engine."""

from typing import Any, Dict, Optional

from models import GraphCreateRequest, NodeConfig, RunState, StepLog
from registry import ToolNotFoundError, tool_registry
from stores import graph_store, run_store


def convert_graph_request_to_internal(request: GraphCreateRequest) -> Dict[str, NodeConfig]:
    """
    Convert simplified graph request to internal NodeConfig format.
    
    """
    # Build node configs from nodes dict
    node_configs = {}
    for node_id, node_data in request.nodes.items():
        # Extract tool_name and type
        tool_name = node_data.get("tool_name") or node_data.get("tool", "")
        node_type = node_data.get("type", "tool")
        
        # Build edges map from edges list
        default_next = None
        branches = {}
        
        for edge in request.edges:
            if edge.get("from") == node_id:
                to_node = edge.get("to")
                condition = edge.get("condition")
                if condition:
                    branches[condition] = to_node if to_node else None
                elif default_next is None:  # Only set if not already set
                    default_next = to_node if to_node else None
        
        node_configs[node_id] = NodeConfig(
            node_id=node_id,
            node_type=node_type,
            tool_name=tool_name,
            default_next=default_next,
            branches=branches,
            max_iterations=node_data.get("max_iterations", 10),
        )
    
    return node_configs


class GraphEngine:
    """The core execution logic for workflows."""

    def __init__(self):
        self.graph_store = graph_store
        self.run_store = run_store
        self.registry = tool_registry

    async def run_graph(
        self, graph_id: str, initial_state: Dict[str, Any], max_steps: int = 100
    ) -> RunState:
        """
        Execute an entire workflow.

        Args:
            graph_id: The graph to execute
            initial_state: Initial state to start with
            max_steps: Maximum number of steps to execute

        Returns:
            The final RunState after execution
        """
        # Load the graph definition
        graph = await self.graph_store.get(graph_id)
        if not graph:
            raise ValueError(f"Graph '{graph_id}' not found")

        # Convert to internal format
        nodes = convert_graph_request_to_internal(graph)
        
        # Validate start node exists
        if graph.start_node not in nodes:
            raise ValueError(f"Start node '{graph.start_node}' not found in graph nodes")

        # Initialize state
        state = initial_state.copy()

        # Create a RunState object
        run = RunState(
            graph_id=graph_id,
            current_node=graph.start_node,
            state=state,
        )

        # Save initial run state
        await self.run_store.save(run)

        # Import WebSocket manager for broadcasting
        websocket_manager = None
        try:
            from websocket_manager import connection_manager
            websocket_manager = connection_manager
        except ImportError:
            # WebSocket manager not available, continue without broadcasting
            pass

        step_number = 0
        current_node_id = graph.start_node

        # Loop while there's a current node and we haven't hit max steps
        while current_node_id and step_number < max_steps:
            try:
                # Load the current node's config
                node_config = nodes[current_node_id]

                # Check loop protection
                iteration_count = run.node_iteration_counts.get(current_node_id, 0)
                if iteration_count >= node_config.max_iterations:
                    run.error_message = (
                        f"Node '{current_node_id}' exceeded max iterations "
                        f"({node_config.max_iterations})"
                    )
                    run.is_finished = True
                    break

                # Increment iteration count
                run.node_iteration_counts[current_node_id] = iteration_count + 1

                # Look up the tool in the registry
                try:
                    tool = self.registry.get(node_config.tool_name)
                except ToolNotFoundError as e:
                    run.error_message = str(e)
                    run.is_finished = True
                    break

                # Execute the tool
                try:
                    if self.registry.is_async(node_config.tool_name):
                        state = await self.registry.execute(node_config.tool_name, state)
                    else:
                        state = await self.registry.execute(node_config.tool_name, state)
                except Exception as e:
                    run.error_message = f"Error executing tool '{node_config.tool_name}': {str(e)}"
                    run.is_finished = True
                    break

                # Update the state
                run.state = state

                # Create a simple StepLog entry
                step_number += 1
                step_log = StepLog(
                    step=step_number,
                    node=current_node_id,
                    tool=node_config.tool_name,
                )
                run.execution_log.append(step_log)

                # Broadcast step execution via WebSocket
                if websocket_manager:
                    await websocket_manager.broadcast_step(
                        run.run_id, step_number, current_node_id, node_config.tool_name
                    )

                # Determine next node
                next_node_id = None

                # Check if state has a "route" flag for branching
                if "route" in state and state["route"] in node_config.branches:
                    next_node_id = node_config.branches[state["route"]]
                elif node_config.default_next:
                    next_node_id = node_config.default_next

                # Check if we should stop
                if state.get("stop_execution", False):
                    run.is_finished = True
                    current_node_id = None
                else:
                    current_node_id = next_node_id
                    run.current_node = current_node_id

                # Save updated RunState
                await self.run_store.save(run)

                # Broadcast state update via WebSocket
                if websocket_manager:
                    await websocket_manager.broadcast_state_update(run.run_id, run.state)

            except Exception as e:
                run.error_message = f"Unexpected error: {str(e)}"
                run.is_finished = True
                # Broadcast error via WebSocket
                if websocket_manager:
                    await websocket_manager.broadcast_error(run.run_id, run.error_message)
                break

        # Mark run as finished if we exited the loop
        if not run.is_finished:
            if step_number >= max_steps:
                run.error_message = f"Execution stopped: maximum steps ({max_steps}) reached"
            run.is_finished = True
            run.current_node = None

        # Final save
        await self.run_store.save(run)

        # Broadcast completion via WebSocket
        if websocket_manager:
            await websocket_manager.broadcast_completion(run.run_id, run.state)

        return run


# Global engine instance
graph_engine = GraphEngine()
