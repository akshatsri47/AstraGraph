"""Tool registry system for managing workflow tools."""

import asyncio
import inspect
import types
from typing import Any, Callable, Dict, Optional, Union


class ToolNotFoundError(Exception):
    """Raised when a tool is not found in the registry."""

    pass


class ToolRegistry:
    """Central place to store and retrieve tools."""

    def __init__(self):
        self._tools: Dict[str, Callable] = {}

    def register(self, name: str, tool: Callable) -> None:
        """
        Register a new tool with a name.

        Args:
            name: Unique identifier for the tool
            tool: The tool function (can be sync or async)
        """
        if not callable(tool):
            raise ValueError(f"Tool '{name}' must be callable")
        self._tools[name] = tool

    def get(self, name: str) -> Callable:
        """
        Retrieve a tool by name.

        Args:
            name: The tool identifier

        Returns:
            The tool function

        Raises:
            ToolNotFoundError: If tool is not registered
        """
        if name not in self._tools:
            raise ToolNotFoundError(f"Tool '{name}' not found in registry")
        return self._tools[name]

    def is_async(self, name: str) -> bool:
        """
        Check if a tool is async.

        Args:
            name: The tool identifier

        Returns:
            True if the tool is async, False otherwise
        """
        tool = self.get(name)
        return inspect.iscoroutinefunction(tool)

    async def execute(self, name: str, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a tool with the given state.

        Args:
            name: The tool identifier
            state: The current state dictionary

        Returns:
            The modified state dictionary
        """
        tool = self.get(name)
        if self.is_async(name):
            return await tool(state)
        else:
            return tool(state)

    def list_tools(self) -> list[str]:
        """List all registered tool names."""
        return list(self._tools.keys())

    def register_from_code(self, name: str, code: str) -> None:
        """
        Register a tool from Python code string.

        Args:
            name: Unique identifier for the tool
            code: Python code defining the tool function

        Raises:
            ValueError: If code is invalid or doesn't define a callable
            SyntaxError: If code has syntax errors
        """
        # Create a namespace for executing the code
        namespace = {"Dict": Dict, "Any": Any}
        
        try:
            # Execute the code in the namespace
            exec(code, namespace)
        except SyntaxError as e:
            raise SyntaxError(f"Syntax error in tool code: {e}")
        except Exception as e:
            raise ValueError(f"Error executing tool code: {e}")
        
        # Find the function in the namespace
        # Look for functions defined in the code (exclude builtins and imports)
        functions = []
        for obj in namespace.values():
            if (callable(obj) and not isinstance(obj, type) and hasattr(obj, "__name__")
                and not obj.__name__.startswith('__')):
                # Check if it's a user-defined function (not a builtin or import)
                if hasattr(obj, '__code__') and obj.__code__.co_filename == '<string>':
                    functions.append(obj)
        
        if not functions:
            raise ValueError("No callable function found in the provided code")
        
        # Use the first function found (or the one matching the name)
        tool_func = None
        for func in functions:
            if func.__name__ == name or len(functions) == 1:
                tool_func = func
                break
        
        if not tool_func:
            tool_func = functions[0]
        
        # Register the tool
        self.register(name, tool_func)


# Global registry instance
tool_registry = ToolRegistry()

