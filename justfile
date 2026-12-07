# Python tooling runs in throwaway containers, never on the host.

python := "docker.io/library/python:3.12-slim"
ruff := "ruff==0.17.6"
image := "localhost/obot-mcp"

lint:
    podman run --rm -v {{justfile_directory()}}:/src:ro,Z -w /src {{python}} sh -c 'pip install -q --root-user-action ignore --disable-pip-version-check {{ruff}} && ruff format --no-cache --check src && ruff check --no-cache src'

fmt:
    podman run --rm -v {{justfile_directory()}}:/src:Z -w /src {{python}} sh -c 'pip install -q --root-user-action ignore --disable-pip-version-check {{ruff}} && ruff format --no-cache src'

container tag=image:
    podman build -t {{tag}} .
