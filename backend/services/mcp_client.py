"""
MCP Client - Model Context Protocol integration
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import httpx


@dataclass
class MCPServerConfig:
    """Configuration for MCP server connection"""
    url: str
    api_key: Optional[str] = None
    timeout: int = 30


class MCPClient:
    """
    Client for Model Context Protocol

    Connects to MCP servers to access external tools and resources.

    MCP Protocol Overview:
    - Standardized protocol for LLM tool integration
    - Supports tool discovery, invocation, and resource access
    - Enables secure, authenticated external API calls
    """

    def __init__(self, config: MCPServerConfig):
        self.config = config
        self.client = httpx.AsyncClient(
            base_url=config.url,
            timeout=config.timeout,
            headers=self._build_headers()
        )
        self._tools_cache: Optional[List[Dict]] = None

    def _build_headers(self) -> Dict[str, str]:
        """Build HTTP headers for MCP requests"""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "LifeAssistantAgent/2.0"
        }

        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"

        return headers

    async def discover_tools(self, force_refresh: bool = False) -> List[Dict[str, Any]]:
        """
        Discover available tools from MCP server

        Args:
            force_refresh: Force refresh of tools cache

        Returns:
            List of tool definitions
        """
        if self._tools_cache and not force_refresh:
            return self._tools_cache

        try:
            response = await self.client.get("/tools")
            response.raise_for_status()

            tools = response.json().get("tools", [])
            self._tools_cache = tools

            return tools

        except httpx.HTTPError as e:
            print(f"[MCP] Error discovering tools: {e}")
            return []

    async def invoke_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Invoke a tool on the MCP server

        Args:
            tool_name: Name of the tool to invoke
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        try:
            payload = {
                "tool": tool_name,
                "arguments": arguments
            }

            response = await self.client.post("/invoke", json=payload)
            response.raise_for_status()

            return response.json()

        except httpx.HTTPError as e:
            return {
                "success": False,
                "error": str(e)
            }

    async def get_tool_schema(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get schema for a specific tool

        Args:
            tool_name: Name of the tool

        Returns:
            Tool schema or None if not found
        """
        tools = await self.discover_tools()

        for tool in tools:
            if tool.get("name") == tool_name:
                return tool

        return None

    async def list_resources(self) -> List[Dict[str, Any]]:
        """
        List available resources from MCP server

        Resources are data sources that can be accessed (files, databases, etc.)
        """
        try:
            response = await self.client.get("/resources")
            response.raise_for_status()

            return response.json().get("resources", [])

        except httpx.HTTPError as e:
            print(f"[MCP] Error listing resources: {e}")
            return []

    async def read_resource(
        self,
        resource_uri: str
    ) -> Optional[Dict[str, Any]]:
        """
        Read a resource from MCP server

        Args:
            resource_uri: URI of the resource to read

        Returns:
            Resource content or None if error
        """
        try:
            payload = {"uri": resource_uri}

            response = await self.client.post("/resources/read", json=payload)
            response.raise_for_status()

            return response.json()

        except httpx.HTTPError as e:
            print(f"[MCP] Error reading resource: {e}")
            return None

    async def health_check(self) -> bool:
        """
        Check if MCP server is healthy

        Returns:
            True if server is healthy, False otherwise
        """
        try:
            response = await self.client.get("/health")
            return response.status_code == 200

        except httpx.HTTPError:
            return False

    async def close(self):
        """Close HTTP client connection"""
        await self.client.aclose()

    async def __aenter__(self):
        """Async context manager entry"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()


class MCPToolRegistry:
    """
    Registry for managing multiple MCP clients

    Allows connecting to multiple MCP servers and routing tool calls.
    """

    def __init__(self):
        self.clients: Dict[str, MCPClient] = {}
        self.tool_to_client: Dict[str, str] = {}

    async def register_server(
        self,
        name: str,
        config: MCPServerConfig
    ):
        """
        Register a new MCP server

        Args:
            name: Unique name for the server
            config: Server configuration
        """
        client = MCPClient(config)

        # Test connection
        if not await client.health_check():
            raise ConnectionError(f"Cannot connect to MCP server: {name}")

        # Discover tools
        tools = await client.discover_tools()

        # Register client
        self.clients[name] = client

        # Map tools to client
        for tool in tools:
            tool_name = tool.get("name")
            if tool_name:
                self.tool_to_client[tool_name] = name

        print(f"[MCP] Registered server '{name}' with {len(tools)} tools")

    async def invoke_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Invoke a tool by routing to appropriate MCP server

        Args:
            tool_name: Name of the tool
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        if tool_name not in self.tool_to_client:
            return {
                "success": False,
                "error": f"Tool '{tool_name}' not found in any registered server"
            }

        client_name = self.tool_to_client[tool_name]
        client = self.clients[client_name]

        return await client.invoke_tool(tool_name, arguments)

    async def list_all_tools(self) -> List[Dict[str, Any]]:
        """
        List all tools from all registered servers

        Returns:
            Combined list of all available tools
        """
        all_tools = []

        for name, client in self.clients.items():
            tools = await client.discover_tools()

            # Add server name to each tool
            for tool in tools:
                tool["_server"] = name

            all_tools.extend(tools)

        return all_tools

    async def close_all(self):
        """Close all MCP client connections"""
        for client in self.clients.values():
            await client.close()


# Global MCP registry instance
_mcp_registry: Optional[MCPToolRegistry] = None


def get_mcp_registry() -> MCPToolRegistry:
    """Get or create MCP registry instance"""
    global _mcp_registry

    if _mcp_registry is None:
        _mcp_registry = MCPToolRegistry()

    return _mcp_registry


async def initialize_mcp_servers():
    """
    Initialize default MCP servers

    This should be called during application startup.
    """
    import os

    registry = get_mcp_registry()

    # Example: Register weather MCP server
    weather_url = os.getenv("MCP_WEATHER_URL")
    if weather_url:
        config = MCPServerConfig(
            url=weather_url,
            api_key=os.getenv("MCP_WEATHER_API_KEY")
        )
        try:
            await registry.register_server("weather", config)
        except Exception as e:
            print(f"[MCP] Failed to register weather server: {e}")

    # Example: Register calendar MCP server
    calendar_url = os.getenv("MCP_CALENDAR_URL")
    if calendar_url:
        config = MCPServerConfig(
            url=calendar_url,
            api_key=os.getenv("MCP_CALENDAR_API_KEY")
        )
        try:
            await registry.register_server("calendar", config)
        except Exception as e:
            print(f"[MCP] Failed to register calendar server: {e}")

    print(f"[MCP] Initialized {len(registry.clients)} MCP servers")
