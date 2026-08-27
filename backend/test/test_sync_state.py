from app.models.sync import BlockMapping
from app.services.sync_service import SyncEngine


def test_mark_synced_updates_last_synced_content():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-state-1",
        superdocs_block_id="superdocs-state-1",
        last_synced_content=(
            "Inspection every 750 hours"
        ),
    )

    new_content = "Inspection every 800 hours"

    engine.mark_synced(
        mapping,
        new_content,
    )

    assert (
        mapping.last_synced_content
        == new_content
    )


def test_mark_synced_updates_content_hash():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-state-2",
        superdocs_block_id="superdocs-state-2",
        last_synced_content=(
            "Inspection every 750 hours"
        ),
    )

    new_content = "Inspection every 800 hours"

    engine.mark_synced(
        mapping,
        new_content,
    )

    expected_hash = engine.mapper.content_hash(
        new_content
    )

    assert (
        mapping.content_hash
        == expected_hash
    )


def test_mark_synced_updates_notion_hash():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-state-3",
        superdocs_block_id="superdocs-state-3",
        last_synced_content=(
            "Inspection every 750 hours"
        ),
    )

    new_content = "Inspection every 800 hours"

    engine.mark_synced(
        mapping,
        new_content,
    )

    expected_hash = engine.mapper.content_hash(
        new_content
    )

    assert (
        mapping.notion_hash
        == expected_hash
    )


def test_mark_synced_updates_superdocs_hash():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-state-4",
        superdocs_block_id="superdocs-state-4",
        last_synced_content=(
            "Inspection every 750 hours"
        ),
    )

    new_content = "Inspection every 800 hours"

    engine.mark_synced(
        mapping,
        new_content,
    )

    expected_hash = engine.mapper.content_hash(
        new_content
    )

    assert (
        mapping.superdocs_hash
        == expected_hash
    )


def test_mark_synced_updates_all_sync_values_consistently():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-state-5",
        superdocs_block_id="superdocs-state-5",
        last_synced_content=(
            "Inspection every 750 hours"
        ),
    )

    new_content = "Inspection every 800 hours"

    engine.mark_synced(
        mapping,
        new_content,
    )

    expected_hash = engine.mapper.content_hash(
        new_content
    )

    assert (
        mapping.last_synced_content
        == new_content
    )

    assert (
        mapping.content_hash
        == expected_hash
    )

    assert (
        mapping.notion_hash
        == expected_hash
    )

    assert (
        mapping.superdocs_hash
        == expected_hash
    )