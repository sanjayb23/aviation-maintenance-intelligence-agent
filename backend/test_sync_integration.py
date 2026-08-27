import asyncio

from app.services.notion_service import NotionService
from app.services.superdocs_service import SuperDocsService
from app.services.document_service import DocumentService
from app.services.sync_service import SyncEngine
from app.models.sync import BlockMapping, SyncConflict


NOTION_PAGE_ID = "3c57a32bd8c280719b74ecc83a1c7530"

SUPERDOCS_DOCUMENT_ID = "4c5cfd5a-efbf-4272-a38c-07b3ce738161"


async def main():
    # -----------------------------
    # 1. Get Notion blocks
    # -----------------------------
    notion_service = NotionService()

    notion_blocks = await notion_service.get_page_blocks(
        NOTION_PAGE_ID
    )

    print("\n" + "=" * 60)
    print("NOTION BLOCKS")
    print("=" * 60)

    for index, block in enumerate(notion_blocks, start=1):
        block_id = block.get("id")
        block_type = block.get("type")

        print(f"\nBlock {index}")
        print(f"ID   : {block_id}")
        print(f"Type : {block_type}")

        data = block.get(block_type, {})
        rich_text = data.get("rich_text", [])

        content = "".join(
            item.get("plain_text", "")
            for item in rich_text
        ).strip()

        print(f"Text : {content}")

    # -----------------------------
    # 2. Get SuperDocs document
    # -----------------------------
    superdocs_service = SuperDocsService()

    superdocs_document = await superdocs_service.get_document(
        SUPERDOCS_DOCUMENT_ID
    )

    print("\n" + "=" * 60)
    print("SUPERDOCS DOCUMENT")
    print("=" * 60)

    print(
        f"\nDocument ID : "
        f"{superdocs_document.get('document_id')}"
    )
    print(
        f"Title       : "
        f"{superdocs_document.get('title')}"
    )
    print(
        f"Version     : "
        f"{superdocs_document.get('version')}"
    )

    html = superdocs_document.get("html", "")

    print("\nRaw HTML:")
    print(html)

    # -----------------------------
    # 3. Convert SuperDocs HTML
    #    into syncable blocks
    # -----------------------------
    superdocs_blocks = DocumentService.html_to_blocks(html)

    print("\n" + "=" * 60)
    print("SUPERDOCS BLOCKS")
    print("=" * 60)

    for index, block in enumerate(
        superdocs_blocks,
        start=1,
    ):
        print(f"\nBlock {index}")
        print(f"ID      : {block.get('id')}")
        print(f"Content : {block.get('content')}")

    # -----------------------------
    # 4. Summary
    # -----------------------------
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    print(
        f"Notion blocks    : "
        f"{len(notion_blocks)}"
    )

    print(
        f"SuperDocs blocks : "
        f"{len(superdocs_blocks)}"
    )


if __name__ == "__main__":
    asyncio.run(main())


def test_create_mappings():
    engine = SyncEngine()

    notion_blocks = [
        {
            "id": "notion-1",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "text": {
                            "content": (
                                "Inspection every 750 hours"
                            )
                        },
                        "plain_text": (
                            "Inspection every 750 hours"
                        ),
                    }
                ]
            },
        }
    ]

    superdocs_blocks = [
        {
            "id": "superdocs-1",
            "content": (
                "Inspection every 750 hours"
            ),
        }
    ]

    mappings = engine.create_mappings(
        notion_blocks,
        superdocs_blocks,
    )

    assert len(mappings) == 1

    assert (
        mappings[0].notion_block_id
        == "notion-1"
    )

    assert (
        mappings[0].superdocs_block_id
        == "superdocs-1"
    )

    assert (
        mappings[0].last_synced_content
        == "Inspection every 750 hours"
    )

def test_mapping_persistence():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-persistence-test",
        superdocs_block_id="superdocs-persistence-test",
        last_synced_content="Inspection every 750 hours",
    )

    engine.save_mapping(mapping)

    loaded = engine.load_mappings()

    found = [
        item
        for item in loaded
        if item.mapping_id == mapping.mapping_id
    ]

    assert len(found) == 1
    assert found[0].notion_block_id == "notion-persistence-test"
    assert found[0].superdocs_block_id == "superdocs-persistence-test"
    assert (
        found[0].last_synced_content
        == "Inspection every 750 hours"
    )

def test_determine_sync_action():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-1",
        superdocs_block_id="superdocs-1",
        last_synced_content="Inspection every 750 hours",
    )

    assert (
        engine.determine_sync_action(
            mapping,
            "Inspection every 750 hours",
            "Inspection every 750 hours",
        )
        == "none"
    )

    assert (
        engine.determine_sync_action(
            mapping,
            "Inspection every 800 hours",
            "Inspection every 750 hours",
        )
        == "to_superdocs"
    )

    assert (
        engine.determine_sync_action(
            mapping,
            "Inspection every 750 hours",
            "Inspection every 800 hours",
        )
        == "to_notion"
    )

    assert (
        engine.determine_sync_action(
            mapping,
            "Inspection every 800 hours",
            "Inspection every 800 hours",
        )
        == "none"
    )

    assert (
        engine.determine_sync_action(
            mapping,
            "Inspection every 800 hours",
            "Inspection every 900 hours",
        )
        == "conflict"
    )
    def test_sync_block():
        engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-1",
        superdocs_block_id="superdocs-1",
        last_synced_content="Inspection every 750 hours",
    )

    result = engine.sync_block(
        mapping,
        "Inspection every 800 hours",
        "Inspection every 750 hours",
    )

    assert result["action"] == "to_superdocs"
    assert result["content"] == "Inspection every 800 hours"

def test_sync_block():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-1",
        superdocs_block_id="superdocs-1",
        last_synced_content="Inspection every 750 hours",
    )

    result = engine.sync_block(
        mapping,
        "Inspection every 800 hours",
        "Inspection every 750 hours",
    )

    assert result["action"] == "to_superdocs"
    assert result["content"] == "Inspection every 800 hours"

def test_sync_coordinator_preview():
    from app.services.sync_coordinator import SyncCoordinator

    coordinator = SyncCoordinator.__new__(
        SyncCoordinator
    )

    coordinator.engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-1",
        superdocs_block_id="superdocs-1",
        last_synced_content="Inspection every 750 hours",
    )

    result = coordinator.engine.sync_block(
        mapping,
        "Inspection every 800 hours",
        "Inspection every 750 hours",
    )

    assert result["action"] == "to_superdocs"
    assert result["content"] == "Inspection every 800 hours"

def test_build_sync_plan():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-1",
        superdocs_block_id="superdocs-1",
        last_synced_content="Inspection every 750 hours",
    )

    notion_blocks = [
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
                        "text": {
                            "content": (
                                "Inspection every 800 hours"
                            )
                        },
                    }
                ]
            },
        }
    ]

    superdocs_blocks = [
        {
            "id": "superdocs-1",
            "content": "Inspection every 750 hours",
        }
    ]

    plan = engine.build_sync_plan(
        [mapping],
        notion_blocks,
        superdocs_blocks,
    )

    assert len(plan) == 1
    assert plan[0]["action"] == "to_superdocs"
    assert (
        plan[0]["content"]
        == "Inspection every 800 hours"
    )  

def test_sync_coordinator_notion_update():
    from app.services.sync_coordinator import SyncCoordinator

    class FakeNotionService:
        async def update_block(self, block_id, content):
            return {
                "id": block_id,
                "updated": content,
            }

    coordinator = SyncCoordinator.__new__(
        SyncCoordinator
    )

    coordinator.notion = FakeNotionService()

    mapping = BlockMapping(
        notion_block_id="notion-1",
        superdocs_block_id="superdocs-1",
        last_synced_content="Inspection every 750 hours",
    )

    import asyncio

    result = asyncio.run(
        coordinator.apply_notion_update(
            mapping,
            "Inspection every 800 hours",
        )
    )

    assert result["action"] == "to_notion"
    assert result["status"] == "applied"
    assert result["content"] == "Inspection every 800 hours"   

def test_superdocs_update_requires_approval():
    from app.services.sync_coordinator import SyncCoordinator

    class FakeSuperDocsService:
        async def chat(
            self,
            session_id,
            message,
            document_html,
            approval_mode,
        ):
            assert approval_mode == "ask_every_time"

            return {
                "status": "pending",
                "job_id": "test-job-1",
            }

    coordinator = SyncCoordinator.__new__(
        SyncCoordinator
    )

    coordinator.superdocs = FakeSuperDocsService()

    import asyncio

    result = asyncio.run(
        coordinator.propose_superdocs_update(
            session_id="test-session",
            document_html="<p>Inspection every 750 hours</p>",
            content_before="Inspection every 750 hours",
            content_after="Inspection every 800 hours",
        )
    )

    assert result["action"] == "to_superdocs"
    assert result["status"] == "pending_approval"
    assert result["result"]["job_id"] == "test-job-1"

def test_superdocs_approval():
    from app.services.sync_coordinator import SyncCoordinator

    class FakeSuperDocsService:
        async def approve(
            self,
            session_id,
            job_id,
            approved,
            changes=None,
        ):
            assert session_id == "test-session"
            assert job_id == "test-job-1"
            assert approved is True

            return {
                "status": "approved",
                "job_id": job_id,
            }

    coordinator = SyncCoordinator.__new__(
        SyncCoordinator
    )

    coordinator.superdocs = FakeSuperDocsService()

    import asyncio

    result = asyncio.run(
        coordinator.approve_superdocs_update(
            session_id="test-session",
            job_id="test-job-1",
            approved=True,
        )
    )

    assert result["action"] == "to_superdocs"
    assert result["status"] == "approved"
    assert result["result"]["job_id"] == "test-job-1"

def test_mark_synced():
    engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-sync-1",
        superdocs_block_id="superdocs-sync-1",
        last_synced_content="Inspection every 750 hours",
    )

    updated = engine.mark_synced(
        mapping,
        "Inspection every 800 hours",
    )

    assert (
        updated.last_synced_content
        == "Inspection every 800 hours"
    )

    expected_hash = engine.mapper.content_hash(
        "Inspection every 800 hours"
    )

    assert updated.content_hash == expected_hash
    assert updated.notion_hash == expected_hash
    assert updated.superdocs_hash == expected_hash

    loaded = engine.load_mappings()

    saved = [
        item
        for item in loaded
        if item.mapping_id == mapping.mapping_id
    ]

    assert len(saved) == 1
    assert (
        saved[0].last_synced_content
        == "Inspection every 800 hours"
    )

def test_execute_sync_api_ready():
    from app.api.sync_routes import execute_sync

    mapping = BlockMapping(
        notion_block_id="notion-api-1",
        superdocs_block_id="superdocs-api-1",
        last_synced_content="Inspection every 750 hours",
    )

    result = asyncio.run(
        execute_sync(
            mapping=mapping,
            notion_content="Inspection every 800 hours",
            superdocs_content="Inspection every 750 hours",
        )
    )

    assert result["status"] == "ready"
    assert result["action"] == "to_superdocs"
    assert result["content"] == "Inspection every 800 hours"
def test_execute_sync_api_conflict():
    from app.api.sync_routes import execute_sync

    mapping = BlockMapping(
        notion_block_id="notion-conflict-1",
        superdocs_block_id="superdocs-conflict-1",
        last_synced_content="Inspection every 750 hours",
    )

    result = asyncio.run(
        execute_sync(
            mapping=mapping,
            notion_content="Inspection every 800 hours",
            superdocs_content="Inspection every 900 hours",
        )
    )

    assert result["status"] == "conflict"

    conflict = result["conflict"]

    assert conflict["notion_content"] == (
        "Inspection every 800 hours"
    )

    assert conflict["superdocs_content"] == (
        "Inspection every 900 hours"
    )

    assert conflict["base_content"] == (
        "Inspection every 750 hours"
    )

    assert conflict["resolution"] is None
def test_resolve_conflict_api_notion():
    from app.api.sync_routes import resolve_sync_conflict
    from app.api.sync_routes import ConflictResolutionRequest

    conflict = SyncConflict(
        block_id="block-1",
        notion_content="Inspection every 800 hours",
        superdocs_content="Inspection every 900 hours",
        base_content="Inspection every 750 hours",
    )

    result = asyncio.run(
        resolve_sync_conflict(
            conflict=conflict,
            request=ConflictResolutionRequest(
                resolution="notion"
            ),
        )
    )

    assert result["status"] == "resolved"
    assert result["resolution"] == "notion"
    assert result["content"] == "Inspection every 800 hours"


def test_resolve_conflict_api_superdocs():
    from app.api.sync_routes import resolve_sync_conflict
    from app.api.sync_routes import ConflictResolutionRequest

    conflict = SyncConflict(
        block_id="block-1",
        notion_content="Inspection every 800 hours",
        superdocs_content="Inspection every 900 hours",
        base_content="Inspection every 750 hours",
    )

    result = asyncio.run(
        resolve_sync_conflict(
            conflict=conflict,
            request=ConflictResolutionRequest(
                resolution="superdocs"
            ),
        )
    )

    assert result["status"] == "resolved"
    assert result["resolution"] == "superdocs"
    assert result["content"] == "Inspection every 900 hours"

def test_execute_action_rejects_conflict():
    from app.services.sync_coordinator import SyncCoordinator

    coordinator = SyncCoordinator.__new__(
        SyncCoordinator
    )

    mapping = BlockMapping(
        notion_block_id="notion-1",
        superdocs_block_id="superdocs-1",
        last_synced_content="Inspection every 750 hours",
    )

    import pytest

    with pytest.raises(ValueError):
        asyncio.run(
            coordinator.execute_action(
                mapping=mapping,
                action="conflict",
                content="",
            )
        )
def test_finalize_superdocs_sync():
    from app.services.sync_coordinator import SyncCoordinator

    class FakeSuperDocsService:
        async def approve(
            self,
            session_id,
            job_id,
            approved,
            changes=None,
        ):
            return {
                "status": "approved",
                "job_id": job_id,
            }

    coordinator = SyncCoordinator.__new__(
        SyncCoordinator
    )

    coordinator.superdocs = FakeSuperDocsService()
    coordinator.engine = SyncEngine()

    mapping = BlockMapping(
        notion_block_id="notion-final-1",
        superdocs_block_id="superdocs-final-1",
        last_synced_content="Inspection every 750 hours",
    )

    result = asyncio.run(
        coordinator.finalize_superdocs_sync(
            mapping=mapping,
            session_id="test-session",
            job_id="test-job",
            approved=True,
            synced_content="Inspection every 800 hours",
        )
    )

    assert result["status"] == "approved"
    assert result["mapping_updated"] is True
    assert (
        result["last_synced_content"]
        == "Inspection every 800 hours"
    )

    assert (
        mapping.last_synced_content
        == "Inspection every 800 hours"
    )