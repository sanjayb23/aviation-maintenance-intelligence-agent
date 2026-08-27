from app.models.sync import BlockMapping
from app.services.sync_service import SyncEngine
from app.services.sync_service import detect_conflict, resolve_conflict


def create_mapping():
    return BlockMapping(
        notion_block_id="notion-123",
        superdocs_block_id="superdocs-456",
        content_hash="base-hash",
        last_synced_content="Inspection every 500 hours",
    )


def test_no_changes():
    mapping = create_mapping()

    conflict = detect_conflict(
        mapping,
        "Inspection every 500 hours",
        "Inspection every 500 hours",
    )

    assert conflict is None


def test_only_notion_changed():
    mapping = create_mapping()

    conflict = detect_conflict(
        mapping,
        "Inspection every 600 hours",
        "Inspection every 500 hours",
    )

    assert conflict is None


def test_only_superdocs_changed():
    mapping = create_mapping()

    conflict = detect_conflict(
        mapping,
        "Inspection every 500 hours",
        "Inspection every 600 hours",
    )

    assert conflict is None


def test_both_changed_same_way():
    mapping = create_mapping()

    conflict = detect_conflict(
        mapping,
        "Inspection every 600 hours",
        "Inspection every 600 hours",
    )

    assert conflict is None


def test_real_conflict():
    mapping = create_mapping()

    conflict = detect_conflict(
        mapping,
        "Inspection every 600 hours",
        "Inspection every 750 hours",
    )

    assert conflict is not None
    assert conflict.notion_content == "Inspection every 600 hours"
    assert conflict.superdocs_content == "Inspection every 750 hours"
    assert conflict.base_content == "Inspection every 500 hours"


def test_resolve_with_notion():
    mapping = create_mapping()

    conflict = detect_conflict(
        mapping,
        "Inspection every 600 hours",
        "Inspection every 750 hours",
    )

    result = resolve_conflict(conflict, "notion")

    assert result == "Inspection every 600 hours"
    assert conflict.resolution == "notion"


def test_resolve_with_superdocs():
    mapping = create_mapping()

    conflict = detect_conflict(
        mapping,
        "Inspection every 600 hours",
        "Inspection every 750 hours",
    )

    result = resolve_conflict(conflict, "superdocs")

    assert result == "Inspection every 750 hours"
    assert conflict.resolution == "superdocs"
