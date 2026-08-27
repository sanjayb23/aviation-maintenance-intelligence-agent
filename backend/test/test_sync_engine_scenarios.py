from app.services.sync_service import SyncEngine
from app.models.sync import BlockMapping


def make_mapping():
    return BlockMapping(
        notion_block_id="notion-engine-test",
        superdocs_block_id="superdocs-engine-test",
        last_synced_content="Inspection every 750 hours",
    )


def test_sync_block_no_changes():
    engine = SyncEngine()
    mapping = make_mapping()

    result = engine.sync_block(
        mapping,
        "Inspection every 750 hours",
        "Inspection every 750 hours",
    )

    assert result["action"] == "none"
    assert result["content"] == "Inspection every 750 hours"


def test_sync_block_notion_changed():
    engine = SyncEngine()
    mapping = make_mapping()

    result = engine.sync_block(
        mapping,
        "Inspection every 800 hours",
        "Inspection every 750 hours",
    )

    assert result["action"] == "to_superdocs"
    assert result["content"] == "Inspection every 800 hours"


def test_sync_block_superdocs_changed():
    engine = SyncEngine()
    mapping = make_mapping()

    result = engine.sync_block(
        mapping,
        "Inspection every 750 hours",
        "Inspection every 800 hours",
    )

    assert result["action"] == "to_notion"
    assert result["content"] == "Inspection every 800 hours"


def test_sync_block_both_changed_identically():
    engine = SyncEngine()
    mapping = make_mapping()

    result = engine.sync_block(
        mapping,
        "Inspection every 800 hours",
        "Inspection every 800 hours",
    )

    assert result["action"] == "none"


def test_sync_block_both_changed_differently():
    engine = SyncEngine()
    mapping = make_mapping()

    result = engine.sync_block(
        mapping,
        "Inspection every 800 hours",
        "Inspection every 900 hours",
    )

    assert result["action"] == "conflict"

    conflict = result["conflict"]

    assert conflict.notion_content == "Inspection every 800 hours"
    assert conflict.superdocs_content == "Inspection every 900 hours"
    assert conflict.base_content == "Inspection every 750 hours"
    assert conflict.resolution is None


def test_build_sync_plan_contains_all_actions():
    engine = SyncEngine()
    mapping = make_mapping()

    notion_blocks = [
        {
            "id": "notion-engine-test",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "plain_text": "Inspection every 800 hours",
                    }
                ],
            },
        }
    ]

    superdocs_blocks = [
        {
            "id": "superdocs-engine-test",
            "content": "Inspection every 750 hours",
        }
    ]

    plan = engine.build_sync_plan(
        [mapping],
        notion_blocks,
        superdocs_blocks,
    )

    assert len(plan) == 1
    assert plan[0]["mapping_id"] == mapping.mapping_id
    assert plan[0]["notion_block_id"] == "notion-engine-test"
    assert plan[0]["superdocs_block_id"] == "superdocs-engine-test"
    assert plan[0]["action"] == "to_superdocs"
    assert plan[0]["content"] == "Inspection every 800 hours"


def test_build_sync_plan_skips_missing_notion_block():
    engine = SyncEngine()
    mapping = make_mapping()

    plan = engine.build_sync_plan(
        [mapping],
        [],
        [
            {
                "id": "superdocs-engine-test",
                "content": "Inspection every 750 hours",
            }
        ],
    )

    assert plan == []


def test_build_sync_plan_skips_missing_superdocs_block():
    engine = SyncEngine()
    mapping = make_mapping()

    notion_blocks = [
        {
            "id": "notion-engine-test",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "plain_text": "Inspection every 800 hours",
                    }
                ],
            },
        }
    ]

    plan = engine.build_sync_plan(
        [mapping],
        notion_blocks,
        [],
    )

    assert plan == []


def test_mark_synced_updates_mapping(monkeypatch):
    engine = SyncEngine()
    mapping = make_mapping()

    monkeypatch.setattr(
        "app.services.sync_service.save_mapping",
        lambda mapping: None,
    )

    result = engine.mark_synced(
        mapping,
        "Inspection every 800 hours",
    )

    assert result is mapping
    assert result.last_synced_content == "Inspection every 800 hours"

    expected_hash = engine.mapper.content_hash(
        "Inspection every 800 hours"
    )

    assert result.content_hash == expected_hash
    assert result.notion_hash == expected_hash
    assert result.superdocs_hash == expected_hash