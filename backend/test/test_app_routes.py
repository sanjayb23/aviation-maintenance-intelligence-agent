from app.api import sync_routes


def get_registered_routes():
    return {
        route.path: route
        for route in sync_routes.router.routes
    }


def test_sync_preview_route_registered():
    routes = get_registered_routes()
    assert "/sync/preview" in routes


def test_sync_execute_route_registered():
    routes = get_registered_routes()
    assert "/sync/execute" in routes


def test_sync_resolve_route_registered():
    routes = get_registered_routes()
    assert "/sync/resolve" in routes


def test_sync_run_route_registered():
    routes = get_registered_routes()
    assert "/sync/run" in routes


def test_sync_finalize_route_registered():
    routes = get_registered_routes()
    assert "/sync/finalize-superdocs" in routes


def test_sync_routes_are_post_only():
    routes = get_registered_routes()

    expected_routes = {
        "/sync/preview",
        "/sync/execute",
        "/sync/resolve",
        "/sync/run",
        "/sync/finalize-superdocs",
    }

    for path in expected_routes:
        assert path in routes
        assert routes[path].methods == {"POST"}