import asyncio

from app.models.sync import (
    BlockMapping,
    SyncConflict,
)
from app.api.sync_routes import (
    ConflictResolutionRequest,
    execute_sync,
    resolve_sync_conflict,
)


def make_mapping():
    return BlockMapping(
        notion_block_id="notion-route-test",
        superdocs_block_id="superdocs-route-test",
        last_synced_content=(
            "Inspection every 750 hours"
        ),
    )


def test_execute_route_no_change():
    mapping = make_mapping()

    result = asyncio.run(
        execute_sync(
            mapping=mapping,
            notion_content=(
                "Inspection every 750 hours"
            ),
            superdocs_content=(
                "Inspection every 750 hours"
            ),
        )
    )

    assert result["status"] == "no_change"


def test_execute_route_notion_changed():
    mapping = make_mapping()

    result = asyncio.run(
        execute_sync(
            mapping=mapping,
            notion_content=(
                "Inspection every 800 hours"
            ),
            superdocs_content=(
                "Inspection every 750 hours"
            ),
        )
    )

    assert result["status"] == "ready"
    assert result["action"] == "to_superdocs"

    assert (
        result["content"]
        == "Inspection every 800 hours"
    )


def test_execute_route_superdocs_changed():
    mapping = make_mapping()

    result = asyncio.run(
        execute_sync(
            mapping=mapping,
            notion_content=(
                "Inspection every 750 hours"
            ),
            superdocs_content=(
                "Inspection every 800 hours"
            ),
        )
    )

    assert result["status"] == "ready"
    assert result["action"] == "to_notion"

    assert (
        result["content"]
        == "Inspection every 800 hours"
    )


def test_execute_route_conflict():
    mapping = make_mapping()

    result = asyncio.run(
        execute_sync(
            mapping=mapping,
            notion_content=(
                "Inspection every 800 hours"
            ),
            superdocs_content=(
                "Inspection every 900 hours"
            ),
        )
    )

    assert result["status"] == "conflict"

    assert (
        result["conflict"] is not None
    )

    assert (
        result["conflict"]["notion_content"]
        == "Inspection every 800 hours"
    )

    assert (
        result["conflict"]["superdocs_content"]
        == "Inspection every 900 hours"
    )


def test_resolve_route_with_notion():
    conflict = SyncConflict(
        block_id="notion-route-test",
        notion_content=(
            "Inspection every 800 hours"
        ),
        superdocs_content=(
            "Inspection every 900 hours"
        ),
        base_content=(
            "Inspection every 750 hours"
        ),
    )

    request = ConflictResolutionRequest(
        resolution="notion"
    )

    result = asyncio.run(
        resolve_sync_conflict(
            conflict=conflict,
            request=request,
        )
    )

    assert result["status"] == "resolved"
    assert result["resolution"] == "notion"

    assert (
        result["content"]
        == "Inspection every 800 hours"
    )


def test_resolve_route_with_superdocs():
    conflict = SyncConflict(
        block_id="notion-route-test",
        notion_content=(
            "Inspection every 800 hours"
        ),
        superdocs_content=(
            "Inspection every 900 hours"
        ),
        base_content=(
            "Inspection every 750 hours"
        ),
    )

    request = ConflictResolutionRequest(
        resolution="superdocs"
    )

    result = asyncio.run(
        resolve_sync_conflict(
            conflict=conflict,
            request=request,
        )
    )

    assert result["status"] == "resolved"
    assert (
        result["resolution"]
        == "superdocs"
    )

    assert (
        result["content"]
        == "Inspection every 900 hours"
    )


def test_resolve_route_manual():
    conflict = SyncConflict(
        block_id="notion-route-test",
        notion_content=(
            "Inspection every 800 hours"
        ),
        superdocs_content=(
            "Inspection every 900 hours"
        ),
        base_content=(
            "Inspection every 750 hours"
        ),
    )

    request = ConflictResolutionRequest(
        resolution="manual",
        manual_content=(
            "Inspection every 850 hours"
        ),
    )

    result = asyncio.run(
        resolve_sync_conflict(
            conflict=conflict,
            request=request,
        )
    )

    assert result["status"] == "resolved"
    assert result["resolution"] == "manual"

    assert (
        result["content"]
        == "Inspection every 850 hours"
    )

    assert conflict.resolution == "manual"


def test_resolve_route_invalid_resolution():
    conflict = SyncConflict(
        block_id="notion-route-test",
        notion_content=(
            "Inspection every 800 hours"
        ),
        superdocs_content=(
            "Inspection every 900 hours"
        ),
        base_content=(
            "Inspection every 750 hours"
        ),
    )

    request = ConflictResolutionRequest(
        resolution="invalid"
    )

    try:
        asyncio.run(
            resolve_sync_conflict(
                conflict=conflict,
                request=request,
            )
        )

        assert False, (
            "Expected HTTPException"
        )

    except Exception as exc:
        assert getattr(
            exc,
            "status_code",
            None,
        ) == 400


def test_resolve_route_manual_requires_content():
    conflict = SyncConflict(
        block_id="notion-route-test",
        notion_content=(
            "Inspection every 800 hours"
        ),
        superdocs_content=(
            "Inspection every 900 hours"
        ),
        base_content=(
            "Inspection every 750 hours"
        ),
    )

    request = ConflictResolutionRequest(
        resolution="manual"
    )

    try:
        asyncio.run(
            resolve_sync_conflict(
                conflict=conflict,
                request=request,
            )
        )

        assert False, (
            "Expected HTTPException"
        )

    except Exception as exc:
        assert getattr(
            exc,
            "status_code",
            None,
        ) == 400