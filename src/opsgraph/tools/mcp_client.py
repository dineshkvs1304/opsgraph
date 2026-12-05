"""Real MCP Client communicating with the OpsGraph MCP server over stdio."""

import json
import os
import sys
import time
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from opsgraph.api.schemas import ToolCallRecord
from opsgraph.tools.retry import ToolExecutionError, run_with_retry


class OpsGraphMCPClient:
    """Client for discovering and invoking OpsGraph MCP server tools over stdio."""

    def __init__(
        self,
        *,
        database_url: str | None = None,
        timeout_seconds: float = 15.0,
        max_attempts: int = 2,
    ) -> None:
        self._database_url = database_url
        self._timeout_seconds = timeout_seconds
        self._max_attempts = max_attempts

    def _build_server_params(self) -> StdioServerParameters:
        env = os.environ.copy()
        if self._database_url:
            env["OPSGRAPH_DATABASE_URL"] = self._database_url
        return StdioServerParameters(
            command=sys.executable,
            args=["-m", "opsgraph.tools.mcp_server"],
            env=env,
        )

    async def list_tools(self) -> list[dict[str, Any]]:
        """Discover all tools exposed by the MCP server."""
        server_params = self._build_server_params()
        async with (
            stdio_client(server_params) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            await session.initialize()
            response = await session.list_tools()
            return [
                {
                    "name": tool.name,
                    "description": tool.description or "",
                    "input_schema": tool.inputSchema,
                }
                for tool in response.tools
            ]

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> ToolCallRecord:
        """Invoke a single MCP tool with bounded retries and timing."""
        args = arguments or {}
        start = time.perf_counter()

        async def _invoke() -> dict[str, Any]:
            server_params = self._build_server_params()
            async with (
                stdio_client(server_params) as (read_stream, write_stream),
                ClientSession(read_stream, write_stream) as session,
            ):
                await session.initialize()
                result = await session.call_tool(tool_name, arguments=args)
                if result.isError:
                    raise RuntimeError(f"MCP tool '{tool_name}' returned an error.")
                return self._parse_tool_result(result.content)

        try:
            parsed, attempts = await run_with_retry(
                _invoke,
                max_attempts=self._max_attempts,
                timeout_seconds=self._timeout_seconds,
            )
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            return ToolCallRecord(
                tool_name=tool_name,
                arguments=args,
                success=True,
                result=parsed,
                error=None,
                duration_ms=duration_ms,
                attempts=attempts,
            )
        except ToolExecutionError as exc:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            return ToolCallRecord(
                tool_name=tool_name,
                arguments=args,
                success=False,
                result=None,
                error=str(exc),
                duration_ms=duration_ms,
                attempts=exc.attempts,
            )

    @staticmethod
    def _parse_tool_result(content: list[Any]) -> dict[str, Any]:
        """Parse MCP text content blocks into a structured dictionary."""
        if not content:
            return {}
        first = content[0]
        text = getattr(first, "text", None)
        if not isinstance(text, str):
            return {"raw": str(first)}
        try:
            loaded = json.loads(text)
            return loaded if isinstance(loaded, dict) else {"value": loaded}
        except json.JSONDecodeError:
            return {"text": text}