"""Every API route except the public ones rejects callers without a valid sign-in (ADR-004, TC-01).

The routes are read from the app's OpenAPI schema, so each new endpoint is covered without editing
this file. A new public route must be added to PUBLIC_PATHS on purpose.
"""
import re

import pytest
from fastapi import Depends, FastAPI

from api.auth.auth_dependency import get_current_user
from app.main import app

PUBLIC_PATHS = {"/api/v1/health"}
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def api_operations(application: FastAPI) -> list[tuple[str, str, bool]]:
    """(METHOD, path, needs_bearer_token) for every route, as the OpenAPI schema describes it.

    The bearer-token check lives inside get_current_user, so a route that depends on it is marked
    with the HTTPBearer security requirement.
    """
    return sorted(
        (method.upper(), path, any("HTTPBearer" in req for req in operation.get("security", [])))
        for path, operations in application.openapi()["paths"].items()
        for method, operation in operations.items()
        if method in HTTP_METHODS
    )


def unprotected_routes(application: FastAPI) -> list[str]:
    return [f"{m} {p}" for m, p, secured in api_operations(application) if p not in PUBLIC_PATHS and not secured]


def _fill_path_params(path: str) -> str:
    # Any id will do: the request must be refused before the id is looked at.
    return re.sub(r"\{[^}]+\}", "00000000-0000-0000-0000-000000000000", path)


PROTECTED = [(m, p) for m, p, _ in api_operations(app) if p not in PUBLIC_PATHS]
IDS = [f"{m} {p}" for m, p in PROTECTED]


def test_there_are_protected_routes_to_check():
    assert PROTECTED, "no protected routes found; is the router wired up?"


def test_every_non_public_route_requires_sign_in():
    assert unprotected_routes(app) == [], "add Depends(get_current_user), or list the path in PUBLIC_PATHS"


@pytest.mark.parametrize(("method", "path"), PROTECTED, ids=IDS)
def test_protected_route_without_a_token_returns_401_and_no_data(client, method, path):
    response = client.request(method, _fill_path_params(path))
    assert response.status_code == 401
    assert response.json() == {"detail": "Not signed in."}


@pytest.mark.parametrize(("method", "path"), PROTECTED, ids=IDS)
def test_protected_route_with_a_garbage_token_returns_401(client, method, path):
    response = client.request(method, _fill_path_params(path), headers={"Authorization": "Bearer garbage"})
    assert response.status_code == 401


def test_the_check_catches_a_route_without_sign_in():
    # Guards the guard: of these two routes, only the open one must be reported.
    demo = FastAPI()

    @demo.get("/api/v1/open")
    def open_route() -> dict:
        return {}

    @demo.get("/api/v1/closed")
    def closed_route(user=Depends(get_current_user)) -> dict:
        return {}

    assert unprotected_routes(demo) == ["GET /api/v1/open"]
