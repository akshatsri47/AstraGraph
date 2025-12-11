"""FastAPI application for workflow orchestration."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from engine import graph_engine
from models import (
    GraphCreateRequest,
    GraphCreateResponse,
    GraphRunRequest,
    GraphRunResponse,
    RunStateResponse,
    ToolRegistrationRequest,
    ToolRegistrationResponse,
)
from stores import graph_store
from tools import register_default_tools
from registry import tool_registry
from websocket_manager import connection_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events."""
    # Startup
    register_default_tools(tool_registry)
    yield
    # Shutdown (nothing to clean up for in-memory storage)

# Ensure tools are registered immediately for testing
register_default_tools(tool_registry)


app = FastAPI(
    title=settings.api_title,
    description=settings.api_description,
    version=settings.api_version,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Workflow Orchestration Engine",
        "version": settings.api_version,
        "endpoints": {
            "create_graph": "POST /graph/create",
            "run_graph": "POST /graph/run",
            "get_run_state": "GET /graph/state/{run_id}",
            "register_tool": "POST /tools/register",
            "list_tools": "GET /tools",
            "websocket_stream": "WS /graph/stream/{run_id}",
        },
    }


@app.post("/graph/create", response_model=GraphCreateResponse)
async def create_graph(request: GraphCreateRequest):
    """
    Create a new workflow graph.
    
    Input format:
    {
        "nodes": {
            "node1": {"tool_name": "extract_functions", "type": "tool"},
            "node2": {"tool_name": "check_complexity", "type": "tool"}
        },
        "edges": [
            {"from": "node1", "to": "node2"},
            {"from": "node2", "to": "node3", "condition": "high_quality"}
        ],
        "start_node": "node1"
    }
    """
    # Validate that start_node exists in nodes
    if request.start_node not in request.nodes:
        raise HTTPException(
            status_code=400,
            detail=f"Start node '{request.start_node}' not found in nodes",
        )

    # Validate that all referenced nodes in edges exist
    all_node_ids = set(request.nodes.keys())
    for edge in request.edges:
        from_node = edge.get("from")
        to_node = edge.get("to")
        if from_node and from_node not in all_node_ids:
            raise HTTPException(
                status_code=400,
                detail=f"Edge references non-existent node '{from_node}'",
            )
        if to_node and to_node not in all_node_ids:
            raise HTTPException(
                status_code=400,
                detail=f"Edge references non-existent node '{to_node}'",
            )

    try:
        # Generate graph_id if not provided
        if not request.graph_id:
            from uuid import uuid4
            request.graph_id = str(uuid4())
        
        await graph_store.save(request)
        return GraphCreateResponse(graph_id=request.graph_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create graph: {str(e)}")


@app.post("/graph/run", response_model=GraphRunResponse)
async def run_graph(request: GraphRunRequest):
    """
    Execute a workflow graph.
    
    Input:
    {
        "graph_id": "uuid-here",
        "initial_state": {"source_code": "def test(): pass"}
    }
    """
    try:
        run = await graph_engine.run_graph(
            graph_id=request.graph_id,
            initial_state=request.initial_state,
        )

        return GraphRunResponse(
            run_id=run.run_id,
            final_state=run.state,
            execution_log=run.execution_log,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to run graph: {str(e)}")


@app.get("/graph/state/{run_id}", response_model=RunStateResponse)
async def get_run_state(run_id: str):
    """
    Retrieve current state of a run.
    """
    from stores import run_store

    run = await run_store.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")

    return RunStateResponse(
        run_id=run.run_id,
        graph_id=run.graph_id,
        current_node=run.current_node,
        state=run.state,
        is_finished=run.is_finished,
        error_message=run.error_message,
    )


@app.get("/tools")
async def list_tools():
    """List all registered tools."""
    return {"tools": tool_registry.list_tools()}


@app.post("/tools/register", response_model=ToolRegistrationResponse)
async def register_tool(request: ToolRegistrationRequest):
    """
    Register a new tool from Python code.
    
    Input:
    {
        "tool_name": "my_custom_tool",
        "tool_code": "def my_custom_tool(state):\n    state['custom'] = True\n    return state",
        "description": "A custom tool that adds a flag to state"
    }
    """
    try:
        tool_registry.register_from_code(request.tool_name, request.tool_code)
        return ToolRegistrationResponse(
            tool_name=request.tool_name,
            success=True,
            message=f"Tool '{request.tool_name}' registered successfully"
        )
    except SyntaxError as e:
        raise HTTPException(status_code=400, detail=f"Syntax error in tool code: {str(e)}")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to register tool: {str(e)}")


@app.websocket("/graph/stream/{run_id}")
async def websocket_endpoint(websocket: WebSocket, run_id: str):
    """
    WebSocket endpoint for streaming execution logs.
    
    Clients can connect to this endpoint to receive real-time updates
    about graph execution progress.
    """
    await connection_manager.connect(websocket, run_id)
    try:
        # Send initial connection message
        await websocket.send_text(f'{{"type": "connected", "run_id": "{run_id}", "message": "Connected to execution stream"}}')
        
        # Keep connection alive and handle any incoming messages
        while True:
            try:
                # Wait for any message from client (ping/pong, etc.)
                await websocket.receive_text()
            except WebSocketDisconnect:
                break
    except WebSocketDisconnect:
        pass
    finally:
        connection_manager.disconnect(websocket, run_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
