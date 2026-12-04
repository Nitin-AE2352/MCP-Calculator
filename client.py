
import asyncio
import os
import sys
import threading

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPCalculatorClient:

    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.session = None
        self.stdio_context = None
        self.session_context = None
        self.closed = False

        self.thread = threading.Thread(
            target=self._run_loop,
            daemon=True
        )
        self.thread.start()

        future = asyncio.run_coroutine_threadsafe(
            self._connect(),
            self.loop
        )

        try:
            future.result(timeout=30)
        except Exception:
            self.close()
            raise

    def _run_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    async def _connect(self):

        server_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "server.py"
        )

        params = StdioServerParameters(
            command=sys.executable,
            args=[server_path]
        )

        self.stdio_context = stdio_client(params)
        read, write = await self.stdio_context.__aenter__()

        self.session_context = ClientSession(read, write)
        self.session = await self.session_context.__aenter__()

        await self.session.initialize()

    async def _call_tool(self, tool_name, arguments):

        result = await self.session.call_tool(
            tool_name,
            arguments=arguments
        )

        if result.isError:
            error_text = "\n".join(
                item.text
                for item in result.content
                if hasattr(item, "text")
            )
            raise ValueError(error_text or "MCP calculation failed")

        for item in result.content:
            if hasattr(item, "text"):
                return float(item.text)

        raise ValueError("MCP server returned no result")

    def calculate(self, tool_name, a, b=None):

        if self.closed:
            raise RuntimeError("MCP client is closed")

        arguments = {"a": float(a)}

        if b is not None:
            arguments["b"] = float(b)

        future = asyncio.run_coroutine_threadsafe(
            self._call_tool(tool_name, arguments),
            self.loop
        )

        return future.result(timeout=30)

    async def _cleanup(self):

        if self.session_context is not None:
            await self.session_context.__aexit__(
                None, None, None
            )

        if self.stdio_context is not None:
            await self.stdio_context.__aexit__(
                None, None, None
            )

    def close(self):

        if self.closed:
            return

        self.closed = True

        try:
            if self.loop.is_running():
                future = asyncio.run_coroutine_threadsafe(
                    self._cleanup(),
                    self.loop
                )
                future.result(timeout=10)
        finally:
            if self.loop.is_running():
                self.loop.call_soon_threadsafe(
                    self.loop.stop
                )

            if threading.current_thread() != self.thread:
                self.thread.join(timeout=5)

            if not self.loop.is_running():
                self.loop.close()
