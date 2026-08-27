from app.models.sync import BlockMapping
from app.services.sync_service import SyncEngine


def test_sync_plan_skips_missing_notion_block():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="missing-notion",
        superdocs_block_id="superdocs-1",
        last_synced_content="Inspection every 750 hours",
    )

    plan = engine.build_sync_plan(
        mappings=[mapping],
        notion_blocks=[],
        superdocs_blocks=[
            {
                "id": "superdocs-1",
                "content": "Inspection every 800 hours",
            }
        ],
    )

    assert plan == []


def test_sync_plan_skips_missing_superdocs_block():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-1",
        superdocs_block_id="missing-superdocs",
        last_synced_content="Inspection every 750 hours",
    )

    plan = engine.build_sync_plan(
        mappings=[mapping],
        notion_blocks=[
            {
                "id": "notion-1",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [
                        {
                            "type": "text",
                            "plain_text": (
                                "Inspection every 800 hours"
                            ),
                        }
                    ]
                },
            }
        ],
        superdocs_blocks=[],
    )

    assert plan == []


def test_sync_plan_handles_multiple_mappings():
    engine = SyncEngine()

    mapping_1 = BlockMapping(
        notion_block_id="notion-1",
        superdocs_block_id="superdocs-1",
        last_synced_content="Inspection every 750 hours",
    )

    mapping_2 = BlockMapping(
        notion_block_id="notion-2",
        superdocs_block_id="superdocs-2",
        last_synced_content="Replace filter every 500 hours",
    )

    plan = engine.build_sync_plan(
        mappings=[
            mapping_1,
            mapping_2,
        ],
        notion_blocks=[
            {
                "id": "notion-1",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [
                        {
                            "type": "text",
                            "plain_text": (
                                "Inspection every 800 hours"
                            ),
                        }
                    ]
                },
            },
            {
                "id": "notion-2",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [
                        {
                            "type": "text",
                            "plain_text": (
                                "Replace filter every 500 hours"
                            ),
                        }
                    ]
                },
            },
        ],
        superdocs_blocks=[
            {
                "id": "superdocs-1",
                "content": "Inspection every 750 hours",
            },
            {
                "id": "superdocs-2",
                "content": "Replace filter every 600 hours",
            },
        ],
    )

    assert len(plan) == 2

    actions = {
        item["mapping_id"]: item["action"]
        for item in plan
    }

    assert actions[mapping_1.mapping_id] == "to_superdocs"
    assert actions[mapping_2.mapping_id] == "to_notion"


def test_sync_plan_handles_empty_mappings():
    engine = SyncEngine()

    plan = engine.build_sync_plan(
        mappings=[],
        notion_blocks=[],
        superdocs_blocks=[],
    )

    assert plan == []


def test_sync_block_identical_changed_content_is_no_change():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-edge-1",
        superdocs_block_id="superdocs-edge-1",
        last_synced_content="Inspection every 750 hours",
    )

    result = engine.sync_block(
        mapping=mapping,
        notion_content="Inspection every 800 hours",
        superdocs_content="Inspection every 800 hours",
    )

    assert result["action"] == "none"
    assert (
        result["content"]
        == "Inspection every 750 hours"
    )