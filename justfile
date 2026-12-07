# Python tooling runs in throwaway containers, never on the host.

python := "docker.io/library/python:3.12-slim"
ruff := "ruff==0.17.6"
image := "localhost/obot-mcp"
obot := "ghcr.io/danid3v-slop/obot:sha-866ec5fa79e01acf38464e9d98da9dc6c4d751d4@sha256:2aa83a4468260a64c6629381f65b7ae05fde107044c6cf1da6fbcbeaef6fffba"

lint:
    podman run --rm -v {{justfile_directory()}}:/src:ro,Z -w /src {{python}} sh -c 'pip install -q --root-user-action ignore --disable-pip-version-check {{ruff}} && ruff format --no-cache --check src && ruff check --no-cache src'

fmt:
    podman run --rm -v {{justfile_directory()}}:/src:Z -w /src {{python}} sh -c 'pip install -q --root-user-action ignore --disable-pip-version-check {{ruff}} && ruff format --no-cache src'

container tag=image:
    podman build -t {{tag}} .

# A local Obot without auth, its Docker daemon and the server at http://127.0.0.1:18100/mcp
# with the token `test-token`. Requests need `Host: obot-mcp:8000`, `X-User-Id` and, to change
# the catalog, `X-User-Role: ADMIN`.
local: container
    podman network exists obot-mcp-local || podman network create obot-mcp-local
    podman start obot-mcp-local-dind 2>/dev/null || podman run -d --name obot-mcp-local-dind --privileged --network obot-mcp-local --network-alias docker -e DOCKER_TLS_CERTDIR= docker.io/library/docker:dind
    podman start obot-mcp-local-obot 2>/dev/null || podman run -d --name obot-mcp-local-obot --restart on-failure --network obot-mcp-local --network-alias obot -e DOCKER_HOST=tcp://docker:2375 -e OBOT_SERVER_ENABLE_AUTHENTICATION=false -e OBOT_SERVER_DISABLE_UPDATE_CHECK=true -e OBOT_SERVER_PRODUCT_ANALYTICS_MODE=off -e OBOT_SERVER_LLM_GATEWAY_MODEL_DATA_URL=off -e POSTGRES_PASSWORD=local {{obot}}
    podman rm -f obot-mcp-local-mcp
    podman run -d --name obot-mcp-local-mcp --network obot-mcp-local -p 127.0.0.1:18100:8000 -e OBOT_MCP_TOKEN=test-token -e OBOT_API_KEY=unused {{image}}

# Removes the local server, Obot and its Docker daemon.
local-clean:
    podman rm -f obot-mcp-local-mcp obot-mcp-local-obot obot-mcp-local-dind
    podman network rm -f obot-mcp-local
