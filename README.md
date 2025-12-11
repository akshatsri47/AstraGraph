# AstraGraph - Workflow Orchestration Engine

A flexible, FastAPI-based workflow orchestration engine that enables dynamic execution of tool-based workflows with real-time monitoring via WebSockets.

## How to Run

### Prerequisites
- Python 3.13+
- uv package manager (recommended) or pip

### Installation & Setup

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Activate virtual environment:**
   ```bash
   source .venv/bin/activate  # Linux/Mac
   # or
   .venv\Scripts\activate     # Windows
   ```

3. **Start the server:**
   ```bash
   python main.py
   # or
  uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

4. **Access the API:**
   - API Documentation: http://localhost:8000/docs
   - Root endpoint: http://localhost:8000/

## What the Workflow Engine Supports

### Core Features

- **Dynamic Graph Creation**: Define workflows as nodes and edges with conditional branching
- **Tool Registry**: Register custom tools from Python code at runtime
- **Real-time Monitoring**: WebSocket streaming of execution progress and state updates
- **Loop Protection**: Configurable max iterations per node to prevent infinite loops
- **State Management**: Persistent state tracking across workflow execution
- **Error Handling**: Comprehensive error reporting and graceful failure handling

### Built-in Code Review Tools

The engine includes a complete code review workflow with these tools:

- `extract_functions`: Parse Python code and extract function metadata
- `check_complexity`: Analyze function complexity using multiple metrics
- `detect_issues`: Identify code quality issues (long functions, too many args, etc.)
- `suggest_improvements`: Generate actionable improvement recommendations
- `check_quality_threshold`: Quality gate with configurable thresholds

### API Endpoints

- `POST /graph/create` - Create new workflow graphs
- `POST /graph/run` - Execute workflows with initial state
- `GET /graph/state/{run_id}` - Check execution status
- `POST /tools/register` - Register custom tools from code
- `GET /tools` - List all available tools
- `WS /graph/stream/{run_id}` - Real-time execution streaming

### Workflow Definition Format

```json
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
```

### Key Capabilities

- **Conditional Branching**: Route execution based on state conditions
- **Tool Composition**: Chain tools together in complex workflows
- **State Persistence**: Maintain execution state across API calls
- **Custom Tool Registration**: Add new tools without redeploying
- **WebSocket Integration**: Real-time progress monitoring
- **Quality Gates**: Built-in quality checking with configurable thresholds

## What I Would Improve With More Time

### Architecture & Performance

1. **Persistent Storage**: Replace in-memory stores with database backends (PostgreSQL/Redis)
2. **Horizontal Scaling**: Add support for distributed execution across multiple workers
3. **Caching Layer**: Implement intelligent caching for tool results and graph definitions
4. **Resource Management**: Add memory and CPU limits per workflow execution

### Advanced Workflow Features

1. **Parallel Execution**: Support for concurrent node execution within workflows
2. **Sub-workflows**: Enable nested workflow calls and composition
3. **Scheduling**: Built-in cron-like scheduling for recurring workflows
4. **Rollback/Retry**: Sophisticated error recovery with automatic retries and rollback mechanisms

### Developer Experience

1. **Visual Graph Editor**: Web-based drag-and-drop workflow designer
2. **Workflow Templates**: Pre-built templates for common use cases
3. **Enhanced Debugging**: Step-through debugging with breakpoints and variable inspection
4. **Metrics Dashboard**: Comprehensive monitoring with execution analytics

### Security & Governance

1. **Authentication/Authorization**: Role-based access control for workflows and tools
2. **Code Sandboxing**: Secure execution environment for custom tools
3. **Audit Logging**: Complete audit trail of all workflow executions
4. **Resource Quotas**: Per-user/team resource limits and usage tracking

### Integration & Extensibility

1. **Plugin System**: Formal plugin architecture for extending functionality
2. **External Integrations**: Native connectors for Git, CI/CD, cloud services
3. **Event System**: Webhook support for external system notifications
4. **API Versioning**: Proper API versioning strategy for backward compatibility

### Code Quality Tools

1. **Language Support**: Extend beyond Python to support JavaScript, Java, Go, etc.
2. **Advanced Analysis**: Integration with static analysis tools (SonarQube, CodeClimate)
3. **Security Scanning**: Built-in security vulnerability detection
4. **Performance Profiling**: Code performance analysis and optimization suggestions

## What Can Be Improved

### Current Limitations

1. **In-Memory Storage**: All data is lost on server restart - needs persistent database
2. **Single-Node Execution**: No support for parallel execution of workflow nodes
3. **Basic Error Recovery**: Limited retry mechanisms and no rollback capabilities
4. **Manual Tool Registration**: No automated discovery or validation of tool dependencies
5. **Simple State Management**: State is a flat dictionary without schema validation
6. **No Authentication**: API endpoints are completely open without access control
7. **Limited Monitoring**: Basic execution logs without performance metrics or analytics
8. **Code Review Only**: Built-in tools are Python-specific and limited in scope

### Near-Term Improvements

1. **Database Integration**: Add PostgreSQL/SQLite support for persistent storage
2. **Input Validation**: Stronger validation for workflow definitions and tool parameters
3. **Error Handling**: Better error messages and recovery strategies
4. **Tool Versioning**: Support for multiple versions of the same tool
5. **Configuration Management**: Environment-based configuration for different deployments
6. **Testing Coverage**: Comprehensive test suite for all components
7. **Documentation**: API documentation and workflow examples
8. **Performance Optimization**: Caching and query optimization

### Long-Term Vision

1. **Visual Workflow Designer**: Web-based drag-and-drop interface for creating workflows
2. **Multi-Language Support**: Extend code analysis beyond Python to JavaScript, Java, etc.
3. **Distributed Execution**: Scale across multiple workers for high-throughput processing
4. **Advanced Analytics**: Workflow performance insights and optimization recommendations
5. **Enterprise Features**: RBAC, audit logging, resource quotas, and compliance reporting
6. **Integration Ecosystem**: Connectors for popular development tools and platforms

The current implementation provides a solid foundation that can evolve into a comprehensive workflow orchestration platform.