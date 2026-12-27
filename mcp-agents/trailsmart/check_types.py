"""Check MCP types API and NPSClient capabilities."""

import inspect

from mcp import types
from mcp.server import Server

# Check Tool constructor
sig = inspect.signature(types.Tool.__init__)
print("Tool.__init__ params:")
for name, param in sig.parameters.items():
    if name == "self":
        continue
    print(
        f"  {name}: {'REQUIRED' if param.default is inspect.Parameter.empty else f'default={param.default}'}"
    )

# Check Server decorators
srv = Server("test")
attrs = [m for m in dir(type(srv)) if "tool" in m.lower() or "prompt" in m.lower()]
print("\nServer tool/prompt attrs:", attrs)
