from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .catalog import Catalog, CatalogError, Entry, Runtime, Spec


def build(catalog: Catalog) -> MCPServer:
    mcp = MCPServer("obot")

    @mcp.tool(
        description="List the MCP servers in Obot's catalog. `mine` marks the ones you added."
    )
    async def list_servers(ctx: Context) -> list[Entry]:
        try:
            return await catalog.list(user_id(ctx))
        except CatalogError as error:
            raise ToolError(str(error)) from None

    @mcp.tool(
        description=(
            "Add an MCP server to Obot's catalog so users can deploy it there. `remote` needs "
            "`url`; `npx` and `uvx` need `package`; `containerized` needs `image` and `port`, "
            "and serves MCP at `path`. `args` go to the package or container. Admins only."
        ),
    )
    async def add_server(
        ctx: Context,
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
            return await catalog.add(admin_id(ctx), spec)
        except CatalogError as error:
            raise ToolError(str(error)) from None

    @mcp.tool(description="Remove an MCP server you added to Obot's catalog. Admins only.")
    async def remove_server(ctx: Context, id: str) -> str:
        try:
            await catalog.remove(admin_id(ctx), id)
        except CatalogError as error:
            raise ToolError(str(error)) from None
        return f"removed {id}"

    return mcp


def user_id(ctx: Context) -> str:
    user = (ctx.headers or {}).get("x-user-id", "").strip()
    if not user or user.startswith("{{"):
        raise ToolError("the request has no X-User-Id header")
    return user


def admin_id(ctx: Context) -> str:
    user = user_id(ctx)
    if (ctx.headers or {}).get("x-user-role", "").strip() != "ADMIN":
        raise ToolError("only LibreChat admins may change Obot's catalog")
    return user
