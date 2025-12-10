"""In-memory graph and run storage."""

from typing import Dict, Optional
from uuid import uuid4

from models import GraphCreateRequest, RunState


class GraphStore:
    """In-memory graph storage."""

    def __init__(self):
        self.graphs: Dict[str, GraphCreateRequest] = {}

    async def save(self, graph: GraphCreateRequest) -> str:
        """
        Save a graph definition.

        Args:
            graph: The graph definition to save

        Returns:
            The graph ID
        """
        if not hasattr(graph, 'graph_id') or not graph.graph_id:
            graph.graph_id = str(uuid4())
        self.graphs[graph.graph_id] = graph
        return graph.graph_id

    async def get(self, graph_id: str) -> Optional[GraphCreateRequest]:
        """
        Retrieve a graph definition by ID.

        Args:
            graph_id: The graph identifier

        Returns:
            The graph definition or None if not found
        """
        return self.graphs.get(graph_id)


class RunStore:
    """In-memory run storage."""

    def __init__(self):
        self.runs: Dict[str, RunState] = {}

    async def save(self, run: RunState) -> str:
        """
        Save a run's state.

        Args:
            run: The run state to save

        Returns:
            The run ID
        """
        self.runs[run.run_id] = run
        return run.run_id

    async def get(self, run_id: str) -> Optional[RunState]:
        """
        Retrieve a run by ID.

        Args:
            run_id: The run identifier

        Returns:
            The run state or None if not found
        """
        return self.runs.get(run_id)


# Global store instances
graph_store = GraphStore()
run_store = RunStore()
