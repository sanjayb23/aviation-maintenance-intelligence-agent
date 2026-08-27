import asyncio

from app.models.sync import BlockMapping
import app.api.sync_routes as sync_routes


NOTION_PAGE_ID = "test-notion-page"
SUPERDOCS_DOCUMENT_ID = "test-superdocs-document"


class FakeNotionService:
    def __init__(self):
        self.blocks = [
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
        ]

    async def get_page_blocks(
        self,
        page_id,
    ):
        assert page_id == NOTION_PAGE_ID
        return self.blocks

    async def update_block(
        self,
        block_id,
        content,
    ):
        return {
            "id": block_id,
            "content": content,
        }


class FakeSuperDocsService:
    def __init__(self):
        self.document = {
            "document_id": SUPERDOCS_DOCUMENT_ID,
            "title": "Test Document",
            "version": 1,
            "html": (
                '<p data-chunk-id="superdocs-1">'
                "Inspection every 750 hours"
                "</p>"
            ),
        }

    async def get_document(
        self,
        document_id,
        include_html=True,
    ):
        assert (
            document_id
            == SUPERDOCS_DOCUMENT_ID
        )
        assert include_html is True
        return self.document

    async def chat(
        self,
        session_id,
        message,
        document_html,
        approval_mode="ask_every_time",
    ):
        return {
            "status": "pending",
            "job_id": "test-job-1",
        }

    async def approve(
        self,
        session_id,
        job_id,
        approved,
        changes=None,
    ):
        return {
            "status": (
                "approved"
                if approved
                else "rejected"
            ),
            "job_id": job_id,
        }


class FakeMapper:
    def superdocs_html_to_blocks(
        self,
        html,
    ):
        return [
            {
                "id": "superdocs-1",
                "content": (
                    "Inspection every 750 hours"
                ),
            }
        ]

    def notion_to_text(
        self,
        block,
    ):
        data = block.get(
            block.get("type"),
            {},
        )

        rich_text = data.get(
            "rich_text",
            [],
        )

        return "".join(
            item.get("plain_text", "")
            for item in rich_text
        ).strip()


class FakeEngine:
    def __init__(self):
        self.mapper = FakeMapper()

    def detect_block_conflicts(
        self,
        mappings,
        notion_blocks,
        superdocs_blocks,
    ):
        return []

    def load_mappings(self):
        return [
            BlockMapping(
                notion_block_id="notion-1",
                superdocs_block_id="superdocs-1",
                last_synced_content=(
                    "Inspection every 750 hours"
                ),
            )
        ]

    def build_sync_plan(
        self,
        mappings,
        notion_blocks,
        superdocs_blocks,
    ):
        return [
            {
                "mapping_id": (
                    mappings[0].mapping_id
                ),
                "notion_block_id": "notion-1",
                "superdocs_block_id": (
                    "superdocs-1"
                ),
                "action": "to_superdocs",
                "content": (
                    "Inspection every 800 hours"
                ),
            }
        ]

    def mark_synced(
        self,
        mapping,
        content,
    ):
        mapping.last_synced_content = content
        return mapping


class FakeCoordinator:
    def __init__(
        self,
        notion_service=None,
        superdocs_service=None,
    ):
        self.notion = notion_service
        self.superdocs = superdocs_service

    async def execute_action(
        self,
        mapping,
        action,
        content,
        session_id=None,
        document_html=None,
        current_superdocs_content=None,
    ):
        return {
            "action": action,
            "status": "pending_approval",
            "result": {
                "job_id": "test-job-1",
            },
        }


def test_preview_sync():
    original_notion = (
        sync_routes.NotionService
    )
    original_superdocs = (
        sync_routes.SuperDocsService
    )
    original_engine = (
        sync_routes.SyncEngine
    )

    try:
        sync_routes.NotionService = (
            FakeNotionService
        )

        sync_routes.SuperDocsService = (
            FakeSuperDocsService
        )

        sync_routes.SyncEngine = FakeEngine

        mapping = BlockMapping(
            notion_block_id="notion-1",
            superdocs_block_id="superdocs-1",
            last_synced_content=(
                "Inspection every 750 hours"
            ),
        )

        result = asyncio.run(
            sync_routes.preview_sync(
                page_id=NOTION_PAGE_ID,
                superdocs_document_id=(
                    SUPERDOCS_DOCUMENT_ID
                ),
                mappings=[mapping],
            )
        )

        assert result["status"] == "preview"

        assert (
            result["page_id"]
            == NOTION_PAGE_ID
        )

        assert (
            result["superdocs_document_id"]
            == SUPERDOCS_DOCUMENT_ID
        )

        assert result["notion_blocks"] == 1

        assert result["superdocs_blocks"] == 1

        assert result["conflicts"] == []

    finally:
        sync_routes.NotionService = (
            original_notion
        )

        sync_routes.SuperDocsService = (
            original_superdocs
        )

        sync_routes.SyncEngine = (
            original_engine
        )


def test_run_sync_requests_superdocs_approval():
    original_notion = (
        sync_routes.NotionService
    )
    original_superdocs = (
        sync_routes.SuperDocsService
    )
    original_engine = (
        sync_routes.SyncEngine
    )
    original_coordinator = (
        sync_routes.SyncCoordinator
    )

    try:
        sync_routes.NotionService = (
            FakeNotionService
        )

        sync_routes.SuperDocsService = (
            FakeSuperDocsService
        )

        sync_routes.SyncEngine = FakeEngine

        sync_routes.SyncCoordinator = (
            FakeCoordinator
        )

        result = asyncio.run(
            sync_routes.run_sync(
                page_id=NOTION_PAGE_ID,
                superdocs_document_id=(
                    SUPERDOCS_DOCUMENT_ID
                ),
            )
        )

        assert result["status"] == "completed"

        assert (
            result["page_id"]
            == NOTION_PAGE_ID
        )

        assert (
            result["superdocs_document_id"]
            == SUPERDOCS_DOCUMENT_ID
        )

        assert result["mappings"] == 1

        assert len(result["results"]) == 1

        item = result["results"][0]

        assert (
            item["action"]
            == "to_superdocs"
        )

        assert (
            item["status"]
            == "pending_approval"
        )

        assert (
            item["result"]["job_id"]
            == "test-job-1"
        )

    finally:
        sync_routes.NotionService = (
            original_notion
        )

        sync_routes.SuperDocsService = (
            original_superdocs
        )

        sync_routes.SyncEngine = (
            original_engine
        )

        sync_routes.SyncCoordinator = (
            original_coordinator
        )


def test_run_sync_does_not_auto_approve_superdocs():
    original_notion = (
        sync_routes.NotionService
    )
    original_superdocs = (
        sync_routes.SuperDocsService
    )
    original_engine = (
        sync_routes.SyncEngine
    )
    original_coordinator = (
        sync_routes.SyncCoordinator
    )

    try:
        sync_routes.NotionService = (
            FakeNotionService
        )

        sync_routes.SuperDocsService = (
            FakeSuperDocsService
        )

        sync_routes.SyncEngine = FakeEngine

        sync_routes.SyncCoordinator = (
            FakeCoordinator
        )

        result = asyncio.run(
            sync_routes.run_sync(
                page_id=NOTION_PAGE_ID,
                superdocs_document_id=(
                    SUPERDOCS_DOCUMENT_ID
                ),
            )
        )

        item = result["results"][0]

        assert (
            item["status"]
            == "pending_approval"
        )

        assert (
            item["result"]["job_id"]
            == "test-job-1"
        )

        assert (
            "approved"
            not in item
        )

    finally:
        sync_routes.NotionService = (
            original_notion
        )

        sync_routes.SuperDocsService = (
            original_superdocs
        )

        sync_routes.SyncEngine = (
            original_engine
        )

        sync_routes.SyncCoordinator = (
            original_coordinator
        )