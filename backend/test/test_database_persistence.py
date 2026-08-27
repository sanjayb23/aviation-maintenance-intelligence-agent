from app.database.database import (
    get_mappings,
    save_mapping,
)
from app.models.sync import BlockMapping


def test_save_and_load_mapping():
    mapping = BlockMapping(
        notion_block_id="notion-db-test-1",
        superdocs_block_id="superdocs-db-test-1",
        last_synced_content=(
            "Inspection every 750 hours"
        ),
    )

    save_mapping(mapping)

    loaded = get_mappings()

    matches = [
        item
        for item in loaded
        if item.mapping_id == mapping.mapping_id
    ]

    assert len(matches) == 1

    saved = matches[0]

    assert (
        saved.notion_block_id
        == "notion-db-test-1"
    )

    assert (
        saved.superdocs_block_id
        == "superdocs-db-test-1"
    )

    assert (
        saved.last_synced_content
        == "Inspection every 750 hours"
    )


def test_saved_mapping_preserves_hashes():
    mapping = BlockMapping(
        notion_block_id="notion-db-test-2",
        superdocs_block_id="superdocs-db-test-2",
        last_synced_content=(
            "Inspection every 800 hours"
        ),
        content_hash="content-hash-test",
        notion_hash="notion-hash-test",
        superdocs_hash="superdocs-hash-test",
    )

    save_mapping(mapping)

    loaded = get_mappings()

    matches = [
        item
        for item in loaded
        if item.mapping_id == mapping.mapping_id
    ]

    assert len(matches) == 1

    saved = matches[0]

    assert (
        saved.content_hash
        == "content-hash-test"
    )

    assert (
        saved.notion_hash
        == "notion-hash-test"
    )

    assert (
        saved.superdocs_hash
        == "superdocs-hash-test"
    )


def test_multiple_mappings_can_be_saved():
    mapping_1 = BlockMapping(
        notion_block_id="notion-db-test-3",
        superdocs_block_id="superdocs-db-test-3",
        last_synced_content="First block",
    )

    mapping_2 = BlockMapping(
        notion_block_id="notion-db-test-4",
        superdocs_block_id="superdocs-db-test-4",
        last_synced_content="Second block",
    )

    save_mapping(mapping_1)
    save_mapping(mapping_2)

    loaded = get_mappings()

    ids = {
        item.mapping_id
        for item in loaded
    }

    assert mapping_1.mapping_id in ids
    assert mapping_2.mapping_id in ids


def test_sync_engine_loads_persisted_mapping():
    from app.services.sync_service import SyncEngine

    mapping = BlockMapping(
        notion_block_id="notion-db-test-5",
        superdocs_block_id="superdocs-db-test-5",
        last_synced_content=(
            "Persisted inspection text"
        ),
    )

    engine = SyncEngine()

    engine.save_mapping(mapping)

    loaded = engine.load_mappings()

    matches = [
        item
        for item in loaded
        if item.mapping_id == mapping.mapping_id
    ]

    assert len(matches) == 1

    assert (
        matches[0].last_synced_content
        == "Persisted inspection text"
    )