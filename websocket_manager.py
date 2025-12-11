"""WebSocket connection manager for streaming execution logs."""

import json
from typing import Dict, List
from fastapi import WebSocket
from models import WebSocketMessage


class ConnectionManager:
    """Manages WebSocket connections for streaming execution logs."""

    def __init__(self):
        # Store active connections by run_id
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, run_id: str):
        """Accept a WebSocket connection and associate it with a run_id."""
        await websocket.accept()
        if run_id not in self.active_connections:
            self.active_connections[run_id] = []
        self.active_connections[run_id].append(websocket)

    def disconnect(self, websocket: WebSocket, run_id: str):
        """Remove a WebSocket connection."""
        if run_id in self.active_connections:
            if websocket in self.active_connections[run_id]:
                self.active_connections[run_id].remove(websocket)
            if not self.active_connections[run_id]:
                del self.active_connections[run_id]

    async def send_message(self, run_id: str, message: WebSocketMessage):
        """Send a message to all connections for a specific run_id."""
        if run_id in self.active_connections:
            message_json = message.model_dump_json()
            disconnected = []
            
            for connection in self.active_connections[run_id]:
                try:
                    await connection.send_text(message_json)
                except Exception:
                    # Connection is broken, mark for removal
                    disconnected.append(connection)
            
            # Remove broken connections
            for connection in disconnected:
                self.disconnect(connection, run_id)

    async def broadcast_step(self, run_id: str, step_number: int, node_id: str, tool_name: str):
        """Broadcast a step execution message."""
        message = WebSocketMessage(
            type="step",
            run_id=run_id,
            data={
                "step": step_number,
                "node": node_id,
                "tool": tool_name,
                "message": f"Executing step {step_number}: {tool_name} on node {node_id}"
            }
        )
        await self.send_message(run_id, message)

    async def broadcast_state_update(self, run_id: str, state: dict):
        """Broadcast a state update message."""
        message = WebSocketMessage(
            type="state",
            run_id=run_id,
            data={
                "state": state,
                "message": "State updated"
            }
        )
        await self.send_message(run_id, message)

    async def broadcast_error(self, run_id: str, error_message: str):
        """Broadcast an error message."""
        message = WebSocketMessage(
            type="error",
            run_id=run_id,
            data={
                "error": error_message,
                "message": f"Execution error: {error_message}"
            }
        )
        await self.send_message(run_id, message)

    async def broadcast_completion(self, run_id: str, final_state: dict):
        """Broadcast execution completion."""
        message = WebSocketMessage(
            type="complete",
            run_id=run_id,
            data={
                "final_state": final_state,
                "message": "Execution completed"
            }
        )
        await self.send_message(run_id, message)


# Global connection manager instance
connection_manager = ConnectionManager()