from app.models.sync import BlockMapping
from app.services.sync_service import SyncEngine


def make_mapping():
    return BlockMapping(
        notion_block_id="notion-plan-1",
        superdocs_block_id="superdocs-plan-1",
        last_synced_content=(
            "Inspection every 750 hours"
        ),
    )


def make_notion_block(content):
    return {
        "id": "notion-plan-1",
        "type": "paragraph",
        "paragraph": {
            "rich_text": [
                {
                    "type": "text",
                    "plain_text": content,
                }
            ],
        },
    }


def make_superdocs_block(content):
    return {
        "id": "superdocs-plan-1",
        "content": content,
    }


def test_build_sync_plan_no_change():
    engine = SyncEngine()
    mapping = make_mapping()

    plan = engine.build_sync_plan(
        mappings=[mapping],
        notion_blocks=[
            make_notion_block(
                "Inspection every 750 hours"
            )
        ],
        superdocs_blocks=[
            make_superdocs_block(
                "Inspection every 750 hours"
            )
        ],
    )

    assert len(plan) == 1
    assert plan[0]["action"] == "none"


def test_build_sync_plan_notion_changed():
    engine = SyncEngine()
    mapping = make_mapping()

    plan = engine.build_sync_plan(
        mappings=[mapping],
        notion_blocks=[
            make_notion_block(
                "Inspection every 800 hours"
            )
        ],
        superdocs_blocks=[
            make_superdocs_block(
                "Inspection every 750 hours"
            )
        ],
    )

    assert len(plan) == 1

    assert (
        plan[0]["action"]
        == "to_superdocs"
    )

    assert (
        plan[0]["content"]
        == "Inspection every 800 hours"
    )


def test_build_sync_plan_superdocs_changed():
    engine = SyncEngine()
    mapping = make_mapping()

    plan = engine.build_sync_plan(
        mappings=[mapping],
        notion_blocks=[
            make_notion_block(
                "Inspection every 750 hours"
            )
        ],
        superdocs_blocks=[
            make_superdocs_block(
                "Inspection every 800 hours"
            )
        ],
    )

    assert len(plan) == 1

    assert (
        plan[0]["action"]
        == "to_notion"
    )

    assert (
        plan[0]["content"]
        == "Inspection every 800 hours"
    )


def test_build_sync_plan_conflict():
    engine = SyncEngine()
    mapping = make_mapping()

    plan = engine.build_sync_plan(
        mappings=[mapping],
        notion_blocks=[
            make_notion_block(
                "Inspection every 800 hours"
            )
        ],
        superdocs_blocks=[
            make_superdocs_block(
                "Inspection every 900 hours"
            )
        ],
    )

    assert len(plan) == 1

    assert (
        plan[0]["action"]
        == "conflict"
    )

    assert (
        plan[0]["conflict"] is not None
    )

    assert (
        plan[0]["conflict"].notion_content
        == "Inspection every 800 hours"
    )

    assert (
        plan[0]["conflict"].superdocs_content
        == "Inspection every 900 hours"
    )


def test_build_sync_plan_identical_changes():
    engine = SyncEngine()
    mapping = make_mapping()

    plan = engine.build_sync_plan(
        mappings=[mapping],
        notion_blocks=[
            make_notion_block(
                "Inspection every 800 hours"
            )
        ],
        superdocs_blocks=[
            make_superdocs_block(
                "Inspection every 800 hours"
            )
        ],
    )

    assert len(plan) == 1

    assert (
        plan[0]["action"]
        == "none"
    )


def test_build_sync_plan_ignores_unmapped_blocks():
    engine = SyncEngine()
    mapping = make_mapping()

    notion_blocks = [
        make_notion_block(
            "Inspection every 800 hours"
        ),
        {
            "id": "notion-unmapped",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "plain_text": "Unmapped block",
                    }
                ],
            },
        },
    ]

    superdocs_blocks = [
        make_superdocs_block(
            "Inspection every 750 hours"
        ),
        {
            "id": "superdocs-unmapped",
            "content": "Another unmapped block",
        },
    ]

    plan = engine.build_sync_plan(
        mappings=[mapping],
        notion_blocks=notion_blocks,
        superdocs_blocks=superdocs_blocks,
    )

    assert len(plan) == 1

    assert (
        plan[0]["notion_block_id"]
        == "notion-plan-1"
    )

    assert (
        plan[0]["superdocs_block_id"]
        == "superdocs-plan-1"
    )