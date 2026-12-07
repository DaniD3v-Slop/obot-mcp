import csv

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .catalog import Catalog, CatalogError, Entry, Runtime, Spec

# Obot sends the caller's identity provider groups as one CSV record in X-Obot-IDP-Groups.
ADMIN_GROUP = "obot-admin"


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
    user = (ctx.headers or {}).get("x-obot-user-id", "").strip()
    if not user:
        raise ToolError("the request has no X-Obot-User-Id header")
    return user


def admin_id(ctx: Context) -> str:
    user = user_id(ctx)
    groups = next(csv.reader([(ctx.headers or {}).get("x-obot-idp-groups", "")]), [])
    if ADMIN_GROUP not in groups:
        raise ToolError(f"only members of {ADMIN_GROUP} may change Obot's catalog")
    return user
