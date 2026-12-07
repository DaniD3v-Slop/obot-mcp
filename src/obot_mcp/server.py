from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .catalog import Catalog, CatalogError, Entry, Runtime, Spec


def build(catalog: Catalog) -> MCPServer:
    mcp = MCPServer("obot")

    @mcp.tool(description="List the MCP servers in Obot's catalog.")
    async def list_servers() -> list[Entry]:
        try:
            return await catalog.list()
        except CatalogError as error:
            raise ToolError(str(error)) from None

    @mcp.tool(
        description=(
            "Add an MCP server to Obot's catalog so users can deploy it there. `remote` needs "
            "`url`; `npx` and `uvx` need `package`; `containerized` needs `image` and `port`, "
            "and serves MCP at `path`. `args` go to the package or container."
        ),
    )
    async def add_server(
        name: str,
        description: str,
        runtime: Runtime,
        url: str | None = None,
        package: str | None = None,
        image: str | None = None,
        port: int | None = None,
        path: str = "/mcp",
        args: list[str] | None = None,
    ) -> Entry:
        spec = Spec(name, description, runtime, url, package, image, port, path, args or [])
        try:
            return await catalog.add(spec)
        except CatalogError as error:
            raise ToolError(str(error)) from None

    @mcp.tool(description="Remove an MCP server this tool added to Obot's catalog.")
    async def remove_server(id: str) -> str:
        try:
            await catalog.remove(id)
        except CatalogError as error:
            raise ToolError(str(error)) from None
        return f"removed {id}"

    return mcp
