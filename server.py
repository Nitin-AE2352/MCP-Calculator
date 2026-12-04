
from mcp.server.fastmcp import FastMCP

# MCP Server
mcp = FastMCP("Standard Calculator")


@mcp.tool()
def add(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b


@mcp.tool()
def subtract(a: float, b: float) -> float:
    """Subtract second number from first number."""
    return a - b


@mcp.tool()
def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b


@mcp.tool()
def divide(a: float, b: float) -> float:
    """Divide first number by second number."""
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b


@mcp.tool()
def percentage(a: float) -> float:
    """Return one percent fraction of a number."""
    return a / 100


if __name__ == "__main__":
    # STDIO transport
    mcp.run(transport="stdio")
